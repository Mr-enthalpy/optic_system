# 2026-11-30 Apparatus register: two systems, not one

**2026-12-08 · System B rebuild decision.** The operator reports that the previous setup has been dismantled. The planned baseline is direct pinhole illumination through a non-polarizing beam splitter, with one arm feeding the Axon 20 UDC and the other the FieldSpec collecting head. The proposed path omits the powered OAP. Assembly, distances, arm assignments, phone orientation and return-spot location await field registration. The original approximately 115 + 635 mm path and A/B/C poses belong to the historical measurements.

Status: **documentation and provenance only. No new optical measurement, no new
capture, no change to any registered analysis.** This record exists because two
different apparatus have been described with the same words, and the overlap has
already produced wrong attributions inside otherwise correct reports.

Written after the 2026-11-27 B2 session, when a review of the modelling
assumptions exposed that the words *gate*, *pass-through* and *LCD* do not mean
the same thing on the two rigs.

## 1. The two systems

| | **A. LCD near-pupil prototype** | **B. Axon 20 under-display camera** |
| --- | --- | --- |
| New results from | 2026-10-17 | 2026-11-25 (migration); first PSF evidence 2026-11-27 |
| Source | xenon lamp + Zolix Omni-lambda monochromator, fixed point target | same monochromator, 50 um pinhole, approximately 750 mm folded optical path to the phone; see 2026-12-01 clarification below |
| Diffracting element | **external monochrome LCD**, physical 2560 x 1620, logical 2560 x 540 x 3 | **the phone's own display layer**, in the path whether we want it or not |
| Detector | PointGrey / FlyCapture2, RAW8 BayerGB 2048 x 2448 | Axon 20 front (under-display) camera, `RAW_SENSOR` 3264 x 2448, quad-CFA BGGR, 2 x 2 binned, ISO 100 |
| Display state | the LCD *is* the object | full-screen software black overlay, shading off, tonemap `high_quality` |
| Calibrated | pupil mask profile, LCD mapping, exposure tiers, dark | black/white level, exposure response, Bayer phase, RAW provenance |
| Not calibrated | source spectral purity, absolute radiometry | OLED layout, vendor UDC patch state, absolute radiometry, field dependence |

**B contains no LCD.** Its periodic structure is the one structure we have no
layout for. That is the same position DISCNet described for this phone.

### 2026-12-01 operator clarification: powered folded source path

The operator identifies an LBTEK **MPM10101-90-AG off-axis parabolic mirror**, mounted using the **MPSM1TA adapter**, and a **PS05-50H precision pinhole**. Manufacturer specifications give mirror diameter 25.4 mm, reflected focal length 101.6 mm and 90-degree off-axis angle; the pinhole diameter is 50±3 um. See the linked official specifications in the [return-path report](2026-12-01-ghost-return-model.md).

The ordering is pinhole -> OAP -> phone UDC. Approximate distances are **115 mm from pinhole to mirror centre along the optical path**, and **635 mm mirror to phone**. The operator confirms that collimation was the alignment goal. This is not a measured collimation result. The 750 mm sum is a geometric path length, **not an equivalent free-space point-source distance** through this powered mirror. The initial plane-fold interpretation is withdrawn; acquisition records are preserved.

The source-end structure can reflect returning light. A screen -> OAP -> source-end -> OAP -> screen return is one candidate; UDC-internal multiple reflections are another. B/C pose changes were produced by slight phone rotation, changing the screen-normal/incidence angle. Neither the exact pivot nor wavefront is measured. The simple external paraxial candidate matches reversed motion near the nominal focus but disagrees when the reported 115 mm is used literally; this mismatch remains open, not silently absorbed into a fitted distance.

System A's apparatus record is `2026-10-17-fixed-display-psf.md`; system B's is
`2026-11-27-udc-five-band-psf-sweep.md` (geometry table) plus
`2026-11-26-udc-raw-provenance.md` (detector).

## 2. Words that mean different things on the two rigs

