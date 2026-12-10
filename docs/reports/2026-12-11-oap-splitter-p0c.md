# P0c: one dark set, two questions, immediately before the dense scan

Date: 2026-12-11. Apparatus: system B (`G0_OAP_SPLIT_20261211_P0C`). Status: **pre-registered; capture
not yet executed.** Nothing in sections 2-6 may be changed once the first frame exists.

Configuration: [`2026-12-11-oap-splitter-p0c.json`](2026-12-11-oap-splitter-p0c.json).
Predecessors: [P0b](2026-12-11-oap-splitter-p0b-iso-and-frames.md),
[black-reference amendment](2026-12-11-qc-black-reference.md).

## 1. Why this is the last preflight

P0b closed with the 400 and 750 nm annulus described as **reference-limited rather than signal-limited**:
the limiting term is a per-Bayer-channel black offset common to a whole batch, and the measured wing
energy changes by a factor of seven when one legal dark is swapped for another. Two questions follow, and
each of them can change the exposure/ISO settings that the dense scan will use for the weak bands:

1. **Does the batch-common offset average down when it is averaged over batches?** P0's eight-rung ladder
   gives a scatter of 45 DN and therefore ±16 DN on the mean of eight, which is the only evidence that
   the offset is independent between batches. That is a hypothesis from eight correlated rungs of one
   ladder, not a measurement of the mechanism.
2. **Is the offset added after the gain?** The far-field black level barely moves between ISO 100 and
   ISO 1550 (63.97 versus 64.02 DN) while 98 % of corner pixels move frame to frame at 1550 and only 59 %
   at 100. If the pedestal is post-gain, ISO 1550 multiplies the annulus signal by 15.5 while leaving the
   offset in DN unchanged, and ISO alone would rescue the weak bands. If it is pre-gain, ISO does nothing
   for the annulus and is closed.

The user has authorised both questions to be answered in **one** capture that shares a single set of
darks, and has declared that no further preflight will follow: the next campaign is the dense scan. This
note therefore has to be complete enough to be the last one. Neither answer is a PSF claim and neither
adds a model parameter.

## 2. Design

Eight identical cycles. Each cycle is four consecutive plans, six frames each. The table shows cycle 1;
later cycles shift every plan index by four (cycle 2 is `0004`-`0007`, etc.).

| order | plan | role | wavelength | exposure | ISO | stop |
|---|---|---|---|---|---|---|
| 1 | `..._0000_dark` | dark | - | 400 ms | 100 | **in** |
| 2 | `..._0001_preflight` | band | 400 nm | 400 ms | 100 | out |
| 3 | `..._0002_preflight` | band | 400 nm | 400 ms | 1550 | out |
| 4 | `..._0003_dark` | dark | - | 400 ms | 1550 | **in** |

then the next cycle repeats with the stop still in. 32 plans, 192 frames, eight dark levels at each ISO.

Why this shape:

- **The unit is the batch, not the frame.** The limiting offset is constant inside a batch (measured:
  patch-level SEM 0.0008-0.0010 DN/px over 59 frames), so replicating frames inside one batch cannot
  test it. Eight separate batches can.
- **The ISO 1550 band block has its own adjacent ISO 1550 dark block.** The question "does ISO move the
  black" must not be answered by assuming its own answer. The cycle boundary places an ISO 1550 dark and
  the next cycle's ISO 100 dark back to back with the stop still in, so that pair also gives a clean
  same-stop-state ISO comparison.
- **The stop state is shared inside each pair.** The two dark blocks and the two band blocks are
  contiguous, so within a pair only time and ISO differ.
- **400 ms.** That is where the 400 nm annulus signal and the null residual were actually measured; it is
  also inside the 426.5 ms cap. No other exposure is used, because a second exposure would be a second
  experiment.
- **Six frames.** Frame 1 of every batch is discarded (reproduced offset up to +0.12 DN), leaving five.
  This matches the estimator used to measure the offset, so the new numbers are directly comparable.
- **Eight cycles.** Using the measured single-batch scatter of 40-60 DN per channel, eight batches put the
  per-channel annulus SEM at about 25 DN, i.e. 0.0031 DN/px on the 8044-pixel tile. That is the
  pre-registered precision target. More cycles buy little and cost operator actions; fewer cannot reach
  it.
- **400 nm only.** The 750 nm null totals are only 1-2x their own sector SEM, so 750 nm cannot
  discriminate the mechanism, and it is the larger tile. 750 nm therefore stays unmeasured, as recorded
  in the model contract.

## 3. Stop choreography

Sixteen in-session operations, two per cycle, by the operator at the bench:

| step | action | plans covered |
|---|---|---|
| 0 | stop already **in** before the first plan | - |
| 1 | **remove** | cycle *k*: the two ISO 100 / ISO 1550 band blocks |
| 2 | **insert** | cycle *k*: the ISO 1550 dark |

