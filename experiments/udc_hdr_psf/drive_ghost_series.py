"""System B ghost-separation campaign. Hardware commands are explicit."""
import argparse
from dataclasses import asdict
from pathlib import Path
import math
import shutil
import sys
import time
from uuid import uuid4

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1]))
from drive_b1 import (MAX_US, MIN_US, estimated_batch_bytes, load_json,
                      replace_json, utc_now)
from tasks.illumination import IlluminationSpec
from tasks.udc.plan import UDCBatch, UDCCapturePlan

STAGES = ("dark_start", "A", "B", "C", "dark_end", "restore")
CONFIRM = dict(dark_start="plate-in-A", A="plate-out-A", B="ghost-moved-B",
               C="ghost-moved-C", dark_end="plate-in-C", restore="plate-out-C")
SEQUENCE = (("550_start", 550), ("450", 450), ("650", 650), ("500", 500),
            ("600", 600), ("550_end", 550), ("white", "white"))


def ladder(text):
    values = [int(item) for item in text.split(",")]
    if values != sorted(set(values)) or min(values) < MIN_US or max(values) > MAX_US:
        raise argparse.ArgumentTypeError(f"Use increasing integer exposures in {MIN_US}..{MAX_US} us")
    return values


def blocks(stage, config):
    if stage.startswith("dark"):
        return [(stage, "dark", sorted(set(config["mono"] + config["white"])))]
    return [(stage + "_" + label, source,
             config["white"] if source == "white" else config["mono"])
            for label, source in SEQUENCE]


def make_plan(label, source, tiers, readback, frames):
    condition, description, illumination = "dark", "Manual opaque plate inserted at source exit", None
    if source == "white":
        condition, description = "unspecified", "Monochromator zero-order broadband white"
    elif source != "dark":
        condition, description = "point", "Nominal monochromator setting; linewidth unmeasured"
        illumination = IlluminationSpec("monochromatic", float(readback), None,
                                        wavelength_label_nm=float(source))
    return UDCCapturePlan(label, condition, description, "Full-screen software black",
                          tuple(UDCBatch(t, frames, display="black") for t in tiers),
                          source_distance_mm=750, aperture_diameter_um=50, illumination=illumination)


