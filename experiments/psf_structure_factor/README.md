# Explicit offline structure-factor experiments

These are research candidates, not accepted PSF kernels or capture tools. No hardware is imported or operated. Read the [I1 protocol](../../docs/reports/2026-12-01-i1-minimal-protocol.md) and [I2 protocol](../../docs/reports/2026-12-01-i2-protocol.md) before interpreting outputs.

From the member root, use the repository environment:

```powershell
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests/test_i1_structure_factor.py tests/test_i2_coherent.py
.\.venv\Scripts\python.exe experiments/psf_structure_factor/coherent_check.py --input <private-analysis-bundle> --output <new-output-directory>
```

The private bundle must contain the existing native crops, matching darks, validated I1 `i1_two_motif_02` coordinates/results and original analysis helpers. The output directory must not exist. Inputs remain read-only; paths are explicit, not embedded machine locations. Results retain the prior geometry/envelope selection dependence and cannot be treated as unseen-band validation.

`model.py` defines complex two-motif coefficients. `coherent.py` defines a finite rectangular pupil amplitude response and integrates intensity over each native pixel. `coherent_check.py` compares independent orders, within-class coherence, and complete coherence. The effective phase and pupil scales are conditional coordinates, not measured physical distances or aperture diameters. Spectral averaging examples are not a monochromator calibration.

The subsequent [robustness protocol](../../docs/reports/2026-12-01-i2-robustness-protocol.md) adds a circular pupil, incoherent translated source modes, a ring-offset-free angular metric, and short-exposure transfer without refitting. Run `robustness_check.py` with the same explicit `--input` and a new `--output` directory. Its main fit uses only 102.4 ms; the 25.6 ms comparison is a conditional exposure-transfer check. Source shifts are acquired pixels, not independently calibrated angles. Additional tests are in `tests/test_i2_robustness.py`.

The [fixed-assumption protocol](../../docs/reports/2026-12-01-i2-nuisance-protocol.md) uses `nuisance_check.py --input <private-analysis-bundle> --output <new-output-directory>` after the robustness outputs exist. It tests predefined common shifts, motif envelopes and nested source cutoffs using only the prior D/C configuration union. See the [result and near-cancellation limits](../../docs/reports/2026-12-01-i2-nuisance-result.md); optimizer success does not establish identifiability. Additional no-hardware coverage is in `tests/test_i2_nuisance.py`.

The [coverage/stability protocol](../../docs/reports/2026-12-02-i2-coverage-stability-protocol.md) has two explicit offline entry points, `coverage_check.py` and `stability_check.py`, with the same `--input` and new `--output` convention. The former audits native crops, not full frames. The latter changes numerical evaluation/optimizer coordinates while keeping the same physical model and bounds. See the [results and access limitation](../../docs/reports/2026-12-02-i2-coverage-stability-result.md); direct-field and near-cancellation checks are in `tests/test_i2_stability.py`.
