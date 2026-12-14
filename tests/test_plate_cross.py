"""Hardware-free plate control regression and complete command-line rehearsal."""
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from devices.tls_service import TLSStatus
from experiments.udc_hdr_psf import plate_550, plate_qc, plate_wave
from scripts.prepare_udc_condition import prepare


class Mono:
    grating = 1
    current = 550

    def get_status(self):
        return TLSStatus(connected=True, grating=self.grating, serial_number='fake',
                         current_wavelength_nm=self.current)

    def set_wavelength_nm(self, value):
        self.target = value

    def move(self):
        self.current = self.target


def test_wrong_grating_and_start():
    mono = Mono()
    mono.grating = 2
    with pytest.raises(RuntimeError, match='state'):
        plate_wave.tune(mono, 'fake', 450, 550)
    mono.grating = 1
    with pytest.raises(RuntimeError, match='initial'):
        plate_wave.tune(mono, 'fake', 450, 600)
    assert mono.current == 550


@pytest.mark.parametrize('actions', [False, True])
def test_all_cross_plans(tmp_path, monkeypatch, actions):
    config = Path(plate_550.__file__).parents[2] / 'docs/reports/2026-12-13-plate-cross.json'
    if actions:
        config = config.with_name('2026-12-14-plate-actions.json')
    packet = tmp_path / 'packet'
    manifest = prepare(json.loads(config.read_bytes()), packet)
    entries = manifest['entries']
    if actions:
        assert [e['module'] for e in entries[2::4]] == ['action_'+a for a in 'ABCCBA']
        assert all(e['wavelength_nm'] in (None, 550) for e in entries)
    else:
        assert [e['wavelength_nm'] for e in entries[2::4]] == [
            550, 450, 650, 500, 600, 550, 550, 600, 500, 650, 450, 550]
    dest = tmp_path / ('E1_PLATE_ACTIONS_01' if actions else 'E1_PLATE_CROSS_01')
    mono = Mono()
    moves = []
    calls = []

    def cache():
        lines = ['ICM20600 Accelerometer Non-wakeup: last 50 events']
        lines.extend(f'{i} (ts={i/15:.6f}, wall=12:00:00.000) 9.68, -0.17, 0.03, '
                     for i in range(50))
        return dict(lines=lines, uptime=3.5, start='fake', end='fake')

    def remote(code):
        compile(code, '<mock>', 'exec')
        if 'sensorservice' in code:
            return json.dumps(cache())
        args = {}
        exec(code.split('"""Station-side')[0], args)
        row = plate_wave.tune(mono, args['serial'], args['wave'], args['prior'])
        moves.append(row['moved'])
        return json.dumps(row)

    def call(args, check):
        i = int(args[-1])
        plan = Path(entries[i]['plan']).stem
        target = dest / plan
        name = Path(args[1]).name
        calls.append(name)
        if name == 'capture_one.py':
            target.mkdir()
        elif name == 'one_ref_dense.py':
            folder = target / 'reference' / str(i)
            folder.mkdir(parents=True)
            for suffix in ('bin', 'csv'):
                (folder / ('spectrum.'+suffix)).write_bytes(b'fake')
            checksum = hashlib.sha256(b'fake').hexdigest()
            doc = dict(measurement_id=str(i), plan_id=plan, nominal_nm=entries[i]['wavelength_nm'],
                       session=dest.name, scan_count=4, conditions='open', source='hardware',
                       raw_sha256=checksum, csv_sha256=checksum, plan_sha256=plate_qc.digest(packet / (plan+'.json')))
            plate_550.store(folder / 'reference.json', doc)
        else:
            assert name == 'audit.py'
            plate_550.store(target / 'verified-plan-audit.json', [dict(
                id=str(i), sha256='fake', exposure_us=400000, start_ms=i*240000, end_ms=i*240000+9000)])

    stage = SimpleNamespace(packet=packet, m=manifest, dest=dest, adbp='mock', rrepo='.',
                            remote=remote)
    monkeypatch.setitem(sys.modules, 'stage', stage)
    monkeypatch.setitem(sys.modules, 'plate_center', SimpleNamespace())
    monkeypatch.setitem(sys.modules, 'gravity_baseline', SimpleNamespace(read=cache))
    monkeypatch.setitem(sys.modules, 'level', SimpleNamespace(SERIAL='mock'))
    monkeypatch.setattr(sys, 'path', sys.path.copy())
    monkeypatch.setenv('UDC_PACKET', 'offline')
    monkeypatch.setenv('UDC_SESSION', 'offline')
    monkeypatch.setattr(plate_550.subprocess, 'run', call)
    clock = [1000.]
    monkeypatch.setattr(plate_550.time, 'time', lambda: clock[0])
    monkeypatch.setattr(plate_550.time, 'sleep', lambda seconds: clock.__setitem__(0, clock[0]+seconds))
    monkeypatch.setattr('builtins.input', lambda prompt: 'INSERTED' if 'INSERTED' in prompt else 'REMOVED')
    monkeypatch.setattr(plate_qc, 'bind', lambda _: (150., 150.))
    y, x = np.indices((300, 300))
    image = 30 + 8*np.cos(1.31*x) + 7*np.sin(.994*y) + 4*np.cos(.1*x+.07*y)
    raw = np.full((5, 300, 300), 64.)
    light = image + np.arange(5)[:, None, None]*.01
    dark = np.zeros_like(light)

    def load(center, i, origin):
        return raw, dark if i%4 in (0, 3) else light, np.arange(5)+420e9*i

    monkeypatch.setattr(plate_qc, 'load', load)
    # Full numerical path is replayed separately on archived RAW.
    monkeypatch.setattr(plate_qc, 'carriers', lambda *args: None)
    monkeypatch.setattr(plate_qc, 'compare', lambda *args: dict(stable=not actions, valid=True))
    monkeypatch.setattr(plate_qc, 'displacement', lambda *args: (np.zeros(2), 1., .1))
    for i in range(len(entries)):
        monkeypatch.setattr(sys, 'argv', ['test', '--hardware', '--actions' if actions else '--cross', '--index', str(i),
                            '--session', dest.name, '--tls-serial', 'fake', '--sdk-dir', '.',
                            '--ops', '.', '--dense-ops', '.', '--plate-ops', '.'])
        plate_550.main()
    assert calls == ['capture_one.py', 'one_ref_dense.py', 'audit.py']*len(entries)
    if actions:
        assert len(moves) == 16 and sum(moves) == 4
        report = plate_qc.read(dest/'qc-24.json')
        assert report['continue_allowed'] and not report['passed']
        assert report['dark_gap_limit_min'] == 25.0
        assert len([p for p in report['pairs'] if p['within_block']]) == 6
        assert len(list(dest.glob('gravity/*/*/insert.json'))) == 2
        assert len(list(dest.glob('gravity/*/*/remove.json'))) == 2
        assert len(list(dest.glob('gravity/*/*/post.json'))) == 24
        for i in range(1, 24, 4):
            first, second = [plate_qc.read(dest/'gravity'/Path(entries[j]['plan']).stem/'1/launch.json')
                             for j in (i, i+1)]
            assert second['epoch']-first['epoch'] == 420
        timing = dest/'gravity'/Path(entries[2]['plan']).stem/'1/completed.json'
        original = timing.read_bytes()
        timing.write_text('{"elapsed":370}')
        assert not plate_qc.evaluate(stage, None, 4, (150, 150))['continue_allowed']
        timing.write_bytes(original)
        last = dest / Path(entries[3]['plan']).stem / 'verified-plan-audit.json'
        original_audit = last.read_bytes()
        audit = json.loads(original_audit)
        audit[0]['start_ms'] += 540000
        audit[0]['end_ms'] += 540000
        last.write_text(json.dumps(audit))
        relaxed = plate_qc.evaluate(stage, None, 4, (150, 150))
        assert relaxed['blocks'][0]['gap_min'] == pytest.approx(21.0)
        assert relaxed['continue_allowed']
        audit[0]['start_ms'] += 300000
        audit[0]['end_ms'] += 300000
        last.write_text(json.dumps(audit))
        assert plate_qc.evaluate(stage, None, 4, (150, 150))['blocks'][0]['gap_min'] == pytest.approx(26.0)
        assert not plate_qc.evaluate(stage, None, 4, (150, 150))['continue_allowed']
        last.write_bytes(original_audit)
        raw[:, 150, 150] += 51
        assert not plate_qc.evaluate(stage, None, 4, (150, 150))['continue_allowed']
        return
    assert len(moves) == 24 and sum(moves) == 16
    assert len(list(dest.glob('gravity/*/*/pre.json'))) == 48
    assert len(list(dest.glob('gravity/*/*/post.json'))) == 48
    report = plate_qc.read(dest/'qc-48.json')
    assert report['passed'] and len(report['blocks']) == 12
    assert len([p for p in report['pairs'] if p['nm'] != 550]) == 4
    raw[:, 150, 150] += 51
    assert not plate_qc.evaluate(stage, None, 4, (150, 150))['passed']
    (dest / Path(entries[0]['plan']).stem / 'reference/0/spectrum.csv').write_bytes(b'bad')
    with pytest.raises(ValueError, match='corrupt reference'):
        plate_qc.evidence(stage, 0)


def test_manual_pair_requires_distinct_tokens(tmp_path, monkeypatch):
    from experiments.udc_hdr_psf import plate_actions
    def reply(_):
        for event, state in [('insert', 'INSERTED'), ('remove', 'REMOVED')]:
            token = tmp_path / f'{event}-token.txt'
            if (tmp_path / f'{event}-ready.json').exists() and not token.exists():
                token.write_text(state)
                return
        pytest.fail('Missing prompt')
    monkeypatch.setattr(plate_actions.time, 'sleep', reply)
    for event, state in [('insert', 'INSERTED'), ('remove', 'REMOVED')]:
        plate_actions.confirm(tmp_path, event, state, plate_550.store, True)
        with pytest.raises(RuntimeError, match='Stale'):
            plate_actions.confirm(tmp_path, event, state, plate_550.store, True)
