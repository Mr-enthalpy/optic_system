> Historical evidence / exploration, outside the current default workflow. Preserve dated observations and negative results; this is not a current operating recipe or blanket scientific acceptance. See [report navigation](README.md).

# R0a · System B session register

Operator confirmation, 2026-11-30. The current beam runs from the monochromator exit to the phone. The phone display is the single registered periodic optical structure. The 50 µm exit pinhole fully masks the slit. Available exit pinholes are 20, 50 and 100 µm. Only the exit insert is exchanged. Remount repeatability has no measured bound. Linewidth remains unmeasured and no output power curve is available. Measuring power needs a separate optical arrangement. Any 550 nm pinhole scan needs separate authorization. The prototype apparatus has no role in this model.

Each table below concerns one historical session. Operator confirmation of the present setup and driver defaults do not populate missing capture keys.

## B1 · udc_hdr_psf_20261127

Keys refer to the local export remote_progress.json of progress.json, SHA-256 98597850757327582402031bb5ab64d938355a5dae8f9e309d737944a5755679. Acquisition repo_commit = e0290aaf44eae414c094ccdcdc8bc4cfa6d897a2. Each accepted attempt also carries its own driver_sha256 and run_ids.

| Field | Value and capture key |
|---|---|
| Exit pinhole diameter | 50 µm · geometry.pinhole_um |
| Source distance | 750 mm · geometry.distance_mm |
| Periodic structures in beam | 来源待核 |
| Display state | Software black, brightness 1.0, vendor patch unverified · plan.json display_state (spot-checked capture identified below) |
| Lens | 3.56 mm, f/2 · geometry.focal_mm, geometry.f_number |
| Sensor | quad-CFA BGGR, 2×2 binned, 3264×2448 · geometry.sensor |
| Settings and exposure tiers | 450, 500, 550, 600, 650 nm · accepted_bands[*].wavelength_nm; exact exposure lists in accepted_bands[*].tiers_us (µs), acquisition order in capture_order_us of the same entry |

## B2 · udc_rotation_20261127_trial450

| Field | Value and capture key |
|---|---|
| Exit pinhole diameter | 50 µm · plan.json source_description |
| Source distance | 750 mm · plan.json source_distance_mm |
| Periodic structures in beam | 来源待核 |
| Display state | Software black, brightness 1.0, vendor patch unverified · plan.json display_state (spot-checked capture identified below) |
| Lens | 来源待核 |
| Sensor | Quad-CFA, 2×2 binned, RAW_SENSOR · plan.json source_description and raw_format |
| Settings and exposure tiers | Spot-checked 450 nm, 2000/8000/32000/128000/400000 µs · plan.json illumination.wavelength_label_nm and batches[*].exposure_us. Other brackets 来源待核 |

## Two-angle recheck · udc_450_recheck_20261127

| Field | Value and capture key |
|---|---|
| Exit pinhole diameter | 50 µm · plan.json source_description |
| Source distance | 750 mm · plan.json source_distance_mm |
| Periodic structures in beam | 来源待核 |
| Display state | Software black, brightness 1.0, vendor patch unverified · plan.json display_state (spot-checked capture identified below) |
| Lens | 来源待核 |
| Sensor | Quad-CFA, 2×2 binned, RAW_SENSOR · plan.json source_description and raw_format |
| Settings and exposure tiers | Spot-checked 450 nm, 2000/8000/32000/128000/400000 µs · plan.json illumination.wavelength_label_nm and batches[*].exposure_us. Other brackets 来源待核 |

The local derived change_analysis.json records tiers_us.core and tiers_us.halo for 450, 550 and passthru. These selected analysis exposures do not establish the full capture ladder. Complete these cells from native per-bracket records when accessible.

Native plan spot checks on the acquisition host used captures/band_450nm_try0/plan.json, captures/P1_450nm/plan.json and captures/S1_450nm_a/plan.json respectively. Plan fields describe the recorded arrangement. B1 exposure matching in the collapse uses native frame result readbacks.
