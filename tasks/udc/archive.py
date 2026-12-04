"""Optional per-batch archive gate. No acquisition or network operations here."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import tarfile
import time

from tools.android_raw_probe.device import PACKAGE


def digest(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def write_json(path, value):
    path = Path(path)
    temporary = path.with_suffix(path.suffix + ".partial")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def identity(value):
    if (not re.fullmatch(r"run_\d+_[a-f0-9]{8}", value["run_id"])
            or not re.fullmatch(r"[0-9a-f]{64}", value["sha256"])
            or type(value["bytes"]) is not int or value["bytes"] <= 0):
        raise ValueError("Invalid archive identity")
    return {key: value[key] for key in ("run_id", "bytes", "sha256")}


def prepare_batch(batch_dir, run_id):
    batch_dir = Path(batch_dir)
    if not re.fullmatch(r"run_\d+_[a-f0-9]{8}", run_id):
        raise ValueError("Invalid run ID")
    ready = batch_dir / "archive-ready.json"
    payload = batch_dir / "archive-payload.tar"
    if ready.exists():
        record = json.loads(ready.read_text(encoding="utf-8"))
        if record["run_id"] != run_id or payload.stat().st_size != record["bytes"] or digest(payload) != record["sha256"]:
            raise ValueError("Archive payload changed")
        return record
    source = batch_dir / "export/device_files/captures" / run_id
    state = json.loads((source / "run.json").read_text(encoding="utf-8"))
    if state.get("run_id") != run_id or state.get("run_succeeded") is not True or state.get("capture_complete") is not True:
        raise ValueError("Only terminal successful runs can enter automatic release")
    files = {}
    for path in sorted(source.rglob("*")):
        if path.is_symlink():
            raise ValueError("Symlink in exported run")
        if path.is_file():
            name = path.relative_to(source).as_posix()
            if not re.fullmatch(r"[A-Za-z0-9_.-]+", name):
                raise ValueError("Unexpected nested or unsafe phone filename")
            files[name] = digest(path)
    export = json.loads((batch_dir / "export/export.json").read_text(encoding="utf-8"))
    if digest(batch_dir / "export/original_export.tar") != export["sha256"]:
        raise ValueError("Original export checksum mismatch")
    write_json(batch_dir / "phone-files.json", files)
    members = {"plan.json": batch_dir.parent / "plan.json",
               "original_export.tar": batch_dir / "export/original_export.tar",
               "export.json": batch_dir / "export/export.json",
               "run.json": source / "run.json",
               "summary.json": batch_dir / "decoded/summary.json",
               "phone-files.json": batch_dir / "phone-files.json",
               "app_logcat.txt": batch_dir / "export/app_logcat.txt"}
    temporary = payload.with_suffix(".partial")
    with tarfile.open(temporary, "w") as archive:
        for name, path in members.items():
            archive.add(path, arcname=name, recursive=False)
    with temporary.open("rb+") as stream:
        os.fsync(stream.fileno())
    temporary.replace(payload)
    record = {"run_id": run_id, "bytes": payload.stat().st_size, "sha256": digest(payload)}
    write_json(ready, record)  # Published last: the receiver never sees a partial package.
    return record


def release_verified_run(device, batch_dir, record):
    """Explicit opt-in caller only; never remove a root, glob, or unverified run."""
    batch_dir = Path(batch_dir)
    ack = json.loads((batch_dir / "archive-ack.json").read_text(encoding="utf-8"))
    if identity(ack) != identity(record) or ack.get("verified") is not True:
        raise ValueError("Archive acknowledgement mismatch")
    # Revalidate both the immutable host payload and the selected phone file set.
    if identity(prepare_batch(batch_dir, record["run_id"])) != identity(record):
        raise ValueError("Archive ready record disagrees with acknowledgement")
    root = "files/captures/" + record["run_id"]
    with tarfile.open(batch_dir / "archive-payload.tar") as archive:
        expected = json.load(archive.extractfile("phone-files.json"))
    if record["run_id"] not in device.shell(["run-as", PACKAGE, "ls", "files/captures"]).splitlines():
        intent = batch_dir / "phone-release-intent.json"
        if not intent.exists() or identity(json.loads(intent.read_text(encoding="utf-8"))) != identity(record):
            raise ValueError("Phone run missing without a matching release intent")
        write_json(batch_dir / "phone-release.json", {**record, "released": True})
        return
    observed = device.shell(["run-as", PACKAGE, "find", root, "-type", "f"]).splitlines()
    paths = [root + "/" + name for name in expected]
    if set(observed) != set(paths):
        raise ValueError("Phone file set changed; retain source")
    for path in paths:
        result = device.shell(["run-as", PACKAGE, "sha256sum", path]).split()
        if len(result) != 2 or result[0] != expected[path[len(root) + 1:]] or result[1] != path:
            raise ValueError("Phone checksum changed; retain source")
    write_json(batch_dir / "phone-release-intent.json", record)
    device.shell(["run-as", PACKAGE, "rm", "-rf", root])
    if record["run_id"] in device.shell(["run-as", PACKAGE, "ls", "files/captures"]).splitlines():
        raise RuntimeError("Phone release incomplete")
    write_json(batch_dir / "phone-release.json", {**record, "released": True})


class BatchArchiveGate:
    """Wait for a verified development-PC receipt before releasing this phone run."""
    def __init__(self, timeout=900, interval=2):
        if not math.isfinite(timeout) or not math.isfinite(interval) or timeout <= 0 or interval <= 0:
            raise ValueError("Archive timeout and poll interval must be positive")
        self.timeout, self.interval = timeout, interval

    def preflight(self, device, output, frames):
        # Conservative native-frame engineering budgets, not measured sensor flux.
        # Host includes export, extraction, decode and one temporary transport tar.
        host_need = int(frames * 160 * 1024**2 * 1.25) + 20 * 1024**3
        phone_need = int(frames * 32 * 1024**2 * 1.25) + 5 * 1024**3
        if shutil.disk_usage(output).free < host_need:
            raise RuntimeError("Host disk reserve insufficient; capture not started")
        rows = device.shell(["df", "-k", "/data"]).splitlines()
        try:
            free = int(rows[-1].split()[3]) * 1024
        except (IndexError, ValueError):
            raise ValueError("Cannot establish phone capacity; capture not started") from None
        if free < phone_need:
            raise RuntimeError("Phone disk reserve insufficient; capture not started")

    def __call__(self, device, batch_dir, run_id):
        record = prepare_batch(batch_dir, run_id)
        deadline = time.monotonic() + self.timeout
        while not (Path(batch_dir) / "archive-ack.json").exists():
            if time.monotonic() >= deadline:
                raise TimeoutError("Development archive acknowledgement missing; phone retained, next capture stopped")
            time.sleep(self.interval)
        release_verified_run(device, batch_dir, record)
        finish_transport(batch_dir, record)
        return {**record, "development_archive_verified": True, "phone_released": True}


def finish_transport(batch_dir, record):
    """Remove only the redundant transport bundle; keep host original export/decode."""
    batch_dir = Path(batch_dir)
    receipt = json.loads((batch_dir / "phone-release.json").read_text(encoding="utf-8"))
    if identity(receipt) != identity(record) or receipt.get("released") is not True:
        raise ValueError("Release receipt required before transport cleanup")
    write_json(batch_dir / "archive-complete.json", record)
    (batch_dir / "archive-ready.json").unlink(missing_ok=True)
    # A disconnected Windows SSH sender can briefly outlive its client and hold
    # this redundant tar open. Never repeat phone release to resolve that lock.
    for attempt in range(8):
        try:
            (batch_dir / "archive-payload.tar").unlink(missing_ok=True)
            break
        except PermissionError as error:
            if getattr(error, "winerror", None) not in (32, 33):
                raise
            if attempt == 7:
                raise RuntimeError("Transport bundle remains locked; phone release is recorded. Retry release_udc_batch for transport cleanup only.") from error
            time.sleep(min(.2 * 2**attempt, 2))
