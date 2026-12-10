# P0c: one dark set, two questions, immediately before the dense scan

Date: 2026-12-11. Apparatus: system B (`G0_OAP_SPLIT_20261211_P0C`). Status: **pre-registered, captured,
QC'd.** Sections 2-6 are the pre-registration as committed before the first frame (`d446bdc`, `294c3f9`)
and were not changed afterwards; sections 7-11 record what happened and are the result. Nothing in
sections 2-6 may be changed once the first frame exists.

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

### 7.1 What was captured

All 32 pre-registered plans, in the pre-registered order, on 2026-12-11 local time (the archive
timestamps are UTC and fall on 2026-12-10).

| item | value |
|---|---|
| first frame | 2026-12-10T18:32:17Z |
| last frame | 2026-12-10T20:19:07Z |
| wall clock, first frame to last | **106.8 min** (budget 55-70 min; see 7.3) |
| plans | 32 (`0000`-`0031`), all `hardware_authorized=true` |
| frames | 192, six per block, frame 1 discarded as pre-registered |
| bytes | 193 146 880 per plan, every plan identical; **6 180 700 160 total = 5.76 GiB** |
| stop operations | 16, one remove and one insert per cycle |
| reference spectra | 32, one per plan |
| archive | `E:/datasets/axon20/development/P0_OAP_SPLIT_20261211_02/` (32 plan dirs) and the same set on the capture host |
| verification | 32 plan audits, 32 per-plan `sha256` receipts, all `verified=true`; the packet was uploaded separately and its 33 files byte-checked |

Per-block audit facts: every plan reports `actual_isos` equal to its requested ISO, six frames, and one
batch. The largest `peak_saturated_fraction` in the session is **3.75e-07** (plan `0022`), so the
saturation guard of section 4.2 passes by four orders of magnitude and the ISO 1550 half is usable.

The reference arm was stable for the whole run: the 400 nm bin of the FieldSpec instrument signal moved
from 1737.61 to 1736.32 counts (**-0.074 %**), the 700 nm bin from 1719.12 to 1717.73 (**-0.080 %**), both
monotone in plan order. The 400 nm centroid stayed at 396.2 nm with a 7.0 nm peak-to-peak spread. This
matters only because it rules out source drift as a cause of the block-to-block changes below; it is not
a calibrated radiometric monitor and the service still reports `CALIBRATION_INVALID (EXPIRED)`.

### 7.2 The per-block gates, and the one block that failed

Section 4.3 gates were applied before any analysis: a dark block must have `|core sum| < 50 DN`, a band
block must exceed its own adjacent dark by at least 100 DN. The adjacent dark of the ISO 1550 band block
is the dark that *closes* its own cycle (`4k+3`), not the nearest preceding dark, because that is the
block the pre-registration paired it with.

| plan | role | ISO | core sum (DN) | peak | gate |
|---|---|---|---|---|---|
| 0000 | dark | 100 | -6.6 | 83 | PASS |
| 0001 | band | 100 | +1852.4 | 131 | PASS |
| 0002 | band | 1550 | +27714.4 | 895 | PASS |
| 0003 | dark | 1550 | +9.2 | 91 | PASS |
| 0004 | dark | 100 | +3.8 | 83 | PASS |
| 0005 | band | 100 | +1935.8 | 135 | PASS |
| 0006 | band | 1550 | +28811.8 | 974 | PASS |
| 0007 | dark | 1550 | +19.6 | 91 | PASS |
| 0008 | dark | 100 | -2.8 | 83 | PASS |
| 0009 | band | 100 | +1939.8 | 135 | PASS |
| 0010 | band | 1550 | +28449.0 | 938 | PASS |
| 0011 | dark | 1550 | +41.0 | 90 | PASS |
| 0012 | dark | 100 | +6.2 | 83 | PASS |
| 0013 | band | 100 | +2022.6 | 144 | PASS |
| 0014 | band | 1550 | +29512.4 | 1023 | PASS |
| 0015 | dark | 1550 | +7.2 | 92 | PASS |
| 0016 | dark | 100 | -7.0 | 83 | PASS |
| 0017 | band | 100 | +2034.2 | 146 | PASS |
| 0018 | band | 1550 | +29636.6 | 1023 | PASS |
| 0019 | dark | 1550 | +32.0 | 91 | PASS |
| 0020 | dark | 100 | +20.6 | 83 | PASS |
| 0021 | band | 100 | +2028.4 | 143 | PASS |
| 0022 | band | 1550 | +29363.8 | 1023 | PASS |
| **0023** | **dark** | **1550** | **-52.8** | **91** | **FAIL** |
| 0024 | dark | 100 | -8.0 | 83 | PASS |
| 0025 | band | 100 | +1983.4 | 135 | PASS |
| 0026 | band | 1550 | +29560.4 | 1023 | PASS |
| 0027 | dark | 1550 | -23.6 | 89 | PASS |
| 0028 | dark | 100 | -33.8 | 83 | PASS |
| 0029 | band | 100 | +1979.6 | 135 | PASS |
| 0030 | band | 1550 | +29802.6 | 1023 | PASS |
| 0031 | dark | 1550 | -28.2 | 90 | PASS |

