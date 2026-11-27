"""Recheck the 450 nm null at two mount angles, with a broadband anchor.

Why this exists
---------------
B2 fitted the 450 nm azimuthal structure as fixed to the phone at every radius
that carries signal: 3-6 px, 6-10 px and the 12-40 px halo all give a slope of
0.00-0.12 against measured roll, with a repeatability better than 0.6 deg, while
550 and 650 nm give 0.7-1.0 in the core under the same analysis.  The operator's
live view of the same 450 nm spot shows the pattern turning with the mount, so
the stored 450 nm frames and the live view disagree about the one thing the
session measures.

This driver re-shoots 450 nm, and 550 nm as a positive control, at two mount
angles in a fresh session directory.  At each angle it captures, in this order:

  * two 450 nm brackets back to back at the same mount angle -- the same-angle
    shift is the reproducibility floor the between-angle shift has to beat;
  * one 550 nm bracket, the positive control: this band did rotate in B2;
  * one broadband pass-through bracket, so the geometry that produces the
    pattern is measured with no grating in the way.

The two blocks are two mount orientations, not "P1/P2/P3": the angle between
them is the operator's and is measured by the tilt sensor, never assumed.  A
single orientation is a reproducibility test only; the between-angle shift is
what makes this a rotation test.

The wrapper owns the block structure and the tilt record.  The brackets
themselves are captured by the proven B1 driver in ``--one-bracket`` and
``--one-passthrough`` mode, so the ladder, the drift references and the analysis
are the same code that produced B1 and B2.

Usage:
    python drive_recheck.py --repo <optic_system> --adb <adb.exe> \
        --output D:/datasets/axon20/udc_450_recheck_20261127 --block S1 \
        --serial <serial>
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import drive_b2 as b2  # noqa: E402  (tilt plumbing and jsonl helpers, shared)

# (label suffix, band_nm, shortest exposure us).  A None band is the broadband
# pass-through anchor; its ladder is fixed in drive_b1.
BLOCKS = {
    "S1": (("450nm_a", 450, 2000), ("450nm_b", 450, 2000),
           ("550nm", 550, 784), ("passthru", None, None)),
    "S2": (("450nm_a", 450, 2000), ("450nm_b", 450, 2000),
           ("550nm", 550, 784), ("passthru", None, None)),
}
# Same ladders as B2: 450 nm needs five tiers from 2 ms to reach the 400 ms cap,
# 550 nm six from 784 us.  Changing either would make the re-shoot incomparable
# with the session it is checking.
LADDER_TIERS = {450: 5, 550: 6}
# Must equal drive_b1.PASSTHRU_TIERS_US; a test pins the two together.
PASSTHRU_TIERS_US = (14, 56, 224, 896, 3584, 14336)


def block_bands(block):
    """Bands captured in a block, in first-appearance order, without repeats."""
    seen = []
    for _, band, _ in BLOCKS[block]:
        if band is not None and band not in seen:
            seen.append(band)
    return seen


def driver_command(args, label, band=None, start_us=None):
    """The drive_b1 command for one bracket of a recheck block."""
    command = [
        args.python, str(args.driver),
        "--repo", str(args.repo),
        "--adb", str(args.adb),
        "--output", str(args.output),
        "--confirm-geometry",
        "--phone-retention", "keep",
        "--psf-window", str(args.psf_window),
        "--expected-app-version", args.expected_app_version,
        "--min-host-free-gb", str(args.min_host_free_gb),
        "--assume-ceiling-dn", str(args.assume_ceiling_dn),
    ]
    if args.serial:
        command += ["--serial", args.serial]
    if args.camera_id:
        command += ["--camera-id", args.camera_id]
    if band is None:
        # The pass-through bracket names no band of its own, so the plan records
        # the bands this block is about instead of the driver's 26-band default.
        command += ["--bands", ",".join(str(item) for item in block_bands(args.block)),
                    "--one-passthrough", label]
    else:
        if band not in LADDER_TIERS:
            raise ValueError(f"no ladder is defined for {band} nm")
        command += ["--bands", str(band),
                    "--one-bracket", label,
                    "--one-band", str(band),
                    "--one-start-us", str(start_us),
                    "--ladder-tiers", str(LADDER_TIERS[band])]
    return command


def plan_payload(args):
    """The session plan.  It describes both blocks, whichever one runs first."""
    return {
        "schema_version": 1,
        "session": "b2_recheck_450",
        "created_utc": b2.utc_now(),
        "blocks": {name: [{"label_suffix": suffix, "band_nm": band,
                           "start_us": start, "ladder_tiers": LADDER_TIERS.get(band),
                           "passthrough_tiers_us": list(PASSTHRU_TIERS_US) if band is None else None}
                          for suffix, band, start in entries]
                   for name, entries in BLOCKS.items()},
        "psf_window": args.psf_window,
        "assume_ceiling_dn": args.assume_ceiling_dn,
        "note": ("Re-shoot of the 450 nm null found in B2, in a session of its own. "
                 "Two brackets per orientation at 450 nm give the same-angle floor; the "
                 "550 nm bracket is the positive control and the pass-through bracket is "
                 "the same geometry with no grating. The angle between blocks is measured, "
                 "not aimed at, and no B2 capture is overwritten or reused."),
    }


# Everything in the plan except the wall-clock stamp.  Two blocks of one session
# must be described by one plan, so a second block may run against an existing
# plan only when these agree; a differing plan is still refused.
PLAN_IDENTITY_FIELDS = ("schema_version", "session", "blocks", "psf_window",
                        "assume_ceiling_dn", "note")


def ensure_plan(path, payload):
    """Write the plan on the first block; accept it unchanged on the second.

    ``created_utc`` differs between calls, so it cannot be part of the identity.
    Nothing is ever rewritten: an existing file that disagrees is a refusal, not
    an overwrite.
    """
    if not Path(path).exists():
        b2.write_once(path, payload)
        return "written"
    existing = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    for field in PLAN_IDENTITY_FIELDS:
        if existing.get(field) != payload.get(field):
            raise SystemExit(
                f"refusing to overwrite existing {path}: {field} differs from this run")
    return "matched"


def capture_names(output):
    folder = Path(output) / "captures"
    if not folder.exists():
        return set()
    return {path.name for path in folder.iterdir() if path.is_dir()}


def run_block(args):
    block = args.block
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    tilt_path = output / "tilt.jsonl"
    bracket_path = output / "brackets.jsonl"
    plan_path = output / "RECHECK_PLAN.json"

    plan_state = ensure_plan(plan_path, plan_payload(args))

    before_block = b2.read_tilt(args.adb, args.serial, f"{block}_start")
    b2.append_jsonl(tilt_path, before_block)
    print(json.dumps({"block": block, "plan": plan_state,
                      "roll_before_block_deg": before_block["roll_deg"],
                      "tilt_before_block_deg": before_block["tilt_deg"],
                      "brackets": [suffix for suffix, _, _ in BLOCKS[block]]}), flush=True)

    rows = []
    for suffix, band, start in BLOCKS[block]:
        label = f"{block}_{suffix}"
        before = b2.read_tilt(args.adb, args.serial, f"before_{label}")
        b2.append_jsonl(tilt_path, before)
        existing = capture_names(output)
        with b2.TiltLogger(args.adb, args.serial, tilt_path, f"during_{label}",
                           poll_s=args.tilt_poll_s):
            subprocess.run(driver_command(args, label, band, start), check=True)
        after = b2.read_tilt(args.adb, args.serial, f"after_{label}")
        b2.append_jsonl(tilt_path, after)

        created = sorted(capture_names(output) - existing)
        if len(created) != 1:
            raise SystemExit(f"{label}: expected one new capture directory, got {created}")
        capture = created[0]
        record_path = output / f"{capture}.json"
        if not record_path.exists():
            raise SystemExit(f"{label}: the driver wrote no {record_path.name}")
        record = json.loads(record_path.read_text(encoding="utf-8-sig"))
        row = {
            "kind": "bracket", "block": block, "role": suffix,
            "band_nm": band, "label": capture, "record": record_path.name,
            "stage": record.get("stage"),
            "roll_before_deg": before["roll_deg"], "roll_after_deg": after["roll_deg"],
            "roll_change_deg": round(after["roll_deg"] - before["roll_deg"], 4),
            "tilt_before_deg": before["tilt_deg"], "tilt_after_deg": after["tilt_deg"],
            "roll_from_block_deg": round(before["roll_deg"] - before_block["roll_deg"], 4),
            "peak_xy": record.get("peak_xy"), "window_xywh": record.get("window_xywh"),
            "ladder_tiers": record.get("tiers_us"),
            "reference_batches": record.get("reference_batches"),
            "source_wavelength_nm": (record.get("source_status") or {}).get(
                "current_wavelength_nm"),
            "signal_max_dn": ((record.get("analysis") or {}).get("signal_max")),
            "recorded_utc": b2.utc_now(),
        }
        b2.append_jsonl(bracket_path, row)
        rows.append(row)
        print(json.dumps(row), flush=True)

    spans = [row["roll_before_deg"] for row in rows]
    print(json.dumps({"block_done": block,
                      "roll_deg": [round(value, 3) for value in spans],
                      "roll_spread_deg": round(max(spans) - min(spans), 3)}), flush=True)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", type=Path, required=True)
    ap.add_argument("--adb", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--block", choices=sorted(BLOCKS), required=True,
                    help="which mount orientation's brackets to capture")
    ap.add_argument("--driver", type=Path, default=HERE / "drive_b1.py")
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--serial", default=None)
    ap.add_argument("--camera-id", default=None)
    ap.add_argument("--psf-window", type=int, default=400,
                    help="analysis window in binned pixels; B2 used 176, which stopped "
                         "at r=88 and left the 450 nm halo out of the record")
    ap.add_argument("--assume-ceiling-dn", type=float, default=1023.0)
    ap.add_argument("--min-host-free-gb", type=float, default=20.0)
    ap.add_argument("--expected-app-version", default="0.3")
    ap.add_argument("--tilt-poll-s", type=float, default=20.0)
    ap.add_argument("--print-commands", action="store_true",
                    help="print the bracket commands and exit without hardware")
    args = ap.parse_args(argv)
    args.output = args.output.resolve()
    args.repo = args.repo.resolve()

    if args.print_commands:
        rows = []
        for block in (args.block,):
            for suffix, band, start in BLOCKS[block]:
                command = driver_command(args, f"{block}_{suffix}", band, start)
                rows.append({"label": f"{block}_{suffix}", "band_nm": band,
                             "command": command})
        print(json.dumps(rows, indent=1))
        return 0
    return run_block(args)


if __name__ == "__main__":
    raise SystemExit(main())
