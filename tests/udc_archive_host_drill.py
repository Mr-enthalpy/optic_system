"""Explicit file-only host drill; camera/ADB/subprocess access is prohibited.

Run against a NEW scratch root, with a development archive receiver in parallel.
This is a synthetic backend, never an instrument or a scientific measurement.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
import tarfile

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tests'))
from test_udc_task_pipeline import install_synthetic_backend, plan
from tasks.udc import capture
from tasks.udc.archive import BatchArchiveGate, digest, write_json
from tasks.udc.plan import UDCBatch
from scripts import release_udc_batch


def event(root, kind, value):
    with (root / (kind + '.jsonl')).open('a', encoding='utf-8') as stream:
        stream.write(json.dumps(value) + '\n')


class FilePhone:
    def __init__(self, root, interrupt_delete=False):
        self.root = root
        self.source = (root / 'synthetic_phone').resolve()
        self.interrupt_delete = interrupt_delete

    def shell(self, args):
        if args == ['df', '-k', '/data']:
            return 'Filesystem 1K-blocks Used Available Use% Mounted\nsynthetic 200000000 10000000 190000000 5% /data'
        assert args[:2] == ['run-as', 'org.udc.rawprobe'], 'No real device commands allowed'
        verb = args[2]
        if args[3:] == ['files/captures'] and verb == 'ls':
            return '\n'.join(sorted(p.name for p in self.source.iterdir()))
        name = args[4] if verb == 'rm' else args[3]
        assert name.startswith('files/captures/')
        rel = name.removeprefix('files/captures/')
        path = (self.source / rel).resolve()
        assert path.is_relative_to(self.source) and path != self.source
        if verb == 'find':
            assert args[4:] == ['-type', 'f']
            return '\n'.join('files/captures/' + f.relative_to(self.source).as_posix() for f in path.rglob('*') if f.is_file())
        if verb == 'sha256sum':
            return digest(path) + '  ' + name
        assert args[2:4] == ['rm', '-rf'] and len(args) == 5
        assert re.fullmatch(r'run_1_[0-9a-f]{8}', rel), 'Only synthetic generated runs may be removed'
        assert path.parent == self.source
        for child in path.iterdir():
            assert child.is_file() and not child.is_symlink()
            child.unlink()
        path.rmdir()
        event(self.root, 'deletions', rel)
        if self.interrupt_delete:
            raise ConnectionError('Injected interruption AFTER synthetic unlink, BEFORE release receipt')
        return ''


def snapshot(root):
    def events(name):
        path = root / (name + '.jsonl')
        return [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
    return {'synthetic_only': True, 'capture_events': events('captures'), 'delete_events': events('deletions'),
            'remaining': sorted(p.name for p in (root / 'synthetic_phone').iterdir()),
            'sentinel': (root / 'synthetic_phone/keep_unrelated/sentinel.txt').read_text(),
            'pipeline': json.loads((root / 'pipeline/status/pipeline.json').read_text())}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--mode', choices=['run', 'recover', 'inspect'], required=True)
    parser.add_argument('--interrupt-delete', action='store_true')
    parser.add_argument('--timeout', type=float, default=20)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    with pytest.MonkeyPatch.context() as patch:
        def forbidden(*a, **k):
            raise AssertionError('No child process / ADB / camera allowed in host drill')
        patch.setattr(subprocess, 'run', forbidden)
        patch.setattr(subprocess, 'Popen', forbidden)
        if args.mode == 'run':
            root.mkdir(parents=True, exist_ok=False)
            install_synthetic_backend(root, patch)
            sentinel = root / 'synthetic_phone/keep_unrelated'
            sentinel.mkdir(); (sentinel / 'sentinel.txt').write_text('DO NOT DELETE')
            original_capture = capture.phone.capture_run
            original_export = capture.phone.export
            def synthetic_capture(device, **kwargs):
                state = original_capture(device, **kwargs)
                event(root, 'captures', state['run_id'])
                return state
            def synthetic_export(device, output, *, run_ids):
                result = original_export(device, output, run_ids=run_ids)
                with tarfile.open(output / 'original_export.tar', 'w') as tar:
                    tar.add(output / 'device_files/captures' / run_ids[0], arcname='captures/' + run_ids[0])
                write_json(output / 'export.json', {'sha256': digest(output / 'original_export.tar')})
                (output / 'app_logcat.txt').write_text('SYNTHETIC - NO CAMERA')
                return result
            device = FilePhone(root, args.interrupt_delete)
            patch.setattr(capture.phone, 'Device', lambda *a: device)
            patch.setattr(capture.phone, 'capture_run', synthetic_capture)
            patch.setattr(capture.phone, 'export', synthetic_export)
            try:
                capture.run_udc_capture_plan(plan(batches=(UDCBatch(1000, 3), UDCBatch(2000, 3))),
                    adb=Path('FORBIDDEN_SYNTHETIC_ONLY'), output=root / 'pipeline', condition_verified=True,
                    archive_gate=BatchArchiveGate(timeout=args.timeout, interval=.1))
            except (TimeoutError, ConnectionError) as error:
                write_json(root / 'injected-stop.json', {'error': str(error)})
        elif args.mode == 'recover':
            patch.setattr(release_udc_batch, 'Device', lambda *a: FilePhone(root))
            release_udc_batch.main(['--batch', str(root / 'pipeline/batch_000'), '--adb', 'FORBIDDEN_SYNTHETIC_ONLY', '--release-verified-phone-run'])
        result = snapshot(root)
        write_json(root / ('snapshot-' + args.mode + '.json'), result)
        print(json.dumps(result))


if __name__ == '__main__':
    main()
