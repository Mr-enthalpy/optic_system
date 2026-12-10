# 2026-11-30 PSF model contract for system B

## 2026-12-11 amendment — instrument precision and residual attribution

Infer the wavelength-dependent UDC observation operator at a declared reference incidence, field point and display state from repeated observations. Share the device geometry across repeats. Estimate acquisition-specific displacement, illumination and background only to the extent supported by independent records or repeated anchors. Changing incidence can change the optical response even after image registration. Preserve both the acquired coordinates and the registered comparison.

The apparatus supplies an ordering of error sources. The patterned display, pinhole and OAP have manufactured geometry; the holder sets the phone's pose, and the source and bench alignment set the illumination delivered to it. For a common displacement between same-wavelength anchors, investigate pose first. Manufacturing precision supplies a stability prior; achievable operator precision must be demonstrated on held-out conditions. Repetition can reduce random uncertainty while leaving a shared bias or a flux-scale ambiguity intact.

Apply the stopping rule to a named observable, domain and tolerance. If independent pose or source measurements predict its change on a held-out repeat within the predeclared repeatability band, assign that change to the measured intervention at that precision and stop adding device parameters for it. If the residual exceeds the band reproducibly, retain it for a discriminating control. If the control lacks resolution, record the unresolved contribution and its measurable bound where available. A pattern's asymmetry alone does not identify its origin.

For B01–B10 the common position step is resolved; the holder is the leading mechanical explanation. The roughly 4% flux change in the moving aperture remains a separate observable. The [holder time control](2026-12-11-anchor-motion-time-control.md) specifies the image, tilt and platform-marker evidence for a mechanical attribution. Coincident motion can establish that the fixture moved; assigning a numerical fraction of the flux change to tilt requires an independently tested response to incidence.

## 2026-12-01 amendments — read before the original proposal

The original contract below is preserved as a dated design proposal. The [current roadmap](../roadmap.md) specializes it into reduced-order lattice/structure-factor and coherent-propagation candidates, developed alongside metrology. The [handoff page](../psf-current-state.md) alone records implementation status. These amendments override conflicting statements below:

- System B illumination includes a powered OAP. The approximately 115+635 mm path is not a 750 mm free-space point-source conjugate; use the [apparatus register](2026-11-30-apparatus-register.md). No LCD ruler from system A is an available scale constraint for B; an additional measurement would require its own declared setup.
- Existing five bands, including 500/600 nm, have all been inspected. They cannot be called unseen validation bands. New predictive validation requires freezing the model and evaluation protocol before obtaining new conditions; old collapse checks need not be rerun as a mandatory first step.
- Residual singular-value count is not a count or general bound on physical mechanisms/parameters. Time drift, sampling, source and pipeline effects must remain in its interpretation.
- The old table's relative energy/halo measurability entries are conditional aspirations, not achieved identifiability. Coherent overlap may prevent unique positive component energies; do not infer a scattering fraction from residual subtraction. Report declared-domain observables separately from model-dependent coefficients and cross terms.
- Finite source angle, spectral averaging, pupil/propagation and native measurement response must have explicit assumptions. Intensity convolution/addition in the schematic below is conditional, not permission to discard coherent order cross terms. Avoid counting the same finite response twice.
- T1/T2/T3 remain separate and unaccepted; numerical thresholds below remain proposals until justified and frozen in a concrete protocol. Publication, implementation or a successful synthetic check is not scientific admission.

## 2026-12-11 amendment — what the P0b preflight does and does not hand the model

The system B preflight sessions P0 and P0b are now closed and QC'd. Their result changes the model's
**boundary conditions**, not its parameters, and it must be read before any fit is attempted. Evidence:
[the black-reference amendment](2026-12-11-qc-black-reference.md) and the
[P0b report](2026-12-11-oap-splitter-p0b-iso-and-frames.md) sections 7, 10, 11 and 12.