31 of 32 blocks pass. The single failure is plan `0023`, the ISO 1550 dark that closes cycle 5, at
**-52.8 DN** against a 50 DN gate: a 2.8 DN miss, and negative, i.e. the black level *drooped* rather
than leaked light. Its own peak is 91 DN, the same as the other ISO 1550 darks, so it is not a stray
bright frame.

Per section 4.3 that invalidates the whole of cycle 5 (`0020`-`0023`) for both arms. The cycle was
**not** re-shot and the session was **not** extended: a failure is a result. Everything below therefore
uses **N = 7** (cycles 0, 1, 2, 3, 4, 6, 7) and divides the per-channel batch scatter by `sqrt(7)`
instead of `sqrt(8)`. **The 25 DN threshold is unchanged**; only the divisor moved, because the
pre-registration ties the threshold to what eight independent batches were predicted to give and the
measured scatter is the input to that prediction, not the criterion.

### 7.3 Deviations from the pre-registration

1. **N = 8 → N = 7**, forced by the `0023` gate failure, applied exactly as section 4.3 prescribes.
   Reported, not hidden.
2. **Wall clock 106.8 min against a 55-70 min budget.** The budget had already been raised from 45-55
   to 55-70 min in `294c3f9` before the run, by counting the 5.8 GiB export, the 32 reference spectra and
   the 16 swaps; it was still short by a factor of ~1.5. The measured cost is **3.3 min per plan**
   (32 plans, 192 frames), not the 1.9 min that a bare 60-frame burst implies, because every plan carries
   its own reference spectrum, audit and verified export. No scientific result depends on this, but the
   dense-scan budget must be built from 3.3 min/plan, not from a burst rate.
3. **The gate tool initially looked backwards.** `p0c_gate.py` first took the ISO 1550 band's adjacent
   dark to be the nearest preceding dark (`4k+1`) rather than the dark closing its own cycle (`4k+3`).
   That was corrected before the run reported here. No verdict can change: the only block whose
   comparison moves is `0022`, whose margin over either candidate dark is >27 000 DN against a 100 DN
   gate.
4. **4.1's "computed twice" is degenerate in this design, and its yardstick is mis-derived.** Each cycle
   holds exactly one ISO 100 band block and one ISO 100 dark block, so `mean(band) - mean(adjacent darks)`
   and `mean(band) - mean(all darks)` are algebraically the same number (they agree to 1e-14 DN). The
   pre-registered `|S_mean - S_single|` check is therefore vacuous at the level of means, and the
   `s·sqrt(1+1/8)` it is compared against is the null for two *independent* estimates, which these are
   not. Section 8 reports the per-cycle difference and the correct null for it.

## 8. P0c-1: the batch-common offset does average down

All values are per Bayer channel on the 400 nm annulus (48-112 px from the session centre
(1607.731, 841.060)), per-channel in-frame corner reference, frames 2-6, N = 7.

| channel | s (DN) | SEM = s/√7 | S(100) (DN) | band SEM | combined SEM | σ | DN/px | conservative σ | split-half sd | iid prediction |
|---|---|---|---|---|---|---|---|---|---|---|
| 0 B | 50.1 | **19.0** | +86.4 | 14.2 | 23.7 | **3.65** | 0.01075 | 3.22 | 38.9 | 38.3 |
| 1 G | 31.5 | **11.9** | +88.4 | 20.7 | 23.9 | **3.70** | 0.01099 | 3.70 | 24.4 | 24.1 |
| 2 G | 32.2 | **12.2** | +56.4 | 22.8 | 25.9 | **2.18** | 0.00701 | 2.18 | 25.0 | 24.6 |
| 3 R | 39.5 | **14.9** | +14.5 | 18.0 | 23.4 | **0.62** | 0.00180 | 0.62 | 30.6 | 30.2 |

