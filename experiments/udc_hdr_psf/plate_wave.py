"""Station-side wavelength readback and movement for the fixed-grating control."""
from dataclasses import asdict
from datetime import datetime, timezone
import json
import time


def tune(service, serial, wave, prior):
    def status():
        row = service.get_status()
        if (not row.connected or row.serial_number != serial or row.grating != 1
                or row.moving or row.last_error or row.current_wavelength_nm is None):
            raise RuntimeError(f'Unexpected monochromator state: {row}')
        return row

    before = status()
    if prior is not None and not abs(before.current_wavelength_nm-prior) <= .5:
        raise RuntimeError('Unexpected initial wavelength')
    moved = abs(before.current_wavelength_nm-wave) > .5
    if moved:
        if wave == prior:
            raise RuntimeError('Unexpected wavelength before a stationary control')
        service.set_wavelength_nm(wave)
        service.move()
    time.sleep(10)
    after = status()
    if not abs(after.current_wavelength_nm-wave) <= .5:
        raise RuntimeError(f'Wrong wavelength: {after}')
    return dict(time_utc=datetime.now(timezone.utc).isoformat(), initial=asdict(before),
                final=asdict(after), moved=moved, requested_nm=wave)


if __name__ == '__main__':
    from devices.tls_service import TLSService
    device = TLSService(default_serial_number=serial)
    try:
        device.connect()
        print(json.dumps(tune(device, serial, wave, prior)))
    finally:
        device.close()