- **400 and 750 nm cannot supply annulus boundary conditions.** The residual that limits them is a
  per-Bayer-channel black offset common to a whole batch, not white noise: the dark-vs-dark null test
  puts it at 0.0066-0.0097 DN/px at 400 nm on the annulus, 7-12x the 59-frame patch-level SEM of
  0.0008-0.0010 DN/px. It is therefore not reducible by more frames in the same batch - a measured
  result, not an assumption. At 750 nm the null totals are only 1-2x their own sector SEM, so that
  residual is an upper limit rather than a detection.
- **The weak-band wing value is reference-limited, and demonstrably so.** Using only dark references the
  protocol already permits, the 750 nm mean absolute channel total moves from 32 DN to 235 DN - a factor
  of seven - and two channels change sign. No 400 or 750 nm outer-wing number may enter the model as
  data: those two bands contribute core and order-position evidence only. This is a statement about what
  the measurements can support, not a threshold to relax.
- **The one supported remedy is many short batches, not many frames.** Averaging over batches of a few
  frames each is the only mechanism the data point to; it is not authorised, not designed, and not
  tested. Until it is, the weak-band annulus remains unmeasured.
- **The spot coordinate is a per-session measurement.** P0b's five band centroids are a rigid
  (-4.6, +0.7) px translation of P0's, invariant to 0.06 px within a band across exposures, while the
  spectral peaks stay within 2 nm. Any ROI, annulus or model input must take its origin from the
  session that produced the frames. P0's seed (1613, 841) is a P0-session fact, not a shared frame, and
  pairing P0 with P0b pixels requires applying the offset explicitly.
- **No parameter, tier or admission changes.** This adds and removes no model parameter, leaves T1/T2/T3
  unaccepted, and does not touch the frozen 21-band `reconstruction` protocol. A model run that reports
  a 400 or 750 nm outer wing as validated against these sessions would be misusing the evidence.

## 2026-12-11 amendment 2 — what P0c settles about the weak-band annulus and about ISO

P0c tested the two remedies that the P0b amendment left open, in one capture that shared a single set of
darks: many short batches, and ISO 1550 as a way to lift the annulus signal off the black. Both were
pre-registered before the first frame. Evidence: [the P0c report](2026-12-11-oap-splitter-p0c.md)
sections 7-11.

- **Multi-batch averaging is real; it is not a detection.** At N = 7 valid cycles the per-channel
  dark-batch SEM is 19.0 / 11.9 / 12.2 / 14.9 DN, and the 400 nm annulus is
  +86.4 / +88.4 / +56.4 / +14.5 DN, i.e. 3.65 / 3.70 / 2.18 / 0.62 sigma (0.0108 / 0.0110 / 0.0070 /
  0.0018 DN/px). The same darks, split 4|3, reproduce the independent-batch prediction to within 1.5 %
  (sd 38.9 / 24.4 / 25.0 / 30.6 DN against 38.3 / 24.1 / 24.6 / 30.2 DN), so the offset does average down
  as independent batches and the reported annulus values replace the P0b single-dark numbers. What that
  does not do is test the band side: every null is dark versus dark, so a pedestal that illumination
  induces in the band block would never appear in it. **No 400 or 750 nm outer-wing number may enter the
  model** on the strength of these values; channel 3 is below 1 sigma and 750 nm remains unmeasured.
- **ISO is closed for the annulus, and not in the simple pre-gain/post-gain way.** Between ISO 100 and
  ISO 1550 at 400 ms the annulus black level moves by 120-300 DN, with blue and red moving together and
  the two green tiles together, and the light-history term (intra-cycle plus cycle-boundary readings,
  which cancels the ISO shift) is only -22 to +6 DN. A post-gain pedestal would not move; a pre-gain one
  would leave the signal ratio at 1.0. Neither holds, the mechanism is unexplained, and the dense scan
  keeps **ISO 100**. The ISO 1550 annulus signal is 12-26 sigma and 3.2-9.7x its own null, and referred
  to the ISO 100 gain its uncertainty is 2.5-5.7 DN against 11.9-25.9 DN - a real lead, but not
  admitted: a gain-dependent black structure would look the same, and channel 3's annulus-to-core
  fraction changes by 2.6x between the two ISOs. Using ISO 1550 for weak bands needs its own
  pre-registration, not this amendment.
