# Exploration isolation, 2026-12-01

User instruction: most work before today's work is exploratory; its assets, documentation and code must be outside the happy path.

Twenty tracked scripts moved unchanged from `scripts/udc_hdr_psf/` to `experiments/udc_hdr_psf/`. These include historical acquisition orchestration as well as diagnostic probes. Current Camera2 capture infrastructure and its explicit-plan entry remain in place; no automatic wrapper at the old path silently invokes experiments. Eight test modules now reference the new location. Historical report paths retain their original commit-specific meaning.

The current README and roadmap now expose only current constraints, authorized acquisition and the unresolved physical-model work. The previous README is retained in this archive with adjusted relative links. Earlier dated reports carry historical/evidence notices and are reached through the evidence library. Apparatus/model constraints and narrowly admitted frozen system-A evidence are preserved. Today's exploratory results are also not accepted merely because they are recent.

Raw data, ignored output figures, script snapshots, hashes, private configurations and environments remain in their original locations. They are outside automatic/default inputs; no acquired data were moved or deleted. Reconstruction's admitted frozen protocol is unaffected, and no member pin is advanced by this source reorganization.

Full member-local no-hardware regression: **533 passed, 3 skipped in 23.54 seconds**. An initial invocation from the Meta root failed to import member `tasks`; rerunning from the documented member working directory passed. No hardware run, optical acceptance or deployment follows from this source-only change.