**4.1 PASSES on its pre-registered criterion in all four channels** (SEM ≤ 25 DN). The per-batch
scatter `s` = 50.1 / 31.5 / 32.2 / 39.5 DN is consistent with the ~45 DN that the P0 eight-rung ladder
suggested, so the batch-to-batch behaviour is reproducible between sessions. The "conservative σ"
column replaces the combined SEM with the larger of it and the null-hypothesis prediction
`s·sqrt(2/7)`; only channel 0 moves, from 3.65σ to 3.22σ.

Two things must be said with the PASS, and both replace a comparison the pre-registration derived
incorrectly.

**First, the darks are indistinguishable from independent batches - which is all a dark-vs-dark test can
establish.** All 35 4|3 splits of the seven ISO 100 dark levels give |difference| maxima of
72.1 / 55.5 / 47.8 / 61.7 DN and sd 38.9 / 24.4 / 25.0 / 30.6 DN. A 4-vs-3 split difference has sd
`s·sqrt(1/4+1/3)` = 38.3 / 24.1 / 24.6 / 30.2 DN at the measured `s`, so the observed spread matches the
independent-batch prediction to within 1.5 % in every channel: no slow drift or other batch-level
structure appears beyond the scatter already counted. This statistic is **not** the error bar of `S`: it
is a difference of two group means (scale 0.76 s) while `S` is a seven-batch mean (scale 0.38 s), so its
maximum must not be compared with `S` directly, and section 5's warning is not discharged by that
comparison.

**Second, the pre-registered `|S_mean - S_single|` check is not a test of independence.** `S_mean` and
`S_adjacent` share the same band block, so their difference is just `mean_dark - dark_k`, whose mean
absolute value under independent batches is `0.739 s` = 37.0 / 23.3 / 23.8 / 29.2 DN. The observed
37.9 / 27.2 / 23.9 / 30.2 DN matches that. The pre-registered yardstick `s·sqrt(1+1/8)` =
53.6 / 33.7 / 34.5 / 42.2 DN is the prediction for two *independent* estimates and is the wrong null
here; the observed value confirms independence rather than showing that an adjacent dark shares the
offset with its band block.

What the darks cannot test is the band side. Every null in this section is dark versus dark, so a pedestal
that illumination induces in the band block and not in the dark block never enters it, and at
0.0108 DN/px such a pedestal would be 1/1500 of the block's own core level. 4.1 therefore establishes
that the 400 nm annulus excess is **not dark-side batch structure**; it does not establish that the
excess is optical. By the pre-registration the multi-batch values replace the P0b single-dark numbers as
the reported annulus values - +86.4 / +88.4 / +56.4 / +14.5 DN at 3.65 / 3.70 / 2.18 / 0.62 sigma - but
section 5 still forbids calling any of them a wing, and channel 3 does not even reach 1 sigma.

**Mechanism note, from the audit record.** The whole-frame batch mean (frames 2-6) varies across the 16
dark blocks by only **0.148 DN** peak to peak, while a single channel's annulus level moves by up to
~150 DN between cycles. One 8041-pixel channel tile moving 150 DN contributes 0.151 DN to the mean of
7.99 M pixels, so the two observations are quantitatively consistent: the "batch-common offset" is not a
global pedestal, it is a spatially structured (net-zero or near-net-zero) black pattern that the corner
patches cannot see. This is a consistency check, not a new criterion, but it explains why neither more
frames nor a whole-frame black model can remove it. Frame 1 remains excluded as pre-registered; on the
whole-frame mean it sits +0.021 DN (band) and +0.013 DN (dark) above the rest of its batch, and the
within-batch peak-to-peak is 0.056 DN on average.

**Robustness to the centre.** Recomputing S with the P0b centre (1608.41, 842.07) gives
+84.2 / +86.9 / +59.3 / +14.7 DN at 3.59 / 3.73 / 2.32 / 0.66σ; using each cycle's own measured centre
gives +86.5 / +89.1 / +57.9 / +16.3 DN at 3.68 / 3.75 / 2.29 / 0.72σ. All three pass 4.1 and no verdict
depends on the choice.