| Word | On A | On B | Correct reading on B |
| --- | --- | --- | --- |
| `gate` | the physical pupil mask | a **data-acceptance criterion** (`B/R`, `R/G` ratios) | there is no aperture in B's path |
| `pass-through` | not used | `TLS set_pass_through()`: monochromator at zero order, **broadband white** | removes the *wavelength selection*, not the diffracting structure |
| `P1 / P2 / P3` | not used | three mount rolls of the phone | unrelated to band |
| `band` | monochromator setting | monochromator setting | same meaning |
| `LCD` | the diffracting element | **absent** | any "LCD grid" in a B report is leftover wording |

The `gate` mismatch is the dangerous one: B has no adjustable aperture at all
(the 2026-11-25 setup record says so explicitly), so no quantity of the form
`L/d` can be attributed to a gate on B.

The `pass-through` mismatch is the one that reached a published conclusion. On B
it is a **broadband zero-order white**, captured as a geometry/zero-order anchor,
not a structural control: the display is still in the light path. Any statement
of the form "the pass-through has no grating in the path" is false for B.

## 3. Which report belongs to which system

| Report | System | Note |
| --- | --- | --- |
| `2026-10-17-fixed-display-psf.md` | A | first accepted fixed-display measurement |
| `2026-10-19-21-band-fixed-display-psf.md` | A | source of the frozen 21-band reconstruction protocol |
| `2026-11-23-axon20-exposure-response.md` | B | phone only, no PSF claim |
| `2026-11-25-udc-band-camera-parameters.md` | B | 31 nominal bands, exposure selection |
| `2026-11-25-udc-roi-psf-processing.md` | B | crops and unit-total kernels from B |
| `2026-11-26-udc-raw-provenance.md` | B | detector-side audit |
| `2026-11-27-udc-five-band-psf-sweep.md` | B | was misclassified in the root README as A; corrected |
| `2026-11-27-b2-rotation-method.md` | B | had one leftover "LCD grid" phrase; corrected |
| `2026-11-27-b2-rotation-result.md` | B | had one false "no grating in the path"; corrected |

## 4. Corrections this register makes to earlier text

Each item was corrected in place in the same change set as this register, not left
for a later reader to notice. The original wording is quoted so the edit is
auditable.

1. **Root README.** The five-band sweep was described as "the LCD prototype's own"
   and "not a phone-UDC measurement". It is system B: the phone's front camera
   through the phone's own display. The README now labels the two tracks
   separately — the frozen reconstruction track on A kernels, and the measurement
   track on B.
2. **B1 report status line** says "the LCD-camera prototype's PSF"; its own
   geometry table says phone front camera. The status line is leftover wording.
3. **B2 method report** says the spot is "whatever mixture of pinhole, LCD grid
   and lens produced it". On B there is no LCD grid.
4. **B2 result report addendum** reasons from "the pass-through, which has no
   grating in the path". On B the pass-through is broadband white and the
   display remains in the path, so it is not a structural control.
5. **Root AGENTS.md and README** stated that *the* layout "is not optically
   equivalent to a real under-display camera" and that *its* PSFs "cannot be
   extrapolated to a phone". That is true of A. B *is* a phone UDC path and needs
   its own limits instead, not A's. Both files now carry the two-system split, and
   the root ontology names B as the admitted measurement line.

## 5. What survives, what is weakened, what is unaffected

**Unaffected** (independent of the apparatus mix-up):

* the B2 radii were unmeasurable and its band split is void (A0 result);
* the core is saturated at every tier in the B2 ladders;
* the registered `unresolved` verdict, and the harmonic-phase check;
* the re-shoot's azimuthal null: 0.13 deg measured against 17.28 deg expected.

**Weakened** (the control did less than claimed):

* "the same 12 % residual is present with no grating in the path, so it is the
  apparatus" now supports only "**it is not tied to the monochromator's
  wavelength selection**". The residual is still real, still replicated at 450,
  550 and broadband, and still not a rotation.
