import json
import pytest
from scripts.prepare_udc_condition import prepare


def config():
    return dict(schema_version=1,optical_state_id='G0',source_description='synthetic',display_state='synthetic black',
                iso=100,frames=6,exposures_us=[100,400],geometric_path_mm=750,aperture_um=50,
                reserved_wavelengths_nm=[425],sequence=[dict(role='dark',wavelength_nm=None),
                dict(role='anchor',wavelength_nm=550),dict(role='development',wavelength_nm=450)])


def test_no_hardware_packet_order_and_no_overwrite(tmp_path):
    out=tmp_path/'new';result=prepare(config(),out)
    assert [a['role'] for a in result['entries']]==['dark','anchor','development']
    assert sum(a['frames'] for a in result['entries'])==36
    assert not result['hardware_executed'] and not result['scientific_protocol_frozen']
    plan=json.loads((out/result['entries'][1]['plan']).read_text())
    assert plan['raw_format']=='RAW_SENSOR' and all(b['display']=='black' for b in plan['batches'])
    with pytest.raises(FileExistsError):prepare(config(),out)


def test_reserved_data_cannot_leak_into_preflight(tmp_path):
    c=config();c['sequence']=[dict(role='preflight',wavelength_nm=425)]
    with pytest.raises(ValueError,match='Reserved'):prepare(c,tmp_path/'bad')
    assert not (tmp_path/'bad').exists()
    c['sequence'][0]['role']='validation'
    assert prepare(c,tmp_path/'held')['entries'][0]['role']=='validation'
