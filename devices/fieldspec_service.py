"""Optional ASD FieldSpec SDK adapter for a fixed reference arm."""
from contextlib import contextmanager
from datetime import datetime, timezone
import importlib
from pathlib import Path
import json
import tempfile


@contextmanager
def fieldspec_session(*, host, port, local_bind=None, hardware=False):
    """Open one explicitly selected session. Reuse it for repeated spectra."""
    try:
        sdk = importlib.import_module("fieldspec")
        inspect = importlib.import_module("fieldspec.measurement").inspect_spectrum
    except ImportError as error:
        raise RuntimeError("Install the optional FieldSpecCaptrue SDK in this interpreter") from error
    if not hardware and host not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Simulator mode requires a loopback host")
    source = "hardware" if hardware else "simulator"
    with sdk.FieldSpec(host, port, local_bind=local_bind, source=source,
                       hardware_profile="fieldspec4-fr" if hardware else None) as device:
        yield FieldSpecService(device, inspect, source)


class FieldSpecService:
    def __init__(self, device, inspect, source):
        self.device = device
        self.inspect = inspect
        self.source = source

    def acquire(self, output: Path, *, scans=4, timeout=10):
        start = datetime.now(timezone.utc).isoformat()
        spectrum = self.device.acquire(scans=scans, timeout=timeout)
        end = datetime.now(timezone.utc).isoformat()
        spectrum.save(output)
        metadata = self.inspect(output)
        if metadata["source"] != self.source:
            raise ValueError("Saved spectrum source differs from requested mode")
        return dict(request_start_utc=start, request_end_utc=end, source=self.source,
                    csv_sha256=metadata["csv_sha256"], raw_sha256=metadata["raw_packet_sha256"],
                    requested_scans=scans, scan_count=metadata["scan_count"])


def import_service_measurement(url, measurement_id, target, binding):
    """Read an existing service bundle, verify its identity, then publish the directory."""
    from fieldspec.client import ServiceClient
    from fieldspec.measurement import inspect_spectrum

    def verify(metadata):
        expected = {"measurement_id": measurement_id, "source": "hardware",
                    "label": binding["plan_id"], "setup": binding["session"],
                    "conditions": binding["reference_head"]}
        if any(metadata.get(key) != value for key, value in expected.items()):
            raise ValueError("FieldSpec source, ID, plan label, session setup or head condition mismatch")
        return {**binding, **expected, "instrument_session_id": metadata["session_id"],
                "measurement_timestamp_utc": metadata["timestamp_utc"],
                "csv_sha256": metadata["csv_sha256"], "raw_sha256": metadata["raw_packet_sha256"],
                "scan_count": metadata["scan_count"]}

    if target.exists():
        receipt = verify(inspect_spectrum(target / "spectrum.csv"))
        if receipt != json.loads((target / "reference.json").read_text(encoding="utf-8")):
            raise ValueError("Existing receipt conflicts with requested binding")
        return
    client = ServiceClient(url)
    verify(client.request("GET", f"/spectra/{measurement_id}/files/json"))
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as staging:
        bundle = Path(staging) / "bundle"
        bundle.mkdir()
        client.export(measurement_id, bundle / "spectrum.csv")
        receipt = verify(inspect_spectrum(bundle / "spectrum.csv"))
        (bundle / "reference.json").write_text(json.dumps(receipt, indent=2), encoding="utf-8")
        bundle.rename(target)
