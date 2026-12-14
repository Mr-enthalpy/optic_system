"""Matched timing and operator events for the six plate intervention blocks."""
import json
import time
from datetime import datetime, timezone
from pathlib import Path

TARGET_SECONDS = 420
TOLERANCE = 45


def utc():
    return datetime.now(timezone.utc).isoformat()


def confirm(folder, event, state, store, file_mode):
    request = dict(event=event, expected=state, requested_utc=utc())
    ready = folder / f'{event}-ready.json'
    token = folder / f'{event}-token.txt'
    if token.exists():
        raise RuntimeError('Stale confirmation token')
    store(ready, request)
    if file_mode:
        print(f'Confirm {state} via {token}', flush=True)
        deadline = time.monotonic()+300
        while not token.exists():
            if time.monotonic() >= deadline:
                raise RuntimeError('Operator confirmation timed out')
            time.sleep(.5)
        answer = token.read_text(encoding='utf-8-sig').strip()
    else:
        answer = input(f'{folder.parent.name} {event}: confirm stop {state}: ')
    if answer != state:
        raise RuntimeError('Wrong stop state')
    store(folder / f'{event}.json', dict(**request, confirmed_utc=utc(), stop=state))


def wait_until(target):
    remaining = target-time.time()
    if remaining > 0:
        time.sleep(remaining)


def act(stage, index, folder, module, tune, store, file_mode):
    """Invoked after pre-witness. The first exposure launch is the scheduling clock."""
    slot = index % 4
    if slot != 2:
        state = 'REMOVED' if slot == 1 else 'INSERTED'
        if slot == 1:
            store(folder / 'tls.json', tune(550, 550))
        confirm(folder, 'condition', state, store, file_mode)
        if slot == 1:
            time.sleep(10)
    else:
        first = Path(stage.m['entries'][index-1]['plan']).stem
        link = json.loads((stage.dest / first / 'gravity-link.json').read_bytes())
        path = stage.dest / link['relative_to_session'] / 'launch.json'
        start = json.loads(path.read_bytes())['epoch']
        wait_until(start+180)
        store(folder / 'intervention.json', dict(module=module, utc=utc(), elapsed=time.time()-start))
        if module == 'action_B':
            confirm(folder, 'insert', 'INSERTED', store, file_mode)
            time.sleep(30)
            confirm(folder, 'remove', 'REMOVED', store, file_mode)
        elif module == 'action_C':
            store(folder / 'outbound.json', tune(450, 550))
            time.sleep(30)
            store(folder / 'return.json', tune(550, 450))
        elif module != 'action_A':
            raise ValueError('Unknown action')
        store(folder / 'completed.json', dict(utc=utc(), elapsed=time.time()-start))
        wait_until(start+TARGET_SECONDS-15)
        store(folder / 'tls.json', tune(550, 550))
        store(folder / 'condition.json', dict(stop='REMOVED', confirmed_utc=utc(),
                                               source='same open state' if module != 'action_B' else 'remove.json'))
        wait_until(start+TARGET_SECONDS)
    store(folder / 'launch.json', dict(epoch=time.time(), utc=utc()))


def verify(folder, entry, slot, read):
    state = 'REMOVED' if slot in (1, 2) else 'INSERTED'
    if read(folder / 'condition.json')['stop'] != state:
        raise ValueError('Incorrect exposure condition')
    if slot not in (1, 2):
        return
    hold = read(folder / 'tls.json')
    if hold['moved'] or abs(hold['initial']['current_wavelength_nm']-550) > .5:
        raise ValueError('Unexpected movement on hold')
    if slot != 2:
        return
    module = entry['module']
    intervention = read(folder / 'intervention.json')
    if intervention['module'] != module:
        raise ValueError('Intervention mismatched')
    for filename, expected in [('insert', 'INSERTED'), ('remove', 'REMOVED')]:
        path = folder / (filename+'.json')
        if module == 'action_B':
            if read(path)['stop'] != expected:
                raise ValueError('Missing manual action')
        elif path.exists():
            raise ValueError('Unexpected stop action')
    for filename, src, dst in [('outbound', 550, 450), ('return', 450, 550)]:
        path = folder / (filename+'.json')
        if module != 'action_C':
            if path.exists():
                raise ValueError('Unexpected tuning')
            continue
        log = read(path)
        if not log['moved'] or log['requested_nm'] != dst:
            raise ValueError('Missing tuning movement')
        for row, wave in [(log['initial'], src), (log['final'], dst)]:
            if (row['grating'] != 1 or row['moving'] or not row['connected']
                    or not abs(row['current_wavelength_nm']-wave) <= .5):
                raise ValueError('Invalid tuning readback')

    return dict(start_s=intervention['elapsed'], end_s=read(folder / 'completed.json')['elapsed'])
