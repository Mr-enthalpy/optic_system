"""Offline service-import regression using an SDK simulator bundle and an HTTP fixture."""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from uuid import uuid4

import pytest

from devices.fieldspec_service import import_service_measurement


def test_read_only_service_import(tmp_path):
    pytest.importorskip("fieldspec")
    from fieldspec import FieldSpec
    from fieldspec.simulator import Simulator

    with Simulator() as simulator, FieldSpec(*simulator.address, source="simulator") as instrument:
        instrument.acquire(scans=2).save(tmp_path / "sample.csv")
    mid = str(uuid4())
    binding = dict(plan_id="fixture", session="test", reference_head="open")
    metadata = json.loads((tmp_path / "sample.json").read_text())
    # Fake the service envelope only; this is never hardware evidence.
    metadata.update(measurement_id=mid, label="fixture", setup="test", conditions="open")
    reads = []
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            prefix = f"/api/v1/spectra/{mid}/files/"
            assert self.path.startswith(prefix)
            suffix = self.path[len(prefix):]
            reads.append(suffix)
            data = json.dumps(metadata).encode() if suffix == "json" else (tmp_path / ("sample." + suffix)).read_bytes()
            self.send_response(200)
            self.end_headers()
            self.wfile.write(data)

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = Thread(target=server.serve_forever)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_port}"
        target = tmp_path / "archive" / mid
        with pytest.raises(ValueError):
            import_service_measurement(url, mid, target, binding)
        assert reads == ["json"] and not target.exists()
        metadata["source"] = "hardware"
        import_service_measurement(url, mid, target, binding)
        count = len(reads)
        import_service_measurement(url, mid, target, binding)
        assert len(reads) == count
        assert json.loads((target / "reference.json").read_text())["measurement_id"] == mid
        with pytest.raises(ValueError):
            import_service_measurement(url, mid, target, dict(binding, session="wrong"))
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
