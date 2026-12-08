"""Record a reference spectrum for one entry of a prepared UDC packet."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from uuid import UUID, uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from devices.fieldspec_service import fieldspec_session
from tasks.udc.plan import UDCCapturePlan


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--hardware", action="store_true")
    mode.add_argument("--simulator", action="store_true")
    mode.add_argument("--service-measurement", type=UUID, help="Import one existing raw measurement from the darkroom service")
    parser.add_argument("--service-url", default="http://127.0.0.1:8775")
    parser.add_argument("--host")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--bind")
    parser.add_argument("--packet", type=Path, required=True)
    parser.add_argument("--plan-id", required=True)
    parser.add_argument("--session", required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--reference-head", choices=["open", "occluded"], required=True)
    parser.add_argument("--phone-run-id")
    parser.add_argument("--scans", type=int, default=4, choices=range(1, 9))
    parser.add_argument("--repeat", type=int, default=1)
    args = parser.parse_args(argv)
    if args.service_measurement and (args.host or args.bind or args.repeat != 1):
        parser.error("Service import takes one existing measurement and a loopback service URL")
    if not args.service_measurement and not args.host:
        parser.error("Direct modes require --host")
    if args.repeat < 1 or not all(re.fullmatch(r"[A-Za-z0-9_-]+", value)
                                  for value in (args.session, args.plan_id)):
        parser.error("Invalid session, plan ID or repeat count")
    packet = json.loads((args.packet / "preparation.json").read_text(encoding="utf-8"))
    plan_file = args.packet / (args.plan_id + ".json")
    matches = [row for row in packet["entries"] if row["plan"] == plan_file.name]
    if len(matches) != 1:
        parser.error("Expected one matching packet entry")
    entry = matches[0]
    plan = UDCCapturePlan.load_json(plan_file)
    partition = entry["data_partition"]
    if (plan.plan_id != args.plan_id or not plan.plan_id.endswith("_" + entry["role"])
            or partition != ("sealed_validation" if entry["role"] == "validation" else "development")
            or entry["wavelength_nm"] != (plan.illumination.effective_wavelength_nm if plan.illumination else None)):
        parser.error("Plan, partition, role or nominal wavelength mismatch")
    root = args.root / "synthetic" if args.simulator else args.root
    parent = root / partition / args.session / args.plan_id / "reference"
    checksum = hashlib.sha256(plan_file.read_bytes()).hexdigest()
    if args.service_measurement:
        if partition == "sealed_validation":
            parser.error("Shared service history exposes previews; use the isolated validation workflow")
        from devices.fieldspec_service import import_service_measurement
        target = parent / str(args.service_measurement)
        import_service_measurement(args.service_url, str(args.service_measurement), target,
                                   dict(plan_id=args.plan_id, session=args.session, partition=partition,
                                        nominal_nm=entry["wavelength_nm"], reference_head=args.reference_head,
                                        phone_run_id=args.phone_run_id, plan_sha256=checksum))
        print(target / "reference.json")
        return
    with fieldspec_session(host=args.host, port=args.port, local_bind=args.bind, hardware=args.hardware) as service:
        for _ in range(args.repeat):
            target = parent / uuid4().hex
            target.mkdir(parents=True)
            receipt = service.acquire(target / "spectrum.csv", scans=args.scans)
            receipt.update(plan_id=args.plan_id, session=args.session, partition=partition,
                           nominal_nm=entry["wavelength_nm"], reference_head=args.reference_head,
                           phone_run_id=args.phone_run_id, plan_sha256=checksum)
            temporary = target / "reference.partial"
            temporary.write_text(json.dumps(receipt, indent=2), encoding="utf-8")
            temporary.rename(target / "reference.json")
            print(target / "reference.json", flush=True)


if __name__ == "__main__":
    main()
