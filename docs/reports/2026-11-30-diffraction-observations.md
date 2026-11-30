> Historical evidence / exploration, outside the current default workflow. Preserve dated observations and negative results; this is not a current operating recipe or blanket scientific acceptance. See [report navigation](README.md).

# System B diffraction geometry and ghost observation

Historical exploratory note from 2026-11-30, retained on 2026-12-01. The fixed 64 DN subtraction and selected peak examples below are early morphology diagnostics, not the later matched-dark quantitative protocol. Subsequent evidence and current limits are indexed in [the 2026-12-01 research summary](2026-12-01-psf-research-summary.md). No new analysis or retrospective validation is claimed by publishing this note.

The existing two-angle recheck figure psf_two_angles.png shows compact satellite maxima in both 450 and 550 nm rows. The zero-order white row shows extended radial streaks, including vertical, horizontal and oblique directions. The first two columns show black-subtracted, 2×2 CFA-summed images with an asinh display stretch shared within each row. Row exposures differ (128 ms, 50.176 ms and 0.896 ms). Use these displays for morphology only.

In an exploratory B1 check, use the accepted 400 ms batch at each setting. Average each aligned 2×2 native block, subtract 64 DN, require a strict 8-neighbor maximum at the same block in all three individual frames. Use the acquired peak as origin and retain 0.02 ≤ r/λ < 0.10 px/nm. Reject a candidate if any native pixel in the surrounding 5×5 blocks reaches 1022 DN in any repeat. Require the repeat-mean block to exceed the median on the perimeter of those 5×5 blocks by at least 6 DN. This is a morphology diagnostic with a contrast cutoff selected for exploration. Candidate counts depend on brightness, noise and saturation.

| Setting (nm) | Repeatable candidate maxima |
|---:|---:|
| 450 | 33 |
| 500 | 36 |
| 550 | 50 |
| 600 | 66 |
| 650 | 68 |

Among high-contrast candidates, a peak in the upper-left quadrant lies at acquired-pixel offsets (−25.5, −34.5), (−27.5, −38.5), and (−32.5, −40.5) at 500, 550 and 600 nm, respectively. These divide by wavelength to approximately (−0.051, −0.069), (−0.050, −0.070) and (−0.054, −0.068) px/nm. This is a post-selection example of a candidate diffraction trajectory. No unique order indices or T1 pass are established.

Construct the shared diffraction geometry from per-plane local centroids, allowing distinct order strengths, missing orders and unassigned peaks. A continuous range of wavelengths traces a radial streak for each fixed nonzero order. White-light streak directions provide a separate directional comparison; unknown spectral weights preclude predicting their brightness from five unweighted images. The earlier centered SVD subtracts the across-band mean and does not describe the common diffraction pattern.

Operator observation on 2026-11-30: multiple reflections between the source and phone display produce a ghost whose separation from the primary PSF increases with the angle between the screen normal and incident light. Earlier calibration did not track this separation. Record existence and motion as operator evidence. Neither an angle-to-displacement curve nor a per-capture ghost location is available here. Mount roll is a distinct coordinate. A near-coincident ghost can bias order centroids and energy. Keep ambiguous peaks unassigned and report sensitivity to excluding them. A signed offset or copied lattice in a single frame alone cannot identify the reflection path. No new hardware experiment was performed.
