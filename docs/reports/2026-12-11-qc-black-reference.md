# Black reference: granularity, null test, and what the weak bands can actually support

Date: 2026-12-11. Apparatus: system B. Data: **existing archives only** (`P0_OAP_SPLIT_20261210_01`
and the already-captured P0b dark blocks `P0_OAP_SPLIT_20261211_01`). No new light frames.
This note corrects two published P0 statements and records the sensitivity floor of the method.

[The P0 execution report](2026-12-10-p0-oap-execution.md) stays as dated evidence. This note is the
amendment, and it supersedes the weak-band numbers in section 4 of
[the P0b ISO/frames note](2026-12-11-oap-splitter-p0b-iso-and-frames.md) that were quoted from P0.

## 1. Defect one: the black reference was too coarse

P0's QC subtracted a single whole-frame black level from every pixel. That is valid only if all four
Bayer channels share one offset. They do not. Two dark batches at the same exposure (P0b plans 0000
and 0001, 400 ms, about one minute apart) differ by:

| quantity | value |
|---|---|
| whole-frame mean | −0.021 DN/px |
| even rows | −0.070 DN/px |
| odd rows | +0.029 DN/px |
| even−odd difference | **0.099 DN** |
| column parity | −0.006 DN |
| tile-mean white noise | 0.004 DN |

A 0.099 DN row-parity difference at 25σ is not noise. The two row banks are read as separate
populations and their offsets differ. A single whole-frame reference therefore leaves roughly
±0.05 DN/px in the two even-row channels and ∓0.05 in the two odd-row channels.

## 2. The per-channel fix, and what it does not do

`chref.py` measures the black level on signal-free patches **separately per Bayer channel**. Six
200×200 patches (four corners, two mid-edges) give 10000 pixels per channel, all more than 500 px
from the P0 centroid and more than 400 px from the recorded ghost. Raw frames are never rewritten.

| check (400 ms unless stated) | whole-frame ref | per-channel ref |
|---|---|---|
| dark/dark row parity, 102.4 ms | +0.0702 DN | **−0.0017 DN** |
| dark/dark tile spread, 102.4 ms | 0.0351 DN | **0.0022 DN** |
| dark/dark row parity, 400 ms | −0.0195 DN | **−0.0076 DN** |
| dark/dark tile spread, 400 ms | 0.0112 DN | **0.0038 DN** |

The strong bands must not move, and they do not (outer annulus totals, P0, 400 ms):

| band | whole-frame | per-channel | change |
|---|---|---|---|
| 650 nm | 5990 / 12057 / 12312 / 87418 DN | 6473 / 12670 / 11737 / 86894 | ≤2.3 % |
| 550 nm | 28359 / 244266 / 243902 / 22435 | 28374 / 244281 / 243693 / 22587 | ≤0.7 % |
| 450 nm | 84749 / 6977 / 6705 / 5915 | 84371 / 6847 / 6936 / 6180 | ≤4.5 % |

## 3. Defect two: no estimator exists for the black level *at* the annulus

The patches sit in the far field. The weak-band wing lives in an annulus 48–112 px (400 nm) or
90–210 px (750 nm) from the centroid. The correction therefore removes the level *at the patches*,
not the level *at the annulus*.

The size of that difference is measured by running the identical estimator on a pair of dark frames,
where the true answer is zero.

| null test (truth = 0), 400 ms | annulus | all channels | row parity (odd−even) |
|---|---|---|---|
| P0 darks, 52 min apart | 48–112 px | −38 ± 50 DN | −8 DN |
| P0b darks, ~1 min apart | 48–112 px | +4 ± 72 DN | **+132 ± 25 DN** |
| P0b darks, ~1 min apart | 90–210 px | −29 ± 161 DN | **+161 ± 57 DN** |

Errors are the standard error of the mean over eight azimuthal sectors, which is the right error for
an on-axis PSF because a real wing must be azimuthally symmetric while a black-level structure need
not be.

Three consequences, none of which can be argued away:

1. **The bracket does not work, and it is not a matter of degree.** Two darks one minute apart differ
   by more than two darks 52 minutes apart. The offset is a per-batch state, not a slow drift, so
   pre-registered criterion 6.3 fails for a reason that more careful bracketing cannot repair.
2. **The all-channel total cancels while the channels do not.** That is why a scalar reference looked
   acceptable on P0's total-flux checks and why this was not caught earlier.
3. **Sector averaging cannot see it.** A common offset over the whole annulus is invisible to the
   azimuthal sector scatter, which is why the null test, not the per-band sector error, has to set
   the error bar. The two row banks sit 132 DN apart on an 8044-pixel tile, i.e. ±66 DN per channel,
   which is comparable to the largest per-channel signal (+88 DN) and 1.5–3× the other three. A
   single null realisation is itself an underestimate of the scale, not an overestimate.

Within one ladder the same quantity scatters over a similar range: plan 0000's eight exposure rungs
give annulus row parity −2, −5, −62, +12, +62, +51, +7, +71 DN. It is not monotone in signal or in
time, so it is neither a gain error nor a drift.

## 4. What the weak bands can and cannot support

Per-channel annulus totals, P0, 400 ms, five usable frames (frame 1 dropped). Errors are the null-test
scale from section 3, matched per channel, which is the only estimator that sees a common annulus
offset:

| band | ch0 | ch1 | ch2 | ch3 | all | row parity |
|---|---|---|---|---|---|---|
| 400 nm (48–112 px) | +45±41 | +88±28 | +42±24 | −4±47 | **+170±72** | −48±36 |
| 750 nm (90–210 px) | +73±89 | +124±107 | −255±62 | −316±52 | **−373±161** | **−384±80** |

