import hashlib
import json
from pathlib import Path
import sys

import pytest

from experiments.udc_hdr_psf import plate_550 as plate
from scripts.prepare_udc_condition import prepare


def cache(start):
    events = [f'{i} (ts={start+i/15:.6f}, wall=12:00:00.000) 9.68, -0.17, 0.03, '
              for i in range(50)]
    return dict(start='synthetic', end='synthetic', uptime=start+3.5,
                lines=['ICM20600 Accelerometer Non-wakeup: last 50 events', *events])


def test_plate_sequence(tmp_path):
    config = Path(plate.__file__).parents[2] / 'docs/reports/2026-12-13-plate-550.json'
    entries = prepare(json.loads(config.read_bytes()), tmp_path / 'packet')['entries']
    assert len(entries) == 16
    events = []

    def read():
        events.append('read')
        return cache(len(events)*10)

    for i, entry in enumerate(entries):
        assert entry['wavelength_nm'] == [None, 550, 550, None][i % 4]
        assert entry['frames'] == 6 and entry['data_partition'] == 'development'
        plan = Path(entry['plan']).stem
        target = tmp_path / plan

        def capture():
            events.append('capture')
            target.mkdir()

        def finish():
            events.append('audit')
            (target / 'verified-plan-audit.json').write_text(json.dumps([dict(id=plan, sha256='a'*64)]))

        plate.run_plan(tmp_path, plan, 1, read, lambda: events.append('prepare'), capture, finish)
        link = json.loads((target / 'gravity-link.json').read_bytes())
        assert link['run_id'] == plan
        for side in ('pre', 'post'):
            payload = (tmp_path / link['relative_to_session'] / f'{side}.json').read_bytes()
            assert hashlib.sha256(payload).hexdigest() == link[side+'_sha256']
            row = json.loads(payload)
            assert row['valid'] and row['gravity_m_s2'] == pytest.approx([9.68, -.17, .03])
        with pytest.raises(FileExistsError):
            plate.run_plan(tmp_path, plan, 1, read, finish, capture, finish)
    assert events == ['read', 'prepare', 'capture', 'read', 'audit']*16


def test_failed_capture_and_bad_witness(tmp_path):
    stale = cache(10)
    stale['uptime'] += 100
    def fail():
        raise RuntimeError('interrupted')

    with pytest.raises(RuntimeError, match='interrupted'):
        plate.run_plan(tmp_path, 'p', 1, lambda: stale, lambda: None, fail, fail)
    folder = tmp_path / 'gravity/p/1'
    assert not json.loads((folder / 'post.json').read_bytes())['valid']
    with pytest.raises(FileExistsError):
        plate.run_plan(tmp_path, 'p', 1, fail, fail, fail, fail)
    target = tmp_path / 'p'
    with pytest.raises(RuntimeError, match='interrupted'):
        plate.run_plan(tmp_path, 'p', 2, fail, lambda: None, target.mkdir, fail)
    other = tmp_path / 'gravity/p/2'
    assert 'interrupted' in json.loads((other / 'pre.json').read_bytes())['error']
    (target / 'verified-plan-audit.json').write_text('[{"id":"run","sha256":"test"}]')
    (other / 'post.json').write_text('{}')
    with pytest.raises(IOError, match='Changed witness'):
        plate.link_archive(tmp_path, 'p', 2)
    assert not (target / 'gravity-link.json').exists()