* "the pass-through shows the same star, so the star is not the structure" is no
  longer available. Read correctly it says the opposite is possible: the star is
  present with broadband light too, which is consistent with the star belonging
  to the display rather than to the source.

**Strengthened** (a claim that had been too weak):

* the azimuthal structure being identical for 450, 550 and broadband white is
  evidence *for* a display-borne structure, not against it.

## 6. Measured geometry of system B

Taken from the session driver's own header (`scripts/udc_hdr_psf/drive_b1.py`),
not from prose in the reports:

| Field | Value |
| --- | --- |
| source | 50 um pinhole, 750 mm (75 cm) from the phone |
| lens | f = 3.56 mm, f/2 |
| detector | quad-CFA BGGR, read out 2 x 2 binned, `RAW_SENSOR` 3264 x 2448 -> 1632 x 1224 |
| display | phone's own layer, driven black |
| reference paper | 1 m geometry; this rig is not a reproduction of it |

The 750 mm figure above preserves the historical driver record for B. The
2026-12-01 clarification supersedes its use as a free-space optical conjugate;
see the powered folded path above. Do not import system A geometry.

## 7. Session data

| Session | System | Contents |
| --- | --- | --- |
| `D:\datasets\axon20\udc_hdr_psf_20261127\` | B | B1: five bands, 4x HDR ladder, darks, gate, broad-band pass-through, fusion manifest. Driver default output path; confirm the actual run root on the acquisition host before moving data |
| `D:\datasets\axon20\udc_rotation_20261127_trial450\` | B | B2: 9 brackets, `tilt.jsonl`, per-radius and harmonic rotation records |
| `D:\datasets\axon20\udc_450_recheck_20261127\` | B | re-shoot S1/S2: 8 brackets + pass-through, darks, `change_analysis.json` |
| `spectral21_20261018_reset01` | A | the admitted 21-band sweep, on the legacy acquisition host |
| `udc_psf_20261125`, `udc_raw_provenance_20261126`, `udc_dark_acceptance_20261125` | B | ROI PSF crops, detector provenance audit, dark acceptance |

All B sessions stay outside Git. Nothing above was read during this review; the
table records where data is, not that it was re-verified.

## 8. Facts still unconfirmed

These are the inputs the modelling work cannot proceed without. They are
recorded here so the next session asks for them instead of assuming them.

1. **How many periodic structures are in B's path.** The phone's display layer
   certainly is. Whether the external LCD was physically removed from the bench
   before the B sessions, or merely left dark and out of focus, is not recorded.
2. **Whether the external LCD's pitch is known from its specification.** If it
   is, and if both structures appear in one frame, the LCD is an in-frame length
   ruler for the display period that needs no absolute calibration of `f` or of
   the sensor pitch. If it is not, that route is closed.
3. **Whether the 50 / 100 / 200 um pinholes are available and can be swapped
   without disturbing the mount.** This is the only single-variable way to test
   whether the halo width is set by source angular size.
4. **The monochromator's FWHM and power curve over 450-650 nm.** Without them a
   "band" is a setting, not a spectrum, and no absolute `T(lambda)` can be
   reported.

## 9. Interface for the PSF modelling work

* The design contract for that work is `2026-11-30-psf-model-contract.md`: model
  form, per-parameter identifiability, three validation tiers, the campaign it
  still needs, and the non-claims. It contains no results.
* The modelling target is **B**. A's parameters (LCD pitch, pupil mask, LCD
  mapping) must not be transferred to B, and B's must not be back-applied to A.
* The frozen 21-band `reconstruction` protocol currently consumes **A** kernels
  from 2026-10-19. B's 3-band and 31-band data have not entered that protocol.
  Replacing them with model kernels is a protocol change and needs its own
  admission; it must not be done as a side effect of the modelling work.
* B has one phone, one field point, one display state, and no absolute
  radiometry. Any per-band model output carries those limits.
