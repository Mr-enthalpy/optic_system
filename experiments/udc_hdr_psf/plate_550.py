"""One plate-holder plan, using the private E1 station and archive adapters."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys
import time
from datetime import datetime, timezone
from tempfile import TemporaryDirectory

if __package__:
    from .read_tilt import samples
else:
    from read_tilt import samples


# Runs on the station via the same SSH transport as the existing E1 adapter.
READ_CACHE = """
import datetime, json, subprocess
def shell(*args):
    return subprocess.run(adb + ['shell', *args], check=True, timeout=30,
                          capture_output=True, text=True).stdout
start = datetime.datetime.now(datetime.timezone.utc).isoformat()
lines = shell('dumpsys', 'sensorservice').splitlines()
uptime = float(shell('cat', '/proc/uptime').split()[0])
end = datetime.datetime.now(datetime.timezone.utc).isoformat()
index = next(i for i, line in enumerate(lines) if 'ICM20600 Accelerometer Non-wakeup: last 50 events' in line)
print(json.dumps(dict(start=start, end=end, uptime=uptime, lines=lines[index:index+51])))
"""


def store(path, record):
    payload = json.dumps(record, indent=2, allow_nan=False).encode()
    with path.open('xb') as out:
        out.write(payload)
        out.flush()
        os.fsync(out.fileno())
    if path.read_bytes() != payload:
        raise IOError(f'Witness readback failed: {path}')
    return hashlib.sha256(payload).hexdigest()


def witness(folder, side, read):
    record = dict(plan=folder.parent.name, attempt=folder.name, side=side,
                  utc=datetime.now(timezone.utc).isoformat(), valid=False)
    try:
        cache = read()
        record.update(cache)
        rows = samples(cache['lines'])[-20:]
        age = cache['uptime'] - rows[-1]['ts']
        if len(rows) != 20 or not 0 <= age <= 2 or any(
                b['ts'] <= a['ts'] for a, b in zip(rows, rows[1:])):
            raise ValueError('Incomplete, stale or unordered sample window')
        vector = [sum(row['g'][k] for row in rows) / len(rows) for k in range(3)]
        if not 0 < math.hypot(*vector) < math.inf:
            raise ValueError('Invalid acceleration')
        record.update(valid=True, gravity_m_s2=vector, magnitude_m_s2=math.hypot(*vector),
                      first_ts_s=rows[0]['ts'], last_ts_s=rows[-1]['ts'], age_s=age)
    except (Exception, SystemExit) as error:
        record['error'] = str(error)
        print(f'{side} gravity unavailable: {error}', file=sys.stderr)
    return store(folder / f'{side}.json', record)


def run_plan(destination, plan, attempt, read, prepare, capture, finish):
    # capture_one requires an absent plan directory. Keep witnesses alongside it.
    folder = destination / 'gravity' / plan / str(attempt)
    target = destination / plan
    if target.exists():
        raise FileExistsError(f'Inspect existing capture before recovery: {target}')
    folder.parent.mkdir(parents=True, exist_ok=True)
    if attempt != 1 and not (folder.parent / str(attempt - 1)).exists():
        raise ValueError('Missing preceding attempt')
    if attempt > 1 and not (folder.parent / str(attempt - 1) / 'checksums.json').exists():
        raise RuntimeError('Prior attempt is still active or interrupted')
    folder.mkdir()
    pre = witness(folder, 'pre', read)
    try:
        prepare()
        capture()
    finally:
        post = witness(folder, 'post', read)
        store(folder / 'checksums.json', dict(pre=pre, post=post))
    finish()
    link_archive(destination, plan, attempt)


def link_archive(destination, plan, attempt):
    target = destination / plan
    folder = destination / 'gravity' / plan / str(attempt)
    checks = json.loads((folder / 'checksums.json').read_bytes())
    pre, post = checks['pre'], checks['post']
    audit = target / 'verified-plan-audit.json'
    batch, = json.loads(audit.read_bytes())
    for side, digest in [('pre', pre), ('post', post)]:
        if hashlib.sha256((folder / f'{side}.json').read_bytes()).hexdigest() != digest:
            raise IOError(f'Changed witness: {side}')
    store(target / 'gravity-link.json', dict(plan=plan, attempt=attempt,
          run_id=batch['id'], payload_sha256=batch['sha256'],
          relative_to_session=folder.relative_to(destination).as_posix(),
          pre_sha256=pre, post_sha256=post))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--hardware', action='store_true', required=True)
    parser.add_argument('--ops', type=Path, required=True)
    parser.add_argument('--dense-ops', type=Path, required=True)
    parser.add_argument('--index', type=int, choices=range(16), required=True)
    parser.add_argument('--attempt', type=int, default=1)
    parser.add_argument('--session', default='E1_PLATE_550_01',
                        help='session directory under both roots; the registered session is the default')
    args = parser.parse_args()
    if args.attempt < 1:
        parser.error('Expected a positive attempt number')
    os.environ.update(UDC_PACKET='e1_plate_550_01', UDC_SESSION=args.session)
    root = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(args.ops.resolve()), str(root)]
    import stage
    from scripts.prepare_udc_condition import prepare

    source = root / 'docs/reports/2026-12-13-plate-550.json'
    with TemporaryDirectory() as tmp:
        expected = Path(tmp) / 'packet'
        manifest = prepare(json.loads(source.read_bytes()), expected)
        for path in expected.glob('*.json'):
            if path.read_bytes() != (stage.packet / path.name).read_bytes():
                raise ValueError(f'Packet mismatch: {path.name}')
    entry = manifest['entries'][args.index]
    plan = Path(entry['plan']).stem
    if args.index:
        previous = Path(manifest['entries'][args.index - 1]['plan']).stem
        if not (stage.dest / previous / 'gravity-link.json').is_file():
            raise RuntimeError('Previous plan requires audit or recovery')
    from level import SERIAL
    adb = [stage.adbp, '-s', SERIAL]

    def read():
        return json.loads(stage.remote(f'adb = {adb!r}\n' + READ_CACHE))

    def confirm():
        state = 'INSERTED' if entry['role'] == 'dark' else 'REMOVED'
        if input(f'{plan}: confirm stop {state}, 550 nm stable and condition verified: ') != state:
            raise RuntimeError('Condition unconfirmed')
        store(stage.dest / 'gravity' / plan / str(args.attempt) / 'condition.json',
              dict(confirmed_utc=datetime.now(timezone.utc).isoformat(), stop=state))
        if state == 'REMOVED' and args.index % 4 == 1:
            time.sleep(10)

    def call(script):
        subprocess.run([sys.executable, str(script), str(args.index)], check=True)

    def finish():
        call(args.dense_ops / 'one_ref_dense.py')
        call(args.ops / 'audit.py')

    run_plan(stage.dest, plan, args.attempt, read, confirm,
             lambda: call(args.ops / 'capture_one.py'), finish)


if __name__ == '__main__':
    main()