## 9. P0c-2: the black level moves with ISO, so the post-gain reading fails

Section 4.2 is read twice. `dD = L(D1550)_k - L(D100)_k` is the intra-cycle pair, where light fell on the
phone between the two dark blocks. `dD' = L(D100)_{k+1} - L(D1550)_k` is the cycle boundary, where the
stop never moved and no light was present between the two blocks. The second pair isolates ISO; the
first conflates ISO with light history. Both are reported because the pre-registration named only the
first, and the boundary pair is the stronger test of the same question.

| channel | mean dD (DN) | SEM | mean dD′ (DN) | SEM | n | light history dD+dD′ | \|dD\|/S(100) | post-gain |
|---|---|---|---|---|---|---|---|---|
| 0 B | **+298.0** | 41.8 | **-304.5** | 32.0 | 5 | -6.5 | 3.4x | **FAIL** |
| 1 G | **-120.7** | 62.9 | **+126.7** | 74.9 | 5 | +6.0 | 1.4x | **FAIL** |
| 2 G | **-171.2** | 26.5 | **+174.2** | 31.2 | 5 | +3.0 | 3.0x | **FAIL** |
| 3 R | **+255.7** | 34.0 | **-277.9** | 29.0 | 5 | -22.2 | 17.6x | **FAIL** |

**All four channels fail, on both readings.** The mean shift is 4.8-12.2x the 25 DN gate, and the SEM of
`dD` is itself above 25 DN in every channel (26.5-74.9), so the failure is not marginal in either
statistic. `dD'` has n = 5 rather than 7 because cycle 5 is invalid and cycle 7 has no successor.

The two readings have opposite signs and nearly equal magnitudes, so their sum - the change from one
cycle's ISO 100 dark to the next cycle's, with light having fallen in between - is small:
-6.5 / +6.0 / +3.0 / -22.2 DN. **Light history is therefore not what moves `dD`; the ISO change is.**
The shift is structured rather than random: the blue (channel 0) and red (channel 3) tiles move
together, and the two green tiles move together, with the green shift in the opposite direction. That is
a CFA-role-dependent black level, which is a plausible sensor behaviour and not a measurement artefact
of the kind a random offset would produce.

Consequences, stated exactly as pre-registered:

- **Post-gain fails**: a post-gain pedestal would not move between ISO 100 and ISO 1550 at 400 ms, and it
  moves by 120-300 DN.
- **Pre-gain also fails**: `R = S(1550)/S(100)` would then be 1.0 ± 0.1, and it is not (below).
- **`R` is not usable as a criterion**, and is recorded rather than interpreted: 20.6 ± 7.6,
  16.0 ± 4.1, 4921 (channel 2 diverges, because its `S(100)` crosses zero in two cycles and one cycle
  alone gives R = 34 376), 8.6 ± 5.1. The fact that channels 0 and 1 bracket the post-gain prediction of
  15.5 is not evidence for post-gain: a black level that moves by 300 DN enters the numerator and
  denominator of `R` as well, so `R` cannot discriminate the hypothesis that `dD` already rejected.
- **The outcome is "anything else"**: recorded as unexplained, and the dense scan keeps ISO 100.

**Saturation guard passes**: maximum `peak_saturated_fraction` 3.75e-07 against a 0.01 gate, so the
ISO 1550 half is not rejected for saturation. It is rejected as an ISO lever because the black moves.

### 9.1 Diagnostic: what ISO 1550 did to the annulus, and why it is not promoted

Not a pre-registered criterion, and not a decision. `S(1550)` uses each ISO 1550 band block against the
ISO 1550 dark that closes its own cycle.

| channel | S(1550) (DN) | SEM | σ | DN/px | split-half sd (DN) | iid prediction |
|---|---|---|---|---|---|---|
| 0 B | +1113.7 | 64.4 | 17.3 | 0.1385 | 61.7 | 60.8 |
| 1 G | +1035.6 | 87.9 | 11.8 | 0.1288 | 141.9 | 139.9 |
| 2 G | +999.4 | 38.3 | 26.1 | 0.1242 | 53.7 | 52.9 |
| 3 R | +564.1 | 40.2 | 14.0 | 0.0702 | 70.3 | 69.3 |

