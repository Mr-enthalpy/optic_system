"""Prepare one optical-state packet; validates plans only, never operates hardware."""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tasks.udc.plan import UDCCapturePlan, UDCBatch
from tasks.illumination import IlluminationSpec


def prepare(config, output):
    if config.get('schema_version') != 1:
        raise ValueError('Expected preparation schema_version=1')
    state = config['optical_state_id']
    if not state or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in state):
        raise ValueError('Unsafe optical_state_id')
    reserved = set(config['reserved_wavelengths_nm'])
    sequence = config['sequence']
    if not sequence:
        raise ValueError('Empty sequence')
    allowed_item_keys = {'role', 'wavelength_nm', 'exposures_us', 'iso', 'frames',
                         'module', 'block', 'data_partition'}
    plans = []
    for i, item in enumerate(sequence):
        unknown = set(item) - allowed_item_keys
        if unknown:
            raise ValueError(f'Unknown sequence fields: {sorted(unknown)}')
        role, wave = item['role'], item['wavelength_nm']
        if role not in ('dark', 'preflight', 'anchor', 'development', 'screening', 'validation'):
            raise ValueError('Unknown observation role')
        if (role == 'dark') != (wave is None):
            raise ValueError('Only dark observations have no wavelength')
        if role != 'dark' and ((wave in reserved) != (role == 'validation')):
            raise ValueError('Reserved wavelengths cannot enter development/preflight/anchor/screening')
        exposures = item.get('exposures_us', config['exposures_us'])
        if not isinstance(exposures, list) or not exposures:
            raise ValueError('exposures_us must be a nonempty list of positive integers')
        iso = item.get('iso', config['iso'])
        frames = item.get('frames', config['frames'])
        if not isinstance(frames, int) or isinstance(frames, bool) or frames <= 0:
            raise ValueError('frames must be a positive integer')
        plan = UDCCapturePlan(
            plan_id=f'{state}_{i:04d}_{role}', condition='dark' if role == 'dark' else 'point',
            source_description=f"{config['source_description']}; optical_state={state}; role={role}; "
                               'source_distance_mm records geometric path only, not a free-space conjugate; '
                               'preparation does not confirm the current physical condition',
            display_state=config['display_state'], iso=iso, raw_format='RAW_SENSOR', pair='none',
            batches=tuple(UDCBatch(t, frames, display='black') for t in exposures),
            illumination=None if role == 'dark' else IlluminationSpec('monochromatic', wave, None),
            source_distance_mm=config['geometric_path_mm'], aperture_diameter_um=config['aperture_um'])
        UDCCapturePlan.from_dict(plan.to_dict())
        plans.append((item, plan))
    output = Path(output)
    output.mkdir(parents=True, exist_ok=False)
    manifest = {'schema_version':1, 'optical_state_id':state, 'hardware_executed':False,
                'scientific_protocol_frozen':False, 'entries':[]}
    for item, plan in plans:
        name=plan.plan_id+'.json'
        (output/name).write_text(json.dumps(plan.to_dict(),indent=2),encoding='utf-8')
        manifest['entries'].append(dict(item, plan=name, frames=sum(b.frames for b in plan.batches)))
    (output/'preparation.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    return manifest


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config',required=True,type=Path)
    parser.add_argument('--output',required=True,type=Path)
    args=parser.parse_args()
    result=prepare(json.loads(args.config.read_text(encoding='utf-8-sig')),args.output)
    print(json.dumps({'plans':len(result['entries']),'frames':sum(v['frames'] for v in result['entries']),
                      'hardware_executed':False,'scientific_protocol_frozen':False}))


if __name__=='__main__':main()