def capture(args, root, label, source, tiers, frames):
    from tasks.udc.capture import run_udc_capture_plan
    from tools.android_raw_probe.device import Device

    need = len(tiers) * estimated_batch_bytes(frames)
    if shutil.disk_usage(root).free < need:
        raise RuntimeError("Insufficient host space for this block")
    device = Device(args.adb, args.serial)
    free_kib = int(device.shell(["df", "-k", "/data"]).strip().splitlines()[-1].split()[3])
    if free_kib * 1024 < len(tiers) * frames * 32 * 2**20:
        raise RuntimeError("Insufficient phone space for this block")
    target = root / "captures" / (label + "_" + uuid4().hex[:12])
    source_status = None
    rb = None
    if source != "dark":
        from devices.tls_service import TLSService
        tls = TLSService()
        try:
            tls.connect()
            if source == "white":
                tls.set_pass_through(timeout_s=120)
            else:
                tls.set_wavelength_nm(source)
                tls.move()
                tls.wait_until_idle(tolerance_nm=0.5)
            time.sleep(3)
            status = tls.get_status()
            rb = status.current_wavelength_nm
            if not status.connected or status.moving or status.grating != 1:
                raise RuntimeError("Unexpected grating or TLS not idle")
            if source != "white" and (rb is None or not math.isfinite(rb) or abs(rb-source) > .5):
                raise RuntimeError(f"TLS readback {rb} disagrees with {source}")
            source_status = asdict(status)
            source_status.pop("serial_number", None)
        finally:
            tls.close()
    plan = make_plan(label, source, tiers, rb, frames)
    replace_json(root / "attempts" / (target.name + ".json"),
                 dict(utc=utc_now(), target=str(target.relative_to(root)), tls=source_status,
                      operator_confirmation=args.confirm, plan=plan.to_dict()))
    result = run_udc_capture_plan(plan, adb=args.adb, serial=args.serial, camera_id=args.camera_id,
                                  output=target, condition_verified=True)
    if not result["run_succeeded"] or not result["capture_complete"]:
        raise RuntimeError(f"Incomplete capture: {target}")
    readbacks = {}
    for index, batch in enumerate(result["batches"]):
        run = target / f"batch_{index:03d}" / "export/device_files/captures" / batch["phone_run_id"]
        values = [load_json(path)["values"]["android.sensor.exposureTime"]
                  for path in sorted(run.glob("frame_*_result.json"))]
        if len(values) != frames or len(set(values)) != 1:
            raise RuntimeError(f"Missing or inconsistent frame exposure readbacks: {run}")
        readbacks[str(tiers[index])] = values[0]
    return dict(target=str(target.relative_to(root)), completed_utc=utc_now(), exposure_ns=readbacks,
                runs=[b["phone_run_id"] for b in result["batches"]])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    plan = sub.add_parser("plan", help="hardware-free; add --freeze to create a new session")
    plan.add_argument("--mono-us", type=ladder, required=True)
    plan.add_argument("--white-us", type=ladder, required=True)
    plan.add_argument("--freeze", type=Path)
    for name in ("preview", "run"):
        driver = sub.add_parser(name)
        driver.add_argument("--output", type=Path, required=True)
        driver.add_argument("--adb", type=Path, required=True)
        driver.add_argument("--serial")
        driver.add_argument("--camera-id")
        driver.add_argument("--confirm", required=True)
        if name == "preview":
            driver.add_argument("--source", choices=["450","500","550","600","650","white"], required=True)
            driver.add_argument("--tiers-us", type=ladder, required=True)
        else:
            driver.add_argument("stage", choices=STAGES)
    args = parser.parse_args()
    if args.action == "plan":
        config = dict(mono=args.mono_us, white=args.white_us, frames=6)
        batches = 0
        for stage in STAGES[:-1]:
            for label, source, tiers in blocks(stage, config):
                UDCCapturePlan.from_dict(make_plan(label, source, tiers, source, 6).to_dict())
                print(label, tiers)
                batches += len(tiers)
        print(f"{batches} batches, {6*batches} frames; estimated host "
              f"{batches*estimated_batch_bytes(6)/2**30:.1f} GiB, phone {batches*6*32/1024:.1f} GiB")
        if args.freeze:
            args.freeze.mkdir(parents=True, exist_ok=False)
            replace_json(args.freeze/"protocol.json", config)
        return
    if args.action == "preview":
        if args.confirm not in ("plate-out-A", "plate-out-B", "plate-out-C"):
            parser.error("Preview requires current plate-out and pose confirmation")
        args.output.mkdir(parents=True, exist_ok=False)
        source = args.source if args.source == "white" else int(args.source)
        print(capture(args, args.output, "preview", source, args.tiers_us, 2))
        return
    root = args.output
    config = load_json(root/"protocol.json")
    if args.confirm != CONFIRM[args.stage]:
        parser.error(f"Current physical confirmation required: {CONFIRM[args.stage]}")
    lock = root/"running.lock"
    lock.mkdir()  # single writer; after a hard kill inspect attempts before clearing
    try:
        statefile = root/"progress.json"
        state = load_json(statefile) if statefile.exists() else dict(stages=[], completed={})
        if len(state["stages"]) >= len(STAGES) or args.stage != STAGES[len(state["stages"])]:
            parser.error("Stage is complete or out of order")
        if args.stage != "restore":
            for label, source, tiers in blocks(args.stage, config):
                if label not in state["completed"]:
                    record = capture(args, root, label, source, tiers, config["frames"])
                    if label != "dark_start":
                        dark = state["completed"]["dark_start"]["exposure_ns"]
                        if any(dark[t] != ns for t, ns in record["exposure_ns"].items()):
                            raise RuntimeError(f"Exposure readbacks differ from opening dark: {record}")
                    state["completed"][label] = record
                    replace_json(statefile, state)
        state["stages"].append(args.stage)
        state.setdefault("confirmations", {})[args.stage] = dict(value=args.confirm, utc=utc_now())
        replace_json(statefile, state)
        print("Completed", args.stage)
    finally:
        lock.rmdir()


if __name__ == "__main__":
    main()
