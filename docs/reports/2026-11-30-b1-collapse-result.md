> Historical evidence / exploration, outside the current default workflow. Preserve dated observations and negative results; this is not a current operating recipe or blanket scientific acceptance. See [report navigation](README.md).

# B1 five-setting halo collapse

The wavelength-only shape collapse fails on the jointly observable halo in all four CFA planes. The largest within-plane count is two detectable residual directions. Neither the masks nor the spectra establish the number of physical mechanisms.

Protocol commit 971600d. Input session udc_hdr_psf_20261127, accepted_bands of progress.json. Native per-frame android.sensor.exposureTime matched exactly at 400 ms only. Each band contributed three light frames there, with three opening and three closing dark frames. Dark readbacks were 1.171, 18.736 and 400 ms. No exposure interpolation was used. The shortest accepted B1 tiers have zero reported core-clipped fraction in all five settings. Saturation limits from the rotation recheck belong to that session.

The common grid has pitch 2/450 px/nm and 1,404 candidate cells in the registered annulus. Full footprint validity includes the possible center shifts from resampling the first shortest-tier batch used for the acquisition peak. The dark bootstrap stratifies by opening and closing batch and uses the same draws across settings. This estimates within-session repeat noise conditional on the sampled dark blocks, optical state and center estimator. Three light repeats limit the representation of noise tails. The bootstrap threshold does not account for unmeasured changes in optical state between wavelength settings.

| Plane | Valid cells by setting (450/500/550/600/650 nm) | Common | Singular values | Null threshold | Count |
|---|---|---:|---|---:|---:|
| B | 1296/991/978/722/197 | 28 | 21.168, 14.847, 7.137, 6.302 | 12.832 | 2 |
| Gr | 985/1045/1070/1204/460 | 171 | 8.652, 5.119, 3.677, 2.956 | 4.935 | 2 |
| Gb | 969/1033/1068/1208/446 | 157 | 8.853, 5.091, 4.214, 2.727 | 4.774 | 2 |
| R | 732/931/952/1195/1365 | 455 | 5.639, 3.030, 2.453, 1.564 | 3.352 | 1 |

Both split spectra keep the same ordering relative to the pooled thresholds. Each half uses only one or two lights per setting. In Gr and Gb the second singular value lies close to threshold. B covers only 2.0% of the annulus. Generalization to the unobserved halo, core or full PSF requires additional evidence. The next fit target is the residual on each plane's actual mask. No fit or T1/T2/T3 test ran.

Detected flux relative to 550 nm, on each plane's common mask in setting order:

| B | Gr | Gb | R |
|---|---|---|---|
| 3.428, 3.825, 1, 0.439, 0.237 | 0.034, 0.951, 1, 0.341, 0.048 | 0.031, 0.924, 1, 0.333, 0.048 | 0.322, 0.787, 1, 7.881, 2.851 |

These signals include the illuminator and sensor spectral response. Each plane has different coverage.

Run scripts/udc_hdr_psf/b1_collapse.py with the session directory and a new output directory. The derived directory is named derived_b1_collapse_971600d_01 on the acquisition host. In residual.npz, assign each row of PLANE_residual to PLANE_mask in row-major order to reconstruct the 2D residual for that wavelength. Outside-mask values are missing. The density unit is (px/nm)⁻². The file includes grid, cell area, wavelength order and bootstrap RMS noise. result.json contains throughput, split spectra and thresholds. Reopening confirmed all values finite on support, mean across bands below 6e-13 in magnitude and signed integrals below 2e-16 in magnitude.

SHA-256: residual.npz `13a47c2621acea4f367649ad6f926566775909ab15cdec9efced47396fa3f335`; result.json `cae60a81550cb7697d8608ce16911beadc6e76e5f01ca22eed6e89257d034e34`.