The ISO 1550 darks are independent-batch consistent to the same 1.5 % as the ISO 100 ones, so the
12-26 sigma reflects the 15.5x signal and not a quieter reference. Referred back to the ISO 100 gain
(dividing the 1550 arm by the nominal 15.5), its annulus uncertainty is 2.5-5.7 DN against 11.9-25.9 DN
for the ISO 100 arm. This is a real lead and it is the one result of P0c that points at a better
weak-band setting.

It is nevertheless **not** promoted to a dense-scan setting, for three reasons that are all in the data:

1. The mechanism that moves the black with ISO is unexplained. A gain-dependent black *structure* that
   happens to sit on the annulus would produce exactly the observed pattern, so `S(1550)` is not yet
   known to be optical signal rather than an ISO-dependent reference error.
2. The annulus-to-core fraction is not ISO-invariant in channel 3: the annulus is 4.8 % of the core sum
   at ISO 100 and 12.7 % at ISO 1550, a factor of 2.6, while the same ratio stays within 0.79-0.88 in
   channels 0 and 1. A scaled copy of the same halo would keep the fraction fixed; a black artefact
   would not.
3. Section 4.2 says "anything else ... the dense scan keeps ISO 100". Promoting ISO 1550 now would be
   exactly the post-hoc threshold change that section 4.3 forbids, and the dense scan is not blocked on
   it.

Using ISO 1550 for the weak bands therefore requires its own pre-registration, with an ISO-matched
adjacent dark per block and a null test on the ISO 1550 darks at the precision being claimed.

## 10. What this changes for the dense scan

- **ISO stays 100**, as pre-registered. P0b's ISO conclusions for the core are not reopened, and this
  run adds no reason to reopen them.
- **The weak-band design should use many short batches, not one long batch.** That is the one thing 4.1
  established, and it is the mechanism the P0b amendment named as the only supported remedy. At N = 7
  the annulus uncertainty is 23-26 DN combined, i.e. ~0.0030 DN/px per channel, and more cycles reduce it
  as `1/sqrt(N)` as long as the batches stay independent - which is what the split-half null tests, and
  what it passed here.
- **The dark null travels with every weak-band number, and it does not cover the band side.** A
  multi-batch mean at 3.2-3.7 sigma whose darks are indistinguishable from independent batches is a
  measured *annulus excess*; whether that excess is optical is a separate question that no dark-vs-dark
  test can answer. The dense scan should quote the split-half null on its own darks beside the signal,
  as a homogeneity check on the reference rather than as the error bar.
- **400 nm channel 3 (R) is not measurable** at 0.62 sigma, and **750 nm is not measured at all.**
  Neither changes: 750 nm was excluded from this run deliberately.
- **No PSF, no model parameter, no tier, no protocol change.** The frozen 21-band `reconstruction`
  protocol still consumes system A's kernels and is untouched.

## 11. Artefacts and reproduction

Durable copies live in the dataset's `qc/` directory beside the 32 plan directories:

| file | what it is |
|---|---|
| `p0c-check.json` | every quantity in sections 8 and 9: levels, SEM, null tests, dD and dD′, R, S(1550), centre sensitivity, frame-1 and whole-frame checks |
| `p0c-center.json` | per-plan centroids and the session mean centre |
| `p0c-session-summary.json` | per-plan batches, frames, bytes, camera means, saturation |
| `p0c_check.py` | 4.1, the null tests, 4.2, the saturation audit |
| `p0c_gate.py` | the per-block 4.3 gates of section 7.2 |
| `p0c_center.py`, `p0c_summary.py`, `chref.py`, `frames.py`, `stage.py` | centre check, summary, per-channel reference and archive readers |
| `configuration.json`, `plan-packet/` | the authorised configuration and the 33-file plan packet |

`p0c_gate.py` prints the table of section 7.2 and is the only place the gate verdicts are decided.
`p0c_check.py` carries the invalidation itself as `FAILED = {23}` with the reason in its docstring, and
derives `CYCLES` from it, so the N = 7 used in sections 8 and 9 cannot be lost by re-running it. No
hardware was used for any of these; they read the archived frames only. The camera, the phone and the
FieldSpec were not touched after plan `0031`.
