"""Development-PC pull worker for one explicitly selected UDC plan; never captures."""
import argparse
import base64
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tasks.udc.archive import digest, identity, write_json


def remote(config, code, *, output=None):
    # Private config supplies the existing strict-host-key SSH command and Python.
    # Paths and JSON are encoded as Python literals, never interpolated into a shell.
    encoded = base64.b64encode(code.encode()).decode()
    bootstrap = "import base64;exec(base64.b64decode('" + encoded + "'))"
    command = '"' + config["remote_python"] + '" -c "' + bootstrap + '"'
    return subprocess.run(config["ssh"] + [command], stdout=output or subprocess.PIPE,
                          stderr=subprocess.PIPE, timeout=600, check=True).stdout


def receive(config, batch, record, destination):
    identity(record)
    destination = Path(destination) / record["run_id"]
    destination.mkdir(parents=True, exist_ok=True)
    payload = destination / "archive-payload.tar"
    if not payload.exists():
        if shutil.disk_usage(destination).free < record["bytes"] * 1.25 + 5 * 1024**3:
            raise RuntimeError("Development disk reserve insufficient; no acknowledgement")
        temporary = destination / "archive-payload.partial"
        with temporary.open("wb") as stream:
            remote(config, "import sys,shutil\nwith open(" + repr(batch + "/archive-payload.tar") + ", 'rb') as f: shutil.copyfileobj(f,sys.stdout.buffer)", output=stream)
            stream.flush()
            os.fsync(stream.fileno())
        if temporary.stat().st_size != record["bytes"] or digest(temporary) != record["sha256"]:
            raise ValueError("Received archive checksum mismatch; no acknowledgement")
        temporary.rename(payload)
    if payload.stat().st_size != record["bytes"] or digest(payload) != record["sha256"]:
        raise ValueError("Existing archive conflicts; never overwrite")
    receipt = {**identity(record), "verified": True}
    write_json(destination / "receipt.json", receipt)
    code = ("import pathlib,json,os\np=pathlib.Path(" + repr(batch) + ")/'archive-ack.json'\n"
            "v=" + repr(receipt) + "\n"
            "q=p.with_suffix('.partial')\n"
            "with q.open('w',encoding='utf-8') as f:\n json.dump(v,f);f.flush();os.fsync(f.fileno())\n"
            "q.replace(p)\n")
    remote(config, code)
    return receipt


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True, help="Private JSON: ssh argument list, remote_python")
    parser.add_argument("--remote-plan", required=True, help="One experiment-host output directory")
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--idle-timeout", type=float, default=1200)
    args = parser.parse_args(argv)
    if not math.isfinite(args.idle_timeout) or args.idle_timeout <= 0:
        parser.error("--idle-timeout must be finite and positive")
    args.destination.mkdir(parents=True, exist_ok=True)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    done = set()
    deadline = time.monotonic() + args.idle_timeout
    while True:
        code = ("import pathlib,json\np=pathlib.Path(" + repr(args.remote_plan) + ")\n"
                "items=[]\nfor f in sorted(p.glob('batch_*/archive-ready.json')):\n"
                " try: items.append({'batch':str(f.parent),'record':json.loads(f.read_text(encoding='utf-8'))})\n"
                " except FileNotFoundError: pass\n"
                "s=p/'status/pipeline.json'\n"
                "state=json.loads(s.read_text(encoding='utf-8')) if s.exists() else {}\n"
                "print(json.dumps({'items':items,'state':state}))")
        snapshot = json.loads(remote(config, code))
        for item in snapshot["items"]:
            key = (item["batch"], item["record"]["sha256"])
            if key not in done:
                receive(config, item["batch"], item["record"], args.destination)
                done.add(key)
                deadline = time.monotonic() + args.idle_timeout
                print("Verified development archive: " + item["record"]["run_id"], flush=True)
        state = snapshot["state"]
        if state.get("run_succeeded") or state.get("error"):
            write_json(args.destination / "pipeline-final.json", state)
            return 0 if state.get("run_succeeded") else 1
        if time.monotonic() >= deadline:
            raise TimeoutError("No new batch within idle timeout; capture gate retains phone source")
        time.sleep(3)


if __name__ == "__main__":
    raise SystemExit(main())