- **The batch-common offset is spatially structured, not a pedestal.** The whole-frame batch mean moves
  by 0.148 DN across the 16 dark blocks while one channel's annulus level moves by ~150 DN, and
  8041 px x 150 DN contributes 0.151 DN to the mean of 7.99 M pixels - quantitatively consistent. This
  is why corner-patch referencing and any whole-frame black model cannot remove it, and why the remedy
  is many batches with a null test rather than a better global black estimate.
- **Each session's centre is its own.** P0c's session centre is (1607.73, 841.06), a further
  (-0.68, -1.01) px from P0b's, with a 0.65 / 1.54 px spread. The 4.1 and 4.2 verdicts are unchanged
  under the P0b centre and under per-cycle centres, but pixels from different sessions must be paired
  with an explicit offset.
- **No parameter, tier or admission changes.** This adds and removes no model parameter, leaves
  T1/T2/T3 unaccepted, and does not touch the frozen 21-band `reconstruction` protocol.



Status: **design contract only. No model was implemented, no parameter was
fitted, no result exists.** This document exists so the next session starts from
an agreed physical form and a frozen set of acceptance criteria instead of
re-deriving them. Any number marked *proposed* is not accepted until it is
written into R0c and committed before the fit runs.

Applies to **system B only** (Axon 20 front camera through the phone's own
display, 50 um pinhole at 750 mm, f = 3.56 mm, f/2). System A's LCD pitch, pupil
mask and display mapping are not inputs here; see the apparatus register.

## Original proposal (read with amendments above)

## 1. What replaces "calibrate and use a measured PSF"

The measured PSF is no longer the object to be estimated. It becomes the
**validation set** for a model whose parameters each have a physical meaning.
The model must be able to produce `H(r; lambda)` for a band that was never
measured, and to fail visibly when the physical account is wrong.

Structure at one band, complex amplitude, cross terms kept:

```
H_lambda(r) = | FT{ W(r) [ t_p(r; lambda) + dt(r; lambda) ] }(r / (lambda f)) |^2
              * S(r)                                        (system response)
```

with `t_p` the equivalent periodic transmission of the display stack, `dt` the
non-periodic remainder (window, non-uniformity, scattering), `W` the illuminated
region, `S` the lens/sensor/bandwidth response. Intensity addition of orders is
**not** assumed; it is derived only where orders do not overlap or where the
average over the band makes the cross terms drop.

Reduced form, usable only under that condition:

```
H_lambda = T(lambda) [ sum_mn eta_mn(lambda) B_lambda(r - lambda D n) + rho(lambda) R_lambda(r) ]
           sum eta_mn + rho = 1
```

## 2. Three layers and what each pins

| Layer | Physical content | Pins | Does not pin |
| --- | --- | --- | --- |
| Geometry | period vector `D`, lattice orientation, order indices `n` | order **positions** vs lambda | absolute period without a scale breaker |
| Energy | equivalent cell transmittance: area fractions `A_j`, subpixel phase `phi_j` | order **energies** `eta_mn` and their lambda dependence | the real OLED layout, material identity |
| System | aperture, defocus, aberration, band width, scattering | peak **shape**, halo `R_lambda`, `rho(lambda)` | which mechanism makes the halo |

## 3. Parameter table and identifiability

Identifiability is a property of the data, not of the model. Current status:

| Parameter | Meaning | Status | How it is pinned |
| --- | --- | --- | --- |
| `D` (period vector) | lattice spacing and orientation | **ratio-level only** | joint fit across bands: `min sum w ||r_kj - r_0k - lambda_k D n_j||^2`, shared integer `n_j`; 2D autocorrelation only as initialiser |
| absolute `D` | period in metres | **not identifiable** | needs one scale breaker: in-frame LCD ruler, incidence-angle calibration, or a micrograph |
| orientation | lattice roll relative to the sensor | identifiable | order geometry; already independently bounded by the B2 azimuthal null |
| `A_j`, `phi_j` | cell content | **partially** | only through the equivalent structure factor `c_mn(lambda) = sum_j A_j F_j(m,n) exp(-i G_mn . r_j)`; single-band intensity cannot give absolute `phi_j` |
| `eta_mn(lambda)` | order energies | measurable, relative | direct from measured peak integrals after the declared background model |
| `T(lambda)` | total spectral throughput | **relative only** | no independent flux reference exists; normalising the PSF away would destroy it, so it is kept as an explicit output |
| `rho(lambda)`, `R_lambda` | halo fraction and shape | measurable, relative | residual after orders are removed, over a declared domain |
| aberration / defocus | peak shape | **degenerate** | with source angular size and with the display's own defocus; needs the pinhole scan to separate |

