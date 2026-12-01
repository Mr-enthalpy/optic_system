# optic_system local development rules

This repository owns independent acquisition and calibration for two apparatus that must never be mixed: **system A**, the LCD near-pupil laboratory prototype, and **system B**, the Axon 20's own under-display camera reached through the separately authorized Camera2 probe. `docs/reports/2026-11-30-apparatus-register.md` owns the field-level description and the system-specific meaning of `gate`, `pass-through` and `P1/P2/P3`. A produced the 2026-10 measured kernels and stopped producing new PSF evidence on 2026-11-25; B is the admitted line for new evidence since then. Keep their hardware, native records, coordinates and physical evidence distinct. Do not describe A as optically equivalent to a phone, do not import A's pitch, pupil mask or display mapping into B, and do not claim a sensing mechanism from software tests.

## Ownership

## Default-path boundary

For PSF work, begin with `docs/psf-current-state.md` and `docs/roadmap.md`. The former is the sole execution-status/handoff record; update it after substantive progress or a changed blocker, linking evidence and the next action. Do not duplicate its progress table here or infer current steps from dated reports. Follow the dated amendments at the top of the physical model contract when older proposals conflict.

Most work preceding the 2026-12-01 current work is exploratory. Keep historical campaign drivers and probes in `experiments/`, dated evidence in `docs/reports/`, and private analysis assets in ignored storage. None are automatically imported, recommended or promoted into the current workflow. Preserve narrow existing admissions and negative evidence. Today's work also needs explicit validation; chronology is not acceptance. The README owns the minimal current entry path, and historical paths in reports refer to their acquisition commits.

## Implementation ownership

Own hardware control, calibration, raw observations, full-frame survey measurements, sensor-center estimation, dense measured ROI PSFs, basic optical diagnostics, and the physical per-band PSF model of system B — an equivalent periodic complex transmission, a Fraunhofer forward model, and its fitting and validation against raw measurements, all testable without importing `reconstruction`. That model is an optical forward model of one apparatus, not a learned surrogate of a reconstruction operator; kernels reach `reconstruction` only through an explicit admission step that records model version, parameters and validation-tier results.

Do not implement training, forward surrogates for reconstruction, classifiers, reconstruction models, mask optimization or complete spectral-cube reconstruction here. Wavelength dependence is measured under a fixed display state before any model is fitted to it. Dynamic display coding requires a separate experimental request. The user authorized the real-UDC task branch on 2026-11-25: `tasks/udc/` uses the existing Camera2 probe, while `tasks/measurement/` owns actually shared array operations. Do not invent LCD masks/pupil profiles, full-sensor geometry or gain-dB equivalents for phone data. Do not introduce peak identity/cluster/support-promotion PSF architectures, generic artifact registries/catalogs/bundles/provenance graphs/digest frameworks, speculative cross-repository APIs, plugins or general experiment schedulers without a concrete requested consumer. Prefer thin functions and explicit dataclasses; remove unused code and references instead of retaining deprecated/future placeholders.

## Hardware boundaries

- GUI -> control commands -> SessionController -> device/capture services. GUI must not own SDK calls or hardware lifecycle.
- Camera SDK access belongs in the sidecar. Preserve ZMQ and shared-memory isolation, private capture streams and no-hardware imports. Blocking task adapters are an explicit narrow exception to controller dispatch; do not grow a second control framework.
- LCD is a physical mono subpixel device. User/config selects display index and axis. Axis 0 is `[3H,W]`, axis 1 `[H,3W]`. Check physical shape, preserve metadata, pack RGB only at the device boundary. Never infer device identity from resolution or silently choose a desktop display.
- TLS uses optional `tls_c1` via `devices/tls_service.py`. No vendor GUI automation, low-level SDK calls in tasks, committed DLLs or mandatory SDK import. Set target and move are separate commands. Broadband zero-order uses `set_pass_through()`, never wavelength zero.
- Use typed `IlluminationSpec`. Hardware task runtime defaults to hardware; fake/missing-device/test-settle behavior must be explicit. CLI capture requires an explicit mode.
- The LCD laboratory pipeline retains its existing device bundle and RawCapture/Survey formats. UDC uses one externally arranged physical condition per `UDCCapturePlan`, fresh operator confirmation, native Camera2 records and selected-run export. Phone Camera2/RAW buffers stay in the Android app; do not route them through FlyCapture2 or manufacture a laboratory RawCapture. The UDC task currently records external monochromatic illumination; it does not command TLS or render display masks.
- Changes to startup/trigger/LCD/TLS semantics require matching documentation and meaningful no-hardware tests in the same change.

