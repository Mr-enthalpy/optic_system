# optic_system

Acquisition integrity and physically constrained PSF research for system B (Axon 20 through its own display). System A's LCD prototype is a separate historical apparatus; its parameters and kernels must not be transferred to B.

## Current workflow

1. Start with the [current stage and session handoff](docs/psf-current-state.md), then the [research roadmap](docs/roadmap.md). Read the [apparatus constraints](docs/reports/2026-11-30-apparatus-register.md) and [physical model contract with amendments](docs/reports/2026-11-30-psf-model-contract.md) before modelling or acquisition.
2. For authorized acquisition, use the [Camera2 task pipeline](docs/task_pipeline.md) and `scripts/capture_udc.py` with an explicit plan and current physical-condition confirmation. Validate a plan without hardware first.
3. Preserve native frames, metadata, exposure, coordinates, matched darks and failure records. Work on analysis copies.
4. Follow the [expanded-experiment stage decision](docs/reports/2026-12-02-expanded-experiment-decision.md) and [layered E1/E2 design](docs/reports/2026-12-02-e1-e2-expanded-design.md): expand full-frame spectral observations and controlled interventions, using physical candidates to guide experiments. Existing I1/I2 interpretations remain exploratory; repeated near-cancellation optimization and new empirical components are deferred. Complete component separation is not a prerequisite for identification experiments. Current step status lives only in the handoff page. There is no accepted physical-model CLI or system-B reconstruction kernel yet. T1/T2/T3 require separate admission.

Source, calibration/processing, acquisition drift and imaging response all contribute to the uncertainty budget. Software tests and a clean main branch are not scientific acceptance.

## Development

Maintained branch: `udc-main`. Use the repository-local environment and `requirements-udc.txt` for phone-only work; `requirements.txt` covers the broader laboratory stack. Run `.venv/Scripts/python.exe -m pytest -q` for no-hardware regression. Hardware tests remain opt-in. Read [local rules](AGENTS.md) before implementation.

## Explicit research and historical references

- [Evidence library](docs/reports/README.md): dated observations and exploratory analyses, including today's results; not the default operating path.
- [Exploratory code](experiments/README.md): historical B1/B2, recheck, alignment, ghost-series drivers and probes, explicitly outside supported defaults.
- [Previous repository entry](docs/archive/2026-12-01-previous-entry.md): legacy LCD setup and workflows, retained for historical reproduction.

Raw measurements, private settings, environments and generated analysis assets remain outside Git and in their existing locations. No automatic promotion of historical scripts, figures or reports into the current model is permitted. The Meta Repository separately owns admitted gitlinks; publishing this branch does not advance them or deploy hardware.