def test_entry_offline(tmp_path, monkeypatch):
    import sys
    from types import SimpleNamespace

    packet = tmp_path / 'packet'
    config = Path(plate.__file__).parents[2] / 'docs/reports/2026-12-13-plate-550.json'
    first = prepare(json.loads(config.read_bytes()), packet)['entries'][0]
    plan = Path(first['plan']).stem
    calls = []

    def remote(code):
        compile(code, '<offline>', 'exec')
        calls.append('gravity')
        return json.dumps(cache(10*len(calls)))

    def fake_command(command, check):
        name = Path(command[1]).name
        calls.append(name)
        assert check and command[2] == '0'
        if name == 'capture_one.py':
            (tmp_path / plan).mkdir()
        if name == 'audit.py':
            (tmp_path / plan / 'verified-plan-audit.json').write_text('[{"id":"fake","sha256":"test"}]')

    monkeypatch.setitem(sys.modules, 'stage', SimpleNamespace(
        packet=packet, dest=tmp_path, adbp='mock', remote=remote))
    monkeypatch.setitem(sys.modules, 'level', SimpleNamespace(SERIAL='mock'))
    monkeypatch.setattr(sys, 'path', sys.path.copy())
    monkeypatch.setattr(sys, 'argv', ['offline', '--ops', str(tmp_path), '--dense-ops',
                                    str(tmp_path), '--index', '0', '--hardware'])
    monkeypatch.setenv('UDC_PACKET', 'offline')
    monkeypatch.setenv('UDC_SESSION', 'offline')
    monkeypatch.setattr(plate.subprocess, 'run', fake_command)
    monkeypatch.setattr('builtins.input', lambda _: 'INSERTED')
    plate.main()
    assert calls == ['gravity', 'capture_one.py', 'gravity', 'one_ref_dense.py', 'audit.py']
    assert (tmp_path / plan / 'gravity-link.json').exists()

def test_override_requires_matching_qc(tmp_path):
    import hashlib

    qc = tmp_path / 'qc-08.json'
    qc.write_text('{"session": "S", "count": 8}')
    digest = hashlib.sha256(qc.read_bytes()).hexdigest()
    source = tmp_path / 'override.json'

    def write(payload):
        source.write_text(json.dumps(payload))

    valid = dict(session='S', index=8, qc_sha256=digest, reason='operator chose to continue')
    write(dict(valid, session='other'))
    with pytest.raises(RuntimeError):
        plate.check_override(source, digest, 8, 'S', tmp_path)
    write(dict(valid, qc_sha256='0'*64))
    with pytest.raises(RuntimeError):
        plate.check_override(source, digest, 8, 'S', tmp_path)
    write(dict(valid, reason='   '))
    with pytest.raises(RuntimeError):
        plate.check_override(source, digest, 8, 'S', tmp_path)

    write(valid)
    record = plate.check_override(source, digest, 8, 'S', tmp_path)
    archived = tmp_path / 'override-qc-08.json'
    assert record['reason'] == 'operator chose to continue'
    assert json.loads(archived.read_bytes())['qc_sha256'] == digest
    assert plate.check_override(source, digest, 8, 'S', tmp_path)['qc'] == 'qc-08.json'
    source.write_text(json.dumps(dict(valid, qc_sha256='1'*64)))
    with pytest.raises(RuntimeError):
        plate.check_override(source, digest, 8, 'S', tmp_path)

def test_replacement_config_is_one_b_block(tmp_path):
    config = Path(plate.__file__).parents[2] / 'docs/reports/2026-12-15-plate-actions-b-replacement.json'
    manifest = prepare(json.loads(config.read_bytes()), tmp_path / 'packet')
    entries = manifest['entries']
    assert len(entries) == 4
    assert [e['role'] for e in entries] == ['dark', 'anchor', 'anchor', 'dark']
    assert [e['module'] for e in entries] == ['action_B'] * 4
    assert [e['wavelength_nm'] for e in entries] == [None, 550, 550, None]
    assert {e['block'] for e in entries} == {'M02R'}
    assert manifest['optical_state_id'] == 'OAP_SPLIT_PLATE_ACTIONS_02'
    assert all(Path(e['plan']).stem.startswith('OAP_SPLIT_PLATE_ACTIONS_02_') for e in entries)


def test_replacement_session_requires_config(monkeypatch):
    monkeypatch.setattr(sys, 'argv', ['offline', '--ops', '.', '--dense-ops', '.', '--index', '0',
                                      '--hardware', '--actions', '--session', 'E1_PLATE_ACTIONS_02'])
    with pytest.raises(SystemExit):
        plate.main()
    monkeypatch.setattr(sys, 'argv', ['offline', '--ops', '.', '--dense-ops', '.', '--index', '0',
                                      '--hardware', '--actions', '--session', 'other_session'])
    with pytest.raises(SystemExit):
        plate.main()