and repeat. The stop stays in between a cycle's ISO 1550 dark and the next cycle's ISO 100 dark, so no
action is needed there. At the end of cycle 8 the stop is in and the session closes in that state.

Every block carries its own validity gate (section 4.3), so a missed swap is detected rather than
silently averaged.

## 4. Pre-registered criteria

All quantities are per Bayer channel on the 400 nm annulus (48-112 px from the measured centre), using
the per-channel in-frame reference, frames 2..6. The per-frame black reference is the corner patches, as
in `chref.py`; the annulus level is the quantity of interest because the patches cannot see it.

### 4.1 P0c-1: does the batch-common offset average down?

Let `L_k` be the annulus level of the *k*-th ISO 100 dark batch (k = 1..8), `s` their sample standard
deviation, and `SEM = s / sqrt(8)`. For the band, `S = mean(band) - mean(dark)` computed twice: against
the adjacent single dark, and against the eight-batch mean dark.

- **PASS (mechanism supported)** if `SEM <= 25 DN` per channel, i.e. the offset behaves as eight
  independent draws. The `S` quoted for the weak band is then the eight-batch one, with `SEM` as its
  error, and it replaces the P0b single-dark numbers.
- **FAIL** if `SEM > 25 DN`. Then the offset does not average as independent batches within this run,
  the weak-band annulus is recorded as **permanently unmeasurable with the present apparatus**, and the
  P0b single-dark value stands as an upper limit. A FAIL is a result, not a reason to add cycles.
- Report alongside: the ratio `SEM / (s / sqrt(8))` (trivially 1 by construction, so instead report the
  measured `s` against the P0 ladder's 45 DN), and `|S_mean - S_single|` against the predicted
  `s * sqrt(1 + 1/8)`.

### 4.2 P0c-2: is the black added after the gain?

For each cycle pair, `dD_k = L(D1550)_k - L(D100)_k` at the same 400 ms, same stop state, minutes apart.

- Report `mean(dD)` and `SEM(dD) = std(dD)/sqrt(8)`.
- **Post-gain** if `SEM(dD) <= 25 DN` per channel: the black level does not move with ISO at the target
  precision.
- Then `R = S(ISO 1550) / S(ISO 100)` per channel. **Prediction if post-gain: R = 15.5 +- 2** with the
  *noise* of `S(1550)` in DN equal to the noise of `S(100)` in DN, which would make ISO the weak-band
  lever and a 15.5x SNR gain. **Prediction if pre-gain: R = 1.0 +- 0.1**, which closes ISO for the
  annulus. Anything else is recorded as unexplained and the dense scan keeps ISO 100.
- **Saturation guard**: if any ISO 1550 band block has `peak_saturated_fraction > 0.01`, that ISO is
  unusable and only the ISO 100 half is analysed; this is decided by the audit record, not by eye.

### 4.3 Per-block validity gates, applied before any analysis

- a **dark** block is valid if `|core sum| < 50 DN`;
- a **band** block is valid if its core sum exceeds its adjacent dark by at least 100 DN.

A block that fails its gate invalidates its whole cycle. Failed cycles are reported as failures; the
session is **not** silently extended and no cycle is re-shot without a new decision. No threshold in this
section is lowered after looking at the data.

## 5. Non-claims

- No PSF, no model parameter, no T1/T2/T3 result. This measures a sensor black-level mechanism.
- The frozen 21-band `reconstruction` protocol is untouched.
- The outcome may select ISO 1550 for the dense scan's 400/750 nm blocks. That is a measured acquisition
  setting, not a new scientific admission, and it does not reopen P0b's ISO conclusions for the core.
- 750 nm is not measured here and remains unmeasured.
- No weak-band wing may be called measured on the strength of this run unless section 4.1 passes **and**
  the dark-vs-dark null test is repeated on this session's own darks at the reported precision. The
  annulus offset is the weakest link, so the null test travels with every claim.
- A PASS here establishes that batches can be averaged and/or that ISO helps the annulus; it does not by
  itself establish that the wing is a real optical signal rather than a residual structure.

## 6. Budget

| item | value |
|---|---|
| plans | 32 |
| frames | 192 (32 batches x 6) |
| size | 192 x 30.7 MiB = **5.8 GiB**, against 850 GB free on the host |
| time | **55-70 min** wall: about 7 min to export 5.8 GiB at the measured 13.6 MiB/s, the 32 burst captures total under 10 min (a 60-frame P0b batch ran in 1.3 min), and the rest is per-plan reference, audit and the 16 swaps |
| operator actions | 16 stop insert/remove, 32 per-plan condition confirmations |
| local archive | `E:/datasets/axon20/development/P0_OAP_SPLIT_20261211_02/` |
| remote archive | `D:/datasets/axon20/development/P0_OAP_SPLIT_20261211_02/` |

## 7. Execution record

To be completed after the capture: actual start/end, per-plan sizes, the gate results of section 4.3,
and whether any cycle was invalidated.