## 4. Three validation tiers, registered separately

No tier may be inferred from another. A model that gets peak positions right and
energies wrong is reported as exactly that.

| Tier | Quantity | Compared against | Failure means |
| --- | --- | --- | --- |
| T1 positions | predicted vs measured order centroids, per band, in px | measured peaks, per band | geometry layer wrong: period, orientation or order indexing |
| T2 energies | relative `eta_mn` per band | measured peak integrals | energy layer wrong: cell content or band weighting |
| T3 full PSF | normalised profile residual over a declared radial domain | measured profile | system layer or an omitted component |

Proposed acceptance values, **to be frozen before the fit**: T1 residual <= 0.3
px with no monotonic trend against lambda; T2 within the measured integration
uncertainty per order; T3 a stated fraction of the measured variance explained
over a pre-declared domain, plus no isolated residual above a stated multiple of
the local scatter. Justify or replace each number in R0c.

## 5. The one test to run first

Before any parameter fit, the normalised-coordinate collapse:

```
H~_lambda(u) = s_lambda^2 H_lambda(s_lambda u),   s_lambda = lambda / lambda_0
```

If the measured profiles collapse onto one curve under this scaling, the model
needs no per-band component beyond `lambda` itself. If they do not, the
residual field, not the raw PSF, is what the model must explain, and its
singular-value count bounds how many extra degrees of freedom are justified.
Every radial window is `u = r / lambda`; the fixed `r = 16-60 px` window is
superseded.

## 6. Data the model will consume

| Source | Status | Role |
| --- | --- | --- |
| B1 five bands, 450-650 nm | measured 2026-11-27 | first fit and T1/T2 check |
| B2 + re-shoot two angles | measured 2026-11-27 | orientation and azimuthal constraint only |
| 21-band zig-zag campaign, core ladder 50/100/200/500 us | **not run** | T3, hold-out bands 500 and 600 nm |
| pinhole 50/100/200 um at 550 nm | **not run, needs hardware change** | separates source size from halo mechanism |

Campaign rules if it is run: bands in zig-zag order (450, 650, 460, 640, ...)
with a 550 nm anchor every ~5 bands, so drift cannot masquerade as a lambda
trend; TLS FWHM logged per band; analysis in the Bayer domain, never demosaiced
RGB.

## 7. Where the code lives

* The model, its fitting and its validation belong to `optic_system`: it is a
  physical characterisation of one apparatus, and it must be testable against
  raw measurements without importing `reconstruction`.
* `reconstruction` receives exported kernels only through an explicit admission
  step that records the model version, the parameter set and the validation tier
  results. It must not be wired in as a side effect of the modelling work.
* The frozen 21-band protocol still consumes system A kernels. Replacing them is
  a protocol change with its own commit and its own record.

## 8. Non-claims this work will not make

* It will not recover the Axon 20's OLED layout, material area fractions, true
  scattering rate, or absolute pitch, unless a scale breaker is actually
  executed.
* It will not claim all phase is unidentifiable. The correct statement is that
  absolute subpixel phase is not identifiable from single-band intensity in this
  geometry, while relative phase can be weakly identified with multi-band data
  and a structure prior — and must then be reported as an interval.
* A halo whose width scales with lambda is not evidence of scattering, because
  every length in the system scales with lambda. Only the pinhole scan is
  single-variable.
* No low-cost hyperspectral camera, no universal spectral super-resolution, no
  claim that system A's results transfer to B or the reverse.
