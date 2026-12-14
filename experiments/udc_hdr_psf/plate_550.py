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


def check_override(path, digest, index, session, dest):
    """Validate a logged authorization to continue past a failed block QC.

    The record must name this session and index and must carry the SHA256 of the
    rejected QC file, so continuation cannot silently ignore the failed block.
    """
    record = json.loads(path.read_bytes())
    if record.get('session') != session or record.get('index') != index:
        raise RuntimeError('Override does not name this session and index')
    if record.get('qc_sha256') != digest or not str(record.get('reason') or '').strip():
        raise RuntimeError('Override does not match the failed block QC')
    kept = dest / f'override-qc-{index:02}.json'
    if kept.exists():
        archived = json.loads(kept.read_bytes())
        if archived.get('qc_sha256') != digest:
            raise RuntimeError('Conflicting archived override')
        return archived
    store(kept, dict(record, qc=f'qc-{index:02}.json', source=path.name,
                     utc=datetime.now(timezone.utc).isoformat()))
    return json.loads(kept.read_bytes())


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
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--hardware', action='store_true')
    mode.add_argument('--qc-only', action='store_true', help='Rebuild QC for an archived cross block')
    parser.add_argument('--ops', type=Path, required=True)
    parser.add_argument('--dense-ops', type=Path, required=True)
    parser.add_argument('--index', type=int, required=True)
    protocol = parser.add_mutually_exclusive_group()
    protocol.add_argument('--actions', action='store_true')
    parser.add_argument('--file-confirm', action='store_true')
    protocol.add_argument('--cross', action='store_true', help='Plate cross-wavelength control')
    parser.add_argument('--plate-ops', type=Path)
    parser.add_argument('--tls-serial')
    parser.add_argument('--sdk-dir')
    parser.add_argument('--attempt', type=int, default=1)
    parser.add_argument('--override-qc', type=Path,
                        help='--actions only: logged authorization for a failed previous block QC')
    parser.add_argument('--config', type=Path,
                        help='--actions only: replacement preparation config; defaults to the registered one')
    parser.add_argument('--session', default='E1_PLATE_550_01',
                        help='session directory under both roots; the registered session is the default')
    args = parser.parse_args()
    if args.attempt < 1:
        parser.error('Expected a positive attempt number')
    monitored = args.cross or args.actions
    if args.file_confirm and not args.actions:
        parser.error('--file-confirm is for --actions only')
    if args.override_qc and not args.actions:
        parser.error('--override-qc is for --actions only')
    if args.config and not args.actions:
        parser.error('--config is for --actions only')
    if args.qc_only and (not monitored or args.index % 4 != 3):
        parser.error('QC recovery requires --cross or --actions and the closing dark index')
    if monitored:
        if not args.plate_ops or not args.tls_serial or not args.sdk_dir:
            parser.error('Cross control requires --plate-ops, --tls-serial and --sdk-dir')
        if args.actions:
            if not args.session.startswith('E1_PLATE_ACTIONS_'):
                parser.error('Expected an E1_PLATE_ACTIONS_* session')
            if args.session != 'E1_PLATE_ACTIONS_01' and not args.config:
                parser.error('A replacement actions session requires --config')
        if args.cross and not args.session.startswith('E1_PLATE_CROSS_'):
            parser.error('Expected an E1_PLATE_CROSS_* session')
    size = 48 if args.cross else 16
    if not args.actions and not 0 <= args.index < size:
        parser.error('Plan index outside the registered sequence')
    packet = 'e1_plate_cross_01' if args.cross else 'e1_plate_550_01'
    if args.actions:
        packet = os.environ.get('UDC_PACKET', 'e1_plate_actions_01')
    os.environ.update(UDC_PACKET=packet, UDC_SESSION=args.session)
    root = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(args.ops.resolve()), str(root)]
    import stage
    from scripts.prepare_udc_condition import prepare

    name = 'cross' if args.cross else '550'
    source = root / f'docs/reports/2026-12-13-plate-{name}.json'
    if args.actions:
        source = args.config or root / 'docs/reports/2026-12-14-plate-actions.json'
    with TemporaryDirectory() as tmp:
        expected = Path(tmp) / 'packet'
        manifest = prepare(json.loads(source.read_bytes()), expected)
        for path in expected.glob('*.json'):
            if path.read_bytes() != (stage.packet / path.name).read_bytes():
                raise ValueError(f'Packet mismatch: {path.name}')
    if not 0 <= args.index < len(manifest['entries']):
        parser.error('Plan index outside the registered sequence')
    entry = manifest['entries'][args.index]
    plan = Path(entry['plan']).stem
    if args.index:
        previous = Path(manifest['entries'][args.index - 1]['plan']).stem
        if not (stage.dest / previous / 'gravity-link.json').is_file():
            raise RuntimeError('Previous plan requires audit or recovery')
    if monitored:
        # plate_center lives only in the private ops directory, but that directory
        # also holds the frozen 550-only plate_qc.py; append it so the committed
        # cross-QC module in this directory is not shadowed.
        sys.path.append(str(args.plate_ops.resolve()))
        import plate_center
        if __package__:
            from . import plate_qc as qc
        else:
            import plate_qc as qc
        center_file = stage.dest / 'frozen-center.json'
        if args.qc_only:
            close_block(qc, stage, plate_center, args.index + 1, center_file)
            return
        if args.index > 1 and not center_file.exists():
            raise RuntimeError('First anchor has no frozen center')
        if args.index == 0 and not (stage.dest / 'gravity-baseline.json').exists():
            stage.dest.mkdir(parents=True, exist_ok=True)
            from gravity_baseline import read as baseline_read
            qc.baseline(stage.dest, baseline_read, store)
        if args.index and args.index % 4 == 0:
            last = qc.read(stage.dest / f'qc-{args.index:02}.json')
            if last['session'] != args.session or last['count'] != args.index or not last['continue_allowed' if args.actions else 'passed']:
                if not (args.actions and args.override_qc):
                    raise RuntimeError('Previous block has no passing QC')
                digest = hashlib.sha256((stage.dest / f'qc-{args.index:02}.json').read_bytes()).hexdigest()
                record = check_override(args.override_qc, digest, args.index, args.session, stage.dest)
                print(f'Override accepted for failed qc-{args.index:02}.json: {record["reason"]}')
    from level import SERIAL
    adb = [stage.adbp, '-s', SERIAL]

    def read():
        return json.loads(stage.remote(f'adb = {adb!r}\n' + READ_CACHE))

    def tune(wave, prior):
        code = (f'import sys, os\nsys.path.insert(0, {stage.rrepo!r})\n'
                f'os.environ["TLS_C1_SDK_DIR"] = {args.sdk_dir!r}\n'
                f'serial = {args.tls_serial!r}\nwave = {wave!r}\n'
                f'prior = {prior!r}\n')
        control = Path(__file__).with_name('plate_wave.py').read_text(encoding='utf8')
        return json.loads(stage.remote(code + control))

    def confirm():
        folder = stage.dest / 'gravity' / plan / str(args.attempt)
        if args.actions:
            if __package__:
                from .plate_actions import act
            else:
                from plate_actions import act
            act(stage, args.index, folder, entry['module'], tune, store, args.file_confirm)
            return
        state = 'INSERTED' if entry['role'] == 'dark' else 'REMOVED'
        wave = entry['wavelength_nm']
        if args.cross and wave is not None:
            prior = next((e['wavelength_nm'] for e in reversed(manifest['entries'][:args.index])
                          if e['wavelength_nm'] is not None), None)
            result = tune(wave, prior)
            store(folder / 'tls.json', result)
            print(result, flush=True)
        if input(f'{plan}: confirm stop {state}, condition verified: ') != state:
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
    if monitored:
        record = qc.evidence(stage, args.index)
        print(record, flush=True)
        if args.index == 1:
            store(center_file, dict(center=qc.bind(plate_center)))
        if args.index % 4 == 3:
            close_block(qc, stage, plate_center, args.index + 1, center_file)


def close_block(qc, stage, center, count, center_file):
    report = qc.evaluate(stage, center, count, qc.read(center_file)['center'])
    path = stage.dest / f'qc-{count:02}.json'
    if path.exists():
        if qc.read(path) != report:
            raise RuntimeError('QC differs from the saved result')
    else:
        store(path, report)
    print(report['blocks'][-1], 'cumulative pass:', report['passed'])
    if 'continue_allowed' in report:
        print('Position is an endpoint. Continue allowed:', report['continue_allowed'])
    if not report.get('continue_allowed', report['passed']):
        raise SystemExit('Pause: block QC failed')


if __name__ == '__main__':
    main()
