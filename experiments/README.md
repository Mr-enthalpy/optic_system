# Exploratory code — explicit opt-in

This tree is outside the normal capture and model workflow. `udc_hdr_psf/` retains historical B1/B2, recheck, alignment, ghost-series drivers and diagnostic probes. They are not recommended acquisition defaults or accepted physical PSF models. Some scripts operate hardware; moving them does not authorize execution.

The directory moved from `scripts/udc_hdr_psf/` on 2026-12-01 without algorithm changes. Historical reports intentionally retain paths valid at their acquisition commits. Use those commits for exact reproduction; use `experiments/udc_hdr_psf/` when deliberately inspecting the current source. Regression tests continue to cover the code, but passing them does not promote experimental results to acceptance.

Raw captures and ignored derived outputs remain at their original locations. They are evidence assets, not automatic inputs to the normal workflow. There is no automatic discovery, execution or promotion from this directory.
