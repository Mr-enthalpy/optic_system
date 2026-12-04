"""Synthetic archive transport and deletion boundaries; no ADB or SSH."""
import hashlib
import json
from pathlib import Path
import tarfile

import pytest

from tasks.udc.archive import BatchArchiveGate, digest, finish_transport, prepare_batch, release_verified_run, write_json
from scripts import archive_udc_plan as worker
from test_udc_task_pipeline import install_synthetic_backend, plan
from tasks.udc.plan import UDCBatch
from tasks.udc.capture import run_udc_capture_plan


RID = "run_1_00000001"


def fixture(tmp_path):
    batch = tmp_path / "plan/batch_000"
    source = batch / "export/device_files/captures" / RID
    source.mkdir(parents=True)
    write_json(source / "run.json", {"run_id": RID, "run_succeeded": True, "capture_complete": True})
    (source / "frame.bin").write_bytes(b"SYNTHETIC original raw")
    (batch / "decoded").mkdir()
    write_json(batch / "decoded/summary.json", {"synthetic": True})
    write_json(batch.parent / "plan.json", {"synthetic": True})
    with tarfile.open(batch / "export/original_export.tar", "w") as tar:
        tar.add(source, arcname="captures/" + RID)
    write_json(batch / "export/export.json", {"sha256": digest(batch / "export/original_export.tar")})
    (batch / "export/app_logcat.txt").write_text("synthetic")
    files = {"files/captures/" + RID + "/" + f.name: f.read_bytes() for f in source.iterdir()}

    class Phone:
        deleted = []
        def runs(self):
            return {RID} if self.files else set()
        def shell(self, args):
            verb = args[2]
            if verb == "ls": return RID if self.files else ""
            if verb == "find": return "\n".join(self.files)
            if verb == "sha256sum": return hashlib.sha256(self.files[args[3]]).hexdigest() + "  " + args[3]
            assert args == ["run-as", "org.udc.rawprobe", "rm", "-rf", "files/captures/" + RID]
            self.deleted.append(args[-1]); self.files.clear(); return ""
    phone = Phone(); phone.files = files
    return batch, phone


def test_verified_two_copy_release_and_retry(tmp_path, monkeypatch):
    batch, phone = fixture(tmp_path)
    record = prepare_batch(batch, RID)
    def remote(config, code, *, output=None):
        if output is not None:
            output.write((batch / "archive-payload.tar").read_bytes())
        else:
            exec(code)
    monkeypatch.setattr(worker, "remote", remote)
    destination = tmp_path / "development"
    worker.receive({}, str(batch), record, destination)
    worker.receive({}, str(batch), record, destination)  # Idempotent existing verified copy.
    release_verified_run(phone, batch, record)
    release_verified_run(phone, batch, record)
    assert len(phone.deleted) == 1
    assert digest(destination / RID / "archive-payload.tar") == record["sha256"]
    finish_transport(batch, record)
    finish_transport(batch, record)
    assert not (batch / "archive-payload.tar").exists()
    assert not (batch / "archive-ready.json").exists()
    assert (batch / "export/original_export.tar").exists()


@pytest.mark.parametrize("fault", ["ack", "phone", "extra", "payload"])
def test_no_deletion_on_mismatch(tmp_path, fault):
    batch, phone = fixture(tmp_path)
    record = prepare_batch(batch, RID)
    write_json(batch / "archive-ack.json", {**record, "verified": True})
    if fault == "ack": write_json(batch / "archive-ack.json", {**record, "sha256": "0" * 64, "verified": True})
    if fault == "phone": phone.files[next(iter(phone.files))] = b"changed"
    if fault == "extra": phone.files["files/captures/" + RID + "/new.bin"] = b"new"
    if fault == "payload": (batch / "archive-payload.tar").write_bytes(b"corrupt")
    with pytest.raises(ValueError): release_verified_run(phone, batch, record)
    assert not phone.deleted


def test_corrupt_download_never_acknowledged(tmp_path, monkeypatch):
    batch, phone = fixture(tmp_path)
    record = prepare_batch(batch, RID)
    def remote(config, code, *, output=None):
        assert output is not None, "must not send acknowledgement"
        output.write(b"truncated")
    monkeypatch.setattr(worker, "remote", remote)
    with pytest.raises(ValueError): worker.receive({}, str(batch), record, tmp_path / "development")
    assert not (batch / "archive-ack.json").exists()


def test_gate_timeout_preserves_source(tmp_path):
    batch, phone = fixture(tmp_path)
    with pytest.raises(TimeoutError): BatchArchiveGate(timeout=.001, interval=.002)(phone, batch, RID)
    assert not phone.deleted


def test_ack_and_caller_cannot_override_ready_identity(tmp_path):
    batch, phone = fixture(tmp_path)
    record = prepare_batch(batch, RID)
    record["bytes"] += 1
    write_json(batch / "archive-ack.json", {**record, "verified": True})
    with pytest.raises(ValueError, match="disagrees"):
        release_verified_run(phone, batch, record)
    assert not phone.deleted


def test_archive_failure_stops_before_next_capture(tmp_path, monkeypatch):
    install_synthetic_backend(tmp_path, monkeypatch)
    seen = []
    def gate(device, batch, rid):
        seen.append(rid)
        raise TimeoutError("synthetic receiver offline")
    with pytest.raises(TimeoutError):
        run_udc_capture_plan(plan(batches=(UDCBatch(1000, 3), UDCBatch(2000, 3))),
                             adb=Path("unused"), output=tmp_path / "pipeline", condition_verified=True,
                             archive_gate=gate)
    report = json.loads((tmp_path / "pipeline/status/pipeline.json").read_text())
    assert len(seen) == len(report["batches"]) == 1
    assert report["failure_stage"] == "archive_and_release"
    assert not report["run_succeeded"]


@pytest.mark.parametrize("df", ["unavailable", "Filesystem 1K-blocks Used Available Use% Mounted\n/dev/data 100 99 1 99% /data"])
def test_phone_capacity_fails_closed(tmp_path, df):
    class Phone:
        def shell(self, args):
            assert args == ["df", "-k", "/data"]
            return df
    with pytest.raises((RuntimeError, ValueError)):
        BatchArchiveGate().preflight(Phone(), tmp_path, 6)


@pytest.mark.parametrize('persistent', [False, True])
def test_transport_sharing_lock_never_repeats_phone_release(tmp_path, monkeypatch, persistent):
    from tasks.udc import archive
    batch, phone = fixture(tmp_path)
    record = prepare_batch(batch, RID)
    write_json(batch / 'archive-ack.json', {**record, 'verified': True})
    release_verified_run(phone, batch, record)
    original = Path.unlink
    attempts = []
    def locked(path, **kwargs):
        if path.name == 'archive-payload.tar':
            attempts.append(1)
            if persistent or len(attempts) < 3:
                error = PermissionError('synthetic Windows sharing violation')
                error.winerror = 32
                raise error
        return original(path, **kwargs)
    monkeypatch.setattr(Path, 'unlink', locked)
    monkeypatch.setattr(archive.time, 'sleep', lambda _: None)
    if persistent:
        with pytest.raises(RuntimeError, match='cleanup only'):
            finish_transport(batch, record)
        assert len(attempts) == 8 and (batch / 'archive-payload.tar').exists()
    else:
        finish_transport(batch, record)
        assert len(attempts) == 3 and not (batch / 'archive-payload.tar').exists()
    assert len(phone.deleted) == 1
    assert (batch / 'archive-complete.json').exists()