- **400 nm outer wing: not detected, but the sign is coherent.** The annulus holds +170 ± 72 DN
  (2.4σ) and three of four channels are positive. There is no row-parity offset (−48 ± 36 DN), so this
  is not the row-bank artefact that dominates 750 nm. It is the best candidate for a weak wing in the
  archive, and at 2.4σ with a single null realisation it is still not a detection, and the channel
  ordering does not have to be trusted at these error bars.
- **750 nm outer wing: not measurable, and the numbers are unphysical.** The all-channel total is
  −373 ± 161 DN, but the informative statistic is the row parity: −384 ± 80 DN, i.e. 4.8σ. The dark
  pair's own row parity at the same radius is +161 ± 57 DN, so the light frame carries a row-bank
  offset that dark-frame statistics do not explain. A negative wing does not exist, so this is an
  instrument or processing residual at about 0.014 DN/px, five times the level that would be needed
  to see the 750 nm wing at all.
- **Retraction, once more.** A draft earlier today quoted 400 nm at 3.7σ and 750 nm at −5.0σ/−6.1σ on
  the basis of the far-field control-box spread, then a second draft cut both to about 2σ on the basis
  of the band frame's own azimuthal scatter. Both error models were wrong for this purpose: the first
  samples only the far field, the second cannot see a common offset. Section 3's null test fixes the
  error source. Neither weak-band wing is a measurement, and the 400 nm excess is the only one that is
  positive, coherent in sign and free of a row-bank anomaly.

The accurate summary is the one P0 already recorded, now with a reason: at 400 ms neither weak-band
outer wing is measured. The limit is not photons and not reference granularity, but the absence of a
black-level estimator local to the annulus, and at 750 nm an additional unexplained row-bank term.

## 5. Why more frames do not help, and what might

The offset is constant within a batch. Sixty frames in one batch therefore average the white term
down (36 DN → 10.6 DN on the 750 annulus) and leave the ±130–160 DN term untouched. The pre-registered
6.3 failure and this null test agree, and they predict that the 60-frame weak-band stacks will show
the same annulus values with smaller white error bars and the same residual offset.

The one mechanism the data do support is **averaging over batches, not over frames**: the eight
exposure rungs of plan 0000 give a mean row parity of +17 DN with a scatter of 45 DN, i.e. ±16 DN on
the mean of eight. If the per-batch offset is independent between batches, ten 6-frame band batches
would put the annulus error near ±20 DN, which is below the +88 DN signal. That is a hypothesis from
eight correlated samples of one ladder, not an established result, and it is **not** what P0b tests.

A capture that could settle it would be repeated short band batches interleaved with short darks,
rather than one long stack. That is a new design and needs its own authorisation; it is not a
modification to be slipped into the running P0b session.

**Addendum, written after P0b closed.** Two additions sharpen this section without changing it.

1. *The invariance assumption was measured, not assumed.* `within_batch.py` on the two 60-frame
   weak-band batches gives a per-channel patch reference with a frame-to-frame std of 0.0064-0.0079
   DN/px, which detrending barely lowers (0.0059-0.0077) and a linear trend explains only up to R2
   0.34: the motion is mostly random, and the 59-frame mean has a patch-level SEM of 0.0008-0.0010
   DN/px. The patch reference is therefore genuinely constant inside a batch. The annulus is not: the
   dark-vs-dark residual here (0.0066-0.0097 DN/px at 400 nm) is 7-12x that SEM and is a batch-common
   structure, which is why the prediction above holds - adding frames improves the patch term and
   leaves the batch offset.
2. *The offset is a step, not a drift.* The P0b closing dark (0009, about 57 min after the opening)
   agrees with the tight bracket (0001) to 0.0006 DN in whole-frame level and sits 0.0231 DN above the
   opening dark (0000). So the 0000-vs-0001 disagreement that failed 6.3 is a single step between the
   two opening darks that then persists, not a monotonic drift. The practical consequence is that a
   band must be referenced to darks from its own post-step regime: a dark taken *before* the step
   cannot be assumed to represent a band measured after it, however close in time the two are.

## 6. Consequence for the frozen protocol and the model

- The P0 **QC numbers are not reopened**: QC sums per Bayer tile already, so its rates and SNRs are
  per-channel quantities. What changes is the dark reference used when aggregating large areas, and
  that is an analysis operation on copies.
- The frozen 21-band `reconstruction` protocol consumes system A kernels and is untouched.
- This is a processing and sensitivity result on existing data. It creates no measured PSF, adds no
  model parameter, and does not advance the PSF model contract or the Meta pin.
- The correction is not a licence to lower thresholds. It *raises* the reported uncertainty of both
  weak-band outer wings from "white noise only" to "white noise plus a measured per-batch black
  offset of 0.01–0.016 DN/px", and it withdraws two significance claims made earlier today.

## 7. Artefacts

- `outputs/p0_oap_split_20261210_ops/chref.py` — per-channel reference, strided views, no full-frame masks.
- `outputs/p0_oap_split_20261210_ops/validate_chref.py` → `chref-validation.json` — dark/dark and per-band tables.
- `outputs/p0_oap_split_20261210_ops/within_batch.py` → `within-batch-black.json` — within-batch patch stability on the 60-frame batches.
- `outputs/p0_oap_split_20261210_ops/p0b_check.py` → `p0b-check.json` / `p0b-check-p0center.json` — the 6.x checks and the null test, at the measured and P0 centres.
- `outputs/p0_oap_split_20261210_ops/center_check_p0b.py` → `center-check-p0b.json` — per-band centroid at every exposure.
- Dark pairs used: P0 plans 0/6 (`P0_OAP_SPLIT_20261210_01`), P0b plans 0000/0001 and 0000/0009
  (`P0_OAP_SPLIT_20261211_01`).