## Data contract

- Never delete acquired data without the user's explicit deletion request. Preserve raw frames before conversion; outputs must not overwrite measurements.
- RawCapture records physical masks/display identity, explicit illumination, requested/readback exposure and gain, frame extent, timestamps/settles, profile IDs and completion/failure facts. A row is completed only after corresponding frames and metadata are written. Capture completeness and run success are separate facts.
- Scientific calibration/alignment validity must not be inferred from software or smoke tests. Do not add training-readiness fields to physical acquisition records.
- The data path is RawCapture -> FullFramePSFSurvey -> sensor energy center or explicit ROI -> dense measured ROI PSF -> response analysis. Keep raw and full-frame measurements intact.
- LCD PSF-producing capture requires PupilProfile and a per-band pupil-open CameraProfile tied to that pupil. Broadband CameraProfile serves only broadband pupil scan. Check physical pupil/display identity and profile dependencies before LCD capture. These dependencies do not apply to a phone's integral display/camera assembly.
- Sensor center is a measured coordinate origin, not a crop-size policy. Record background, corrected energy, fallback and valid-pixel exclusions. ROI sizes come from experiment configuration; use explicit half-open sensor `(x,y,width,height)` and array `[H,W]` conventions. Reject mismatched frame extent, invalid shape and wavelength/display indices.
- Preserve relative intensity. Normalization, exposure scaling and bad-pixel correction must be explicit analysis operations on copies; do not overwrite observed intensity.
- Share array-level ROI/energy-center algorithms, not calibration validity or source-specific profiles. UDC coordinates remain `acquired_frame` until physical crop/CFA origin is independently established; cropping records parity offsets. A frame diagnostic is not a full-sensor center profile or a measured PSF by itself.
- Use small hardware-free `tasks/measurement/` helpers where actually needed. Local file versions are explicit; reject incompatible layouts. Only implement targeted historical conversion for real requested data.
- The run-status monitor is file-only and hardware-free. Missing optional diagnostics do not indicate monitor failure.

## Independent maintenance

Repository code must not hardcode usernames/drives, parent directory names, sibling source trees/virtual environments or Meta Repository locations. Driver/data/private config paths come from explicit configuration/environment. Keep experiments, environments, private settings and DLLs out of Git.

Maintain this repository's branches, commits, PRs and CI independently. The maintained default/development line is `udc-main`; retain historical branches without rewriting them. When used in the UDC Meta Repository, its root AGENTS.md owns research ontology, cross-repository planning and integration acceptance; this file owns local maintenance and data/hardware rules. Do not duplicate a total cross-repository roadmap here. Compatible commit combinations belong to Meta Repository Git Submodule pins, not a hand-maintained table in optic_system. Do not create Meta Repository or `.gitmodules` here unless requested.

Record experimental acceptance in dated reports under `docs/reports/`, with the actual acquisition commit, measured conditions, completeness checks and scientific limits. Keep raw data, generated outputs and machine-specific plans/launch helpers outside Git. Distinguish an experiment's deployed commit from a later software integration commit; do not claim the later code was hardware-tested merely because it contains those fixes. A historical report remains dated evidence, not a current deployment recipe or device default.

## Tests

Use this checkout's `.venv/Scripts/python.exe -m pytest -q`. Default tests must require no hardware or DLLs. Real camera/LCD/TLS tests are opt-in; report exactly whether they ran. Retain regressions for profile serialization/dependencies, calibration algorithms, raw commit failures, sensor coordinates/indexing and synthetic RawCapture -> Survey -> ROI intensity preservation. The scientific criterion is reliable traceable observations of wavelength-dependent diffraction and spectral/material information, not reconstruction PSNR or optimized mask conditioning.
