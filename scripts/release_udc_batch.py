"""Retry ONLY a previously archived batch release, never restart acquisition."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tasks.udc.archive import finish_transport, release_verified_run
from tools.android_raw_probe.device import Device


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=Path, required=True)
    parser.add_argument("--adb", type=Path, required=True)
    parser.add_argument("--serial")
    parser.add_argument("--release-verified-phone-run", action="store_true", required=True)
    args = parser.parse_args(argv)
    complete = args.batch / "archive-complete.json"
    if complete.exists():
        record = json.loads(complete.read_text(encoding="utf-8"))
        finish_transport(args.batch, record)
        return
    record = json.loads((args.batch / "archive-ready.json").read_text(encoding="utf-8"))
    release_verified_run(Device(args.adb, args.serial), args.batch, record)
    finish_transport(args.batch, record)


if __name__ == "__main__":
    main()
