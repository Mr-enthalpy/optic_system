# P0b: ISO check and the weak-band frame budget

Date: 2026-12-11. Apparatus: system B (`G0_OAP_SPLIT_20261211_P0B`). Hardware: **executed 2026-12-11**,
all 10 plans 0000–0009 captured, archived and reverified (264 frames, 8.48 GB = 7.90 GiB on disk,
63.7 min from the first opening-dark record to the last closing-dark record).
Plan packet: `outputs/p0_oap_split_20261211` (10 plans, 264 frames, **~8.1 GiB** budgeted; the 4.12 GiB
first quoted here was corrected in section 8, and the realised total is 7.90 GiB).
Configuration: [`2026-12-11-oap-splitter-p0b.json`](2026-12-11-oap-splitter-p0b.json).
Predecessor: [`2026-12-10-p0-oap-execution.md`](2026-12-10-p0-oap-execution.md).

This note answers two questions that had to be settled before P0b could be planned: what ISO can
actually do for a weak band, and how many frames the weak bands need. Both are answered from the
archived P0 data and the phone's own camera characteristics; nothing here is a new capture.

## 1. What ISO means on this camera

`phone-inventory.json` (read from the device, not assumed):

| camera | facing | sensitivityRange | maxAnalogSensitivity | postRawSensitivityBoostRange | maxFrameDuration |
|---|---|---|---|---|---|
| 0 | 1 | 100–1600 | 1600 | 100–3199 | 30.0 s |
| 1 (front, used) | 0 | 100–6200 | **1550** | 100–3199 | 426.6 ms |

Three separate facts follow, and they must not be merged:

1. **ISO 100–1550 is real analog gain.** `android.sensor.maxAnalogSensitivity = 1550` is the
   advertised ceiling of the analog path. Above 1550 the difference is applied digitally.
2. **`postRawSensitivityBoostRange` is not ours.** It ranges to 3199 but only applies to the
   YUV/JPEG path; P0 and P0b capture `RAW_SENSOR`, where it has no effect.
3. **Gain cannot create photons.** Raising ISO at fixed exposure multiplies signal and noise by
   the same factor, so SNR is unchanged. Raising ISO to shorten exposure loses photons
   proportionally: 400 ms → 26 ms at ISO 1550 is 15.5× fewer photons, i.e. SNR worse by 3.9×.

The one benefit analog gain can give is reducing *quantisation* noise relative to the signal. That
benefit only exists if the ADC quantisation is comparable to the read noise. It is not:

| band | shot slope (DN/DN) | implied conversion | read floor |
|---|---|---|---|
| 550 nm | 0.326 | 3.07 e-/DN | 5.13 DN (15.8 e-) |
| 450 nm | 0.725 | 1.38 e-/DN | 2.80 DN (3.9 e-) |
| 650 nm | 0.216 | 4.64 e-/DN | 2.95 DN (13.7 e-) |

The per-band conversions disagree (1.4–4.6 e-/DN), so the ladder cannot pin the true conversion
gain; that is a limit of the archived exposure ladder, not a result. The conclusion does not depend
on it. The ratio of read noise to the quantisation noise floor is `read_dn · √12`, which is
independent of the conversion: **9.7–17.8** across the three bands. Read noise sits an order of
magnitude above quantisation, so there is no gain headroom to recover, under any of the fits.

**Decision: ISO is rejected as a lever for the weak bands.** P0b keeps ISO 100 everywhere except
for one deliberate test pair, so the rejection is measured rather than argued:

- `..._0007_preflight`: 400 nm, 102.4 ms, ISO 100, 3 frames
- `..._0008_preflight`: 400 nm, 102.4 ms, ISO 1550, 3 frames

If RAW scales by ≈15.5 in DN and the noise scales with it, the gain reaches the sensor but does not
improve SNR. If the ratio is ≈1, ISO does not reach the RAW stream at all, which is a stronger
negative. Either outcome closes the question.

> **Corrected by section 9.** The pair was measured, and it falsified the noise assumption behind this
> decision: the signal scales by 14.4 but the noise by only 5.5, so SNR improves by 2.6×. The read-floor
> table above was never measured in the weak bands and is outlier-inflated even where it was measured.
> The decision to keep ISO 100 *for this session* still stands, for procedural and annulus reasons
> explained in section 9, but the general claim that ISO cannot help is withdrawn.

## 2. The weak bands are not photon-limited at 60 frames

Frame stacking reduces white noise as √N, so the naive requirement for the weakest 400 nm outer
tile (SNR 0.29 in a 6-frame P0 batch) is about 640 frames. That estimate is wrong, because the
6-frame scatter is not white noise:

| band @ 400 ms | single-frame scatter | white prediction | ratio |
|---|---|---|---|
| 400 outer, per channel | 47–100 DN | 43 DN | 1.1–2.3 |
| 400 near, per channel | 18–31 DN | 19 DN | 0.9–1.6 |
| 650 outer, per channel | 129–286 DN | 70 DN | 1.9–4.1 |

The excess is a **per-batch global black offset**, common to the whole frame, not speckle:

- every one of six signal-free corner/mid patches moves together (e.g. 400 ms post-dark minus
  pre-dark is +0.014 to +0.021 DN on all six patches);
- the difference image is flat at block scale (8×6 block means spread 0.006 DN);
- the offset flips sign with exposure and does not track time monotonically
  (400 ms: +0.018 DN; 102.4 ms: −0.017 DN).

For an 8044-pixel single-channel tile this offset is 145 DN, while the white-noise term of a
60-frame stack is 43.3/√60 = 5.6 DN. **60 frames already puts photon noise 26× below the identified
systematic**, so adding frames does not buy anything; 640 frames would still be dominated by the
offset. The correct next target is the offset, not the exposure time.

A second P0 defect is visible in the same data: **frame 1 of a batch is systematically offset** by
up to +0.10 DN at 400 ms (and −0.05 DN at 0.1 ms), while frames 2–6 sit at the 0.001–0.003 DN white
floor. P0 averaged all six frames, which biased every batch mean by up to 0.017 DN. P0b reserves
one frame per batch as a discard; the 60-frame stacks keep 59.

The four Bayer tiles are reported separately by QC for a physical reason, not a bookkeeping one:
at 400 nm the front camera's BGGR channels respond differently, so the band-minus-dark difference
has a row-parity structure of −0.060 DN that is uniform over the whole frame (column parity is
0.005 DN). Any per-tile average must stay per-channel.

## 3. Design response

The only lever that addresses the offset is **temporal proximity of the reference**, so 400 nm gets
a dedicated 400 ms dark immediately before it. This costs no extra operator action: the opening
dark block already needs the stop inserted, so the tight bracket is taken at the end of that block
while the stop is still in.

| # | plan | content | frames |
|---|---|---|---|
| 0000 | dark | 8-exposure opening bracket (stop in) | 48 |
| 0001 | dark | 400 ms only, tight bracket (stop still in) | 6 |
| 0002 | 400 nm | 400 ms deep stack | 60 |
| 0003 | 750 nm | 400 ms deep stack | 60 |
| 0004 | 550 nm | 800, 1200 µs | 12 |
| 0005 | 450 nm | 4800, 6400 µs | 12 |
| 0006 | 650 nm | 1600, 2000 µs | 12 |
| 0007 | 400 nm | 102.4 ms, ISO 100 | 3 |
| 0008 | 400 nm | 102.4 ms, ISO 1550 | 3 |
| 0009 | dark | 8-exposure closing bracket (stop in) | 48 |

Stop operations: insert for 0000–0001, remove for 0002–0008, insert for 0009. Three actions, the
same count as the previously approved session bracket. The 400 nm light block then starts within a
few minutes of a 400 ms dark instead of up to 26 min away.

Estimated cost at the P0 cadence (~9–12 s per frame including export and archive): about 45–50 min
and 4.12 GiB.

## 4. What this does not establish

- No data was taken. `hardware_authorized` stays `false`; nothing here advances scientific admission
  or the Meta pin.
- 60 frames is justified as *sufficient*, not as a demonstration that the 400 nm outer wing is
  measurable. Whether the tight bracket removes enough of the offset is a P0b question.
- The conversions in §1 are inconsistent across bands; only the k-independent read-versus-
  quantisation ratio is used.
- The offset's time structure is unknown between the P0 brackets. If it is a step process rather
  than a slow drift, a tighter bracket will not help and P0b will show that.
- ISO behaviour of the RAW stream is *predicted*, not yet measured; plans 0007/0008 exist to measure
  it.

## 5. Supporting artefacts

- `outputs/p0_oap_split_20261210_ops/ptc.py` → `photon-transfer.json` (photon transfer curve).
- `outputs/p0_oap_split_20261210_ops/phone-inventory.json` (device camera characteristics; the adb
  startup banner that had polluted the file was stripped and the polluted copy kept as
  `phone-inventory.json.banner-polluted.bak`).
- `outputs/p0_oap_split_20261211/preparation.json` (deterministic packet manifest).

## 6. Pre-registered runbook and acceptance criteria

Written before any P0b frame was captured. Nothing below may be changed once results exist.

### 6.1 Stop choreography

| step | action | plans |
|---|---|---|
| 1 | stop inserted before the pinhole | 0000, 0001 |
| 2 | stop removed | 0002–0008 |
| 3 | stop inserted again | 0009 |

The plan packet validates frame counts and archive integrity but **not** darkness. So after 0000
the 400 ms batch is checked against the 800 µs batch in the PSF support: a bright difference means
the stop was not in place and the block is invalid, not merely unusable.

### 6.2 P0b-1: does ISO reach the RAW stream?

Compare 0007 (ISO 100) and 0008 (ISO 1550) at 400 nm, 102.4 ms, using the same PSF support.

- ratio 15.5 ± 2 with noise scaled by the same factor → gain reaches RAW, SNR unchanged; ISO closed
  as a lever, negative.
- ratio 1.0 ± 0.1 → the RAW stream ignores ISO; ISO closed, more strongly negative.
- anything else → record as unexplained and do not use ISO.

Pass/fail here does not gate the frame-count result.

### 6.3 P0b-2: does a tight dark bracket reduce the per-batch offset?

The 400 nm stack (0002) is bracketed by 0001 (400 ms dark, minutes before) and by 0009's 400 ms
rung (tens of minutes after). The 750 nm stack (0003) is bracketed only by distant blocks and is
the control.

Measured quantity: the whole-frame black offset at 400 ms, estimated from six signal-free patches,
as the difference between the bracketed dark and the opening dark block.

- P0 baseline offset between two darks 52 min apart: **0.018 DN**.
- pre-registered pass: bracketed residual **< 0.006 DN** (3× better), with the 750 nm control
  expected to stay near 0.018 DN. If both fall together, the improvement is session-wide rather
  than a bracket effect, and that must be stated as such.

### 6.4 P0b-3: does frame 1 stay out of the mean?

Recompute the frame-1-minus-rest offset per batch on the new data. It must reproduce the P0 sign
and magnitude scale (up to +0.10 DN at 400 ms). If the new batches show no first-frame anomaly, the
P0 observation was session-specific and the discard rule is relaxed only with that evidence.

### 6.5 P0b-4: is the 400 nm outer wing measurable?

Reported per Bayer channel. No claim of measurability is allowed unless 6.3 passes, because the
outer-wing signal (~0.02–0.05 DN/px) is below the unbracketed reference error. If 6.3 passes, the
60-frame white term (5.6 DN per 8044 px tile) sets the quoted uncertainty and the per-channel SNR is
reported as measured, including negative or null results.


## 7. Outcome of section 6 (written mid-session; section 11 and 12 add the post-closing results)

**6.1 darkness: pass.** Core-region sum at 800 us versus 400 ms is 28227.4 versus 28211.2 DN, a 0.06 %
difference, so the opening block really is dark and the stop was seated. On the final estimator (patch
referenced, frame 1 dropped, measured centre) the same comparison is -4.9 versus -2.2 DN, i.e. both
rungs sit on zero; the closing block is dark on the same test at 400 ms (-14.5 DN core, no positive
leak).

**6.2 ISO pair: numeric pass, noise clause falsified.** Signal ratio 14.42, inside the pre-registered
13.5–17.5 band, but the noise ratio is 5.53, so SNR improves by 2.6× rather than staying unchanged.
Section 9 gives the measurement and corrects section 1; no pre-registered criterion is altered.

**6.3 tight bracket: FAIL, as pre-registered.** The bracketed 400 ms dark (plan 0001) differs from the
opening 400 ms rung (plan 0000) by 0.0237 DN/px of whole-frame level, against a 0.006 DN threshold and
a 0.018 DN P0 baseline. The bracket is therefore not merely insufficient; it is worse than the
baseline it was meant to beat.

The closing dark resolves why. Plan 0009 (about 57 min after the opening) reads +64.00781 DN, within
0.0006 DN of the bracketed dark (0001, +64.00836) and 0.0231 DN above the opening (0000, +63.98470).
Two darks spanning the whole session therefore agree with each other and both disagree with the first:
the level **steps once between 0000 and 0001 and then holds** across the ~57 min that separate 0001 and
0009. The tight bracket reproduced the later state but not the opening state it was meant to predict,
which is still a failure of the bracketing idea, and it means a band acquired after the step must be
referenced to the post-step darks rather than to the opening dark.

**Underlying cause, found while diagnosing 6.3** (details in
[the black-reference amendment](2026-12-11-qc-black-reference.md)): the discriminating residual is not
a whole-frame level but a per-Bayer-channel one. Two darks one minute apart differ by a row-parity
offset of 132 DN on an 8044-pixel channel tile, while their all-channel totals agree to +4 DN. The
offset is a per-batch state: eight exposure rungs of one ladder scatter over -62 to +71 DN without
respect to signal or time, and the 52-minute P0 pair happened to agree better (-8 DN) than the
one-minute P0b pair. No bracket and no frame count reduces it, because it is constant within a batch.

**6.4 frame 1: reproduced.** The per-batch frame-1 offset is +0.090 DN at the darkest rung of plan
0000, matching the P0 observation of up to +0.10 DN at 400 ms. The discard rule stands.

**6.5 weak-band measurability: no claim is permitted.** Since 6.3 failed, section 6.4's own gate
applies: neither weak-band outer wing may be called measurable. A null test run on the same estimator
confirms this independently of the bracket - see section 4 of the black-reference amendment, which also
withdraws two significance figures quoted from P0 earlier in the session.

The scale of the problem is best shown by how far the answer moves with the dark reference, using only
references the protocol already permits (all three are dark plans at the same 400 ms rung). Taking the
400 nm plan against the session mean of 0000/0001/0009 gives channel totals +95/+61/+149/+57 DN; against
0001 alone it gives +61/+33/+149/+52; against 0000 alone +114/+110/+81/−15. At 750 nm the same choice
moves the totals from **32 DN (mean |t|, reference 0001) to 235 DN (reference 0009), a factor of seven,
and flips the sign of two channels**. A band whose measured energy depends this strongly on which legal
dark is subtracted is reference-limited, not signal-limited, and cannot support a wing measurement.
No reference is preferred here: the closing dark is as dark as the opening one (400 ms core −14.5 DN, no
positive leak), and that is exactly why the ambiguity cannot be resolved within this session.

**Consequence for the remaining plans.** Plans 0002 and 0003 were acquired as designed, but they cannot
rescue either weak-band wing: their 60-frame stacks reduce only the white term (36 DN to 10.6 DN on the
750 nm annulus) and leave the 100-160 DN per-batch channel offset untouched. They were still worth
running, and were run, because they measure whether that offset is really invariant across a 60-frame
batch - the assumption the "more frames cannot help" prediction rests on - and because they carry the ISO
pair and the frame-1 replication. Section 10 reports that measurement: the patch reference is stable
within a batch to 0.0009 DN/px, but the annulus is not, so the prediction holds in the form that matters.

The mechanism that the data do support is averaging over batches rather than over frames; that is a
design for a later, separately authorised session, not a change to this one.

## 8. Capture incident on plan 0004, and a corrected size budget

**What happened.** At 2026-12-11T01:40:58 local the plan 0004 capture failed with
`ADB export timed out; device identifier withheld, partial archive retained` after the phone had
already produced batch 0 (six frames at 800 us). The remote `original_export.tar` stopped at
10.4 MiB against an expected ~184 MiB, so the transfer stalled rather than merely running slowly:
plans 0002 and 0003 had each moved 4.7 GiB of the same kind of data minutes earlier, and the host
disk had 850 GB free throughout.

**What was not lost.** The phone still held the run (`run_1796924307900_0125d06d`). A re-export of
exactly that run with the same library call at 02:0x completed in **13.5 s at 13.6 MiB/s**, producing
a complete 184.2 MiB archive with all six declared frames `dng_status=saved`, `requested_frames=6`,
`requested_exposure_ns=800000`, `condition="point"`, `condition_verified=True`. So the failure was a
transport stall, and the measured frames were never at risk.

**Why the plan was re-run anyway.** Plan 0004 has two 6-frame batches (800 and 1200 us). The failure
occurred inside batch 0, so batch 1 was never captured and the plan was incomplete by construction;
recovery could not have produced the planned 12 frames. The plan was therefore re-captured from
scratch through the normal path at 02:1x, and both the failed remote tree and the failed local tree
(which held the already-acquired FieldSpec reference for that attempt) were renamed with an
`.export-failed-20261211T0140Z` suffix and preserved, not deleted. The recovered batch-0 export is
kept inside that same directory as `recovered_batch0_export/`; it is evidence, not part of the record.

**Consequence for the record.** The failed attempt stays visible as a dated failure with its own
`pipeline.json` and its own reference measurement. Nothing was rewritten to look like a clean run,
and the re-captured plan carries its own reference.

**The orphaned phone run is still on the device.** It is not deleted: deleting acquired frames needs
an explicit instruction, and the phone has 96 GB free so there is no pressure to do so.

**Corrected size budget.** The P0b plan estimated 4.12 GiB for 264 frames, i.e. 16 MB per frame,
which is the size of the raw plane alone and ignores the DNG and the second copy inside the export
tar. The measured figure is **30.7 MiB per frame** at every size that can be checked:

| plan | frames | local payload | MiB/frame |
|---|---|---|---|
| 0000 dark | 48 | 1474 MiB | 30.7 |
| 0001 dark | 6 | 184 MiB | 30.7 |
| 0002 | 60 | 1833 MiB | 30.6 |
| 0003 | 60 | 1833 MiB | 30.6 |
| recovered 0004 batch 0 | 6 | 184.2 MiB (tar) | 30.7 |

So P0b costs about **8.1 GiB**, not 4.12 GiB, and P0's own 8.81 GiB / 294 frames = 30.0 MiB per frame
had already implied this. Any future budget built from the per-frame raw-plane size will
underestimate by roughly 1.9x; this correction supersedes the 4.12 GiB figure quoted earlier in this
note and in the session plan.

### 8.1 What a retry actually requires

Recorded because a re-run is not simply "call the same script again", and the first retry attempt
failed for a local reason unrelated to the instrument:

- `capture_one.py` refuses to start if the plan directory exists on either side, by design.
- Its per-plan log files are opened with mode `xb`, so a leftover `-capture.log` / `-archive.log`
  aborts the retry before any device is touched. The first retry attempt failed exactly there, with
  `FileExistsError`, and no frame was lost.
- `one_ref.py` reuses an existing `<plan>-ref-job.json` instead of acquiring a new reference. That is
  the right behaviour here: the reference is a measurement of the source spectrum at the same
  monochromator setting, taken with the fiber face open about ten minutes earlier, so the retry
  reused that measurement rather than manufacturing a second one.

So the retry procedure is: move the failed remote plan tree aside, move the failed local tree aside,
move the stale per-plan logs aside, then run. Nothing is deleted, and every moved tree keeps a
timestamped name.

## 9. The ISO pair does not close ISO the way section 1 predicted

Written after plans 0007 and 0008 were archived. This section corrects section 1; it changes no
pre-registered criterion and no captured plan.

**What was measured.** 400 nm, 102.4 ms, same PSF support, ISO 100 (plan 0007) versus ISO 1550
(plan 0008):

| quantity | ISO 100 | ISO 1550 | ratio |
|---|---|---|---|
| core signal above black | 1.131 DN | 16.319 DN | **14.42** |
| far-field temporal noise (mean per-pixel std, four corners) | 0.385 DN | 2.129 DN | **5.53** |
| corner pixels that moved at all between frames | 0.59 | 0.98 | — |

The signal ratio is **14.42**, inside the pre-registered 13.5–17.5 band: the gain does reach the RAW
stream. But the noise ratio is **5.53**, not 14.4, so **SNR improves by 2.6×**. The pre-registered
outcome required the noise to scale with the signal ("SNR unchanged"); that clause is **falsified**.

**Why it is falsified, and why section 1 was wrong.** At ISO 100 the 400 nm / 102.4 ms core is only
**1.13 DN** above black, and most corner pixels are *exactly identical* from frame to frame — only 59 %
moved at all. That is the signature of an image sitting on the quantisation floor. Analog gain lifts the
same region to 16.3 DN and 98 % of the corner pixels move, so the gain buys SNR the ISO-100 image could
not reach. This is precisely the benefit section 1 named and then dismissed.

Section 1 dismissed it on the read-floor column (2.8–5.1 DN, "an order of magnitude above
quantisation"). That column has two defects:

1. **It was never measured in the weak bands.** `ptc.py` fits only rungs with mean signal in
   (5, 900) DN. At 400 and 750 nm no rung reaches 5 DN — 0 of 7 are usable — so the fit says nothing
   about either band. The 2.8–5.1 DN figure is from 550/450/650 nm only.
2. **Even there it is outlier-inflated.** The fit uses the *mean* per-pixel variance, which hot pixels
   and defects dominate. Refitting the same rungs on the *median* variance gives intercepts of
   1.76 DN (550 nm), 0.00 DN (450 nm) and 0.14 DN (650 nm) — at or near the quantisation floor, not an
   order of magnitude above it.

So the premise "read noise sits an order of magnitude above quantisation, so there is no gain
headroom" was not supported by the data it cited. **The claim that ISO is rejected as a lever is
withdrawn as stated.** ISO 1550 does improve SNR, by 2.6×, at the exposure the weak bands are measured
with.

**What this does not change.** It does not make either weak-band wing measurable, and it does not
change the verdict of 6.5. The weak-band limit is the per-Bayer-channel black structure of
~100–160 DN per 8044-pixel tile described in section 2 and the black-reference amendment: constant
within a batch, and much larger than the quantisation floor the ISO gain acts on. The 60-frame annulus
signal is already hundreds of DN, so lifting the core out of quantisation does not touch the structure
that hides the wing. ISO and the black offset are different problems.

**Why keeping ISO 100 for this session was still right.** Pre-registration forbids a mid-run change, so
the pair could not be allowed to alter the remaining plans even had it looked favourable. And the
annulus is black-limited, not quantisation-limited, so ISO would not have rescued the weak bands anyway.
What is withdrawn is the *general* claim and the table it rested on, not the choice made for this
session.

**One open, testable question.** The far-field black level is essentially unchanged by ISO
(63.97 vs 64.02 DN). If the per-batch black structure is likewise added *after* the gain, then
amplifying the signal 14× would shrink its *relative* effect by 14×, which would be a real route to the
weak bands. That is a hypothesis, not a measurement: nothing here shows how the black structure behaves
under gain. It would need its own authorised comparison — 400 nm at 400 ms, ISO 100 versus ISO 1550,
same dark, both weak-band annuli, and the 6.3b null test repeated at ISO 1550 — before it could change
any plan. It is recorded as a candidate, not scheduled.

**Recorded action.** The 6.2 check in `p0b_check.py` had two faults: it selected plan 0002 (400 nm at
400 ms) instead of 0007, so it printed "not archived yet" after the pair existed; and it tested only
the signal ratio, so the "SNR unchanged" clause could not be evaluated. Both are fixed, and
`p0b-check.json` now carries the ratio, the noise ratio, the SNR gain and the moved-pixel fractions.
The pre-registered numeric band (13.5–17.5) is unchanged.

## 10. Is the black offset really constant inside a 60-frame batch?

P0b's remaining scientific value was to test the assumption behind "more frames cannot help": that the
per-batch black offset is constant inside a batch. `within_batch.py` measures the observable half — the
patch-level reference that `chref.py` subtracts — on the two 60-frame weak-band batches. The annulus half
is the dark-vs-dark null test's job, because the corner patches cannot see the annulus.

| batch | channel | frame-to-frame std (DN/px) | detrended std | drift over 59 frames | R² | SEM of the 59-frame mean |
|---|---|---|---|---|---|---|
| 0002 400 nm | ch0 | 0.00641 | 0.00589 | +0.0087 | 0.16 | 0.00083 |
| | ch1 | 0.00645 | 0.00593 | +0.0087 | 0.16 | 0.00084 |
| | ch2 | 0.00681 | 0.00670 | +0.0043 | 0.03 | 0.00089 |
| | ch3 | 0.00682 | 0.00670 | +0.0044 | 0.03 | 0.00089 |
| 0003 750 nm | ch0 | 0.00764 | 0.00686 | +0.0116 | 0.20 | 0.00100 |
| | ch1 | 0.00789 | 0.00640 | +0.0158 | 0.34 | 0.00103 |
| | ch2 | 0.00780 | 0.00774 | +0.0033 | 0.02 | 0.00102 |
| | ch3 | 0.00750 | 0.00749 | −0.0014 | 0.00 | 0.00098 |

Two things follow.

**The patch reference is stable within a batch.** Detrending barely changes the scatter (0.0064 → 0.0059
and so on) and the linear trend explains at most a third of the variance (R² ≤ 0.34, mostly ≤ 0.2), so the
frame-to-frame motion is largely random rather than a drift. A 59-frame mean therefore has a patch-level
SEM of **0.0008–0.0010 DN/px**, about eight times better than one frame. Within a batch, averaging does
reduce patch-level black noise.

**But the patch reference is not the annulus.** The dark-vs-dark null test puts the *annulus* residual at
**0.0066–0.0097 DN/px** for the four 400 nm channels, and 0.0010–0.0041 DN/px at 750 nm (where the null
totals are only 1–2× their own sector SEM, so 750 nm is an upper limit, not a detection). At 400 nm that
residual is **7–12× the 59-frame patch SEM**, and it is a *between-batch* structure: two darks a minute
apart carry different annulus levels that `chref.py` cannot see and a 60-frame mean cannot average away,
because each batch carries one constant offset.

So the assumption holds in the form that matters: **the 60-frame mean is limited by a batch-common annulus
offset of ~0.01 DN/px at 400 nm, not by within-batch noise of ~0.001 DN/px.** Adding frames moves the
second number and leaves the first. Reducing the first means averaging many short batches, which is the
separately authorised design, not this session.

A cross-check deliberately not used as the main number: the 0002 and 0003 batch means differ by
+0.018/+0.001/−0.050/−0.043 DN/px (mean |offset| 0.028). That is an upper bound rather than a black offset,
because the two batches are different wavelengths and could carry a real diffuse background difference. The
dark-vs-dark null test is the clean measurement and is the one quoted above.

## 11. The spot moved on the sensor between P0 and P0b

Re-seating the splitter and inserting/removing the stop is a mechanical intervention, so the band
centroids cannot be carried over from P0. `center_check_p0b.py` measures them again on the P0b session:
a 33x33 window around the P0 seed, the mean of the opening and closing darks at the same exposure
subtracted, intensity-weighted centroid, frames 2..6 of the batch. It is run at every exposure each band
has, so an exposure-dependent bias would appear as a trend inside a band.

| band | exposure (us) | cx | cy | cx - P0 | cy - P0 | net DN |
|---|---|---|---|---|---|---|
| 400 | 400000 | 1608.943 | 841.900 | -3.74 | +0.51 | 2251 |
| 750 | 400000 | 1608.226 | 842.277 | -4.70 | +0.53 | 2414 |
| 550 | 800 | 1608.277 | 842.099 | -4.56 | +0.97 | 13034 |
| 550 | 1200 | 1608.244 | 842.061 | -4.60 | +0.93 | 19535 |
| 450 | 4800 | 1608.802 | 842.161 | -4.55 | +0.79 | 11100 |
| 450 | 6400 | 1608.744 | 842.181 | -4.61 | +0.81 | 14546 |
| 650 | 1600 | 1608.025 | 841.935 | -4.93 | +0.51 | 7060 |
| 650 | 2000 | 1608.058 | 841.945 | -4.90 | +0.52 | 8941 |

(P0 centres, from the P0 dataset `qc/diagnostic-*.json`: 400 (1612.68, 841.39), 450 (1613.35, 841.37),
550 (1612.84, 841.13), 650 (1612.96, 841.43), 750 (1612.93, 841.75).)

Two properties make this a hardware shift rather than a method artefact. Within a band the centroid is
**exposure-invariant to 0.06 px** even where the two exposures differ by 50 % (550 and 450 nm) or the P0
reference exposure differs by 4-16x (400 nm at 400 ms against P0's 102.4 ms, 550 at 800 us against P0's
100 us) - an exposure-dependent bias would not stay constant while the exposure changes by that much.
And the shift is the **same for all five bands**, from 400 to 750 nm: mean (-4.57, +0.69) px, spread
1.20 px in x and 0.46 px in y. A rigid translation of the whole spot is what a mechanical re-seat
produces; a change of dispersion would move the bands by different amounts and would also move the
spectral peaks.

The measured centre was then used as the annulus/capture origin in `p0b_check.py`, with P0's seed kept as
a sensitivity run. **No verdict depends on the choice**:

| quantity | measured centre (1608.41, 842.07) | P0 seed (1613, 841) |
|---|---|---|
| 6.2 ISO signal ratio | 14.418 | 14.483 |
| 6.3 bracketed residual (DN) | 0.02366 | 0.02366 |
| 6.3b null, 400 nm row parity (DN/px) | +0.00849 | +0.00821 |
| 6.5 400 nm channel totals (DN) | +97/+59/+151/+54 | +95/+61/+149/+57 |
| 6.5 750 nm channel totals (DN) | +118/+38/+119/+39 | +119/+42/+122/+43 |

6.3 is unchanged because it is a whole-frame level and does not use the centre; the rest move by at most
3 DN, far inside the sector errors. The correction is therefore recorded rather than argued about, and
the primary JSON carries the measured centre.

This matters beyond bookkeeping: the centroid is the coordinate origin for any ROI, annulus or model
input taken from P0b, and **P0's 1613 is a P0-session fact, not a P0b fact**. Any later comparison that
pairs P0 and P0b pixels must apply the offset instead of assuming a shared frame.

## 12. Which QC scripts ran for P0b, and which did not apply

`summary.py`, `reference_qc.py`, `center_check_p0b.py`, `p0b_check.py` (two centres),
`within_batch.py` and `finalize_p0b.py` were run on the P0b archive. `reference_qc.py` re-confirms the
plan-matched incident spectra: local peaks 398, 448, 551, 649 and 750 nm against nominal 400, 450, 550,
650 and 750, all within 2 nm.

`diagnostics.py` and `qc_roi.py` were **not** used for P0b. They are P0-era band diagnostics: `crop_stats`
hard-codes a six-frame cube and its bootstrap assumes six frames per batch, and both scripts use plan 6
as the second dark anchor, which in P0b is 650 nm, not a dark. Adapting them would either silently
subsample the 60-frame weak-band batches to their first six frames or require rewriting the estimator, and
P0's own outputs are already archived in the P0 dataset `qc/`. Their P0b information is carried by
purpose-built equivalents instead: per-band centroid (`center_check_p0b.py`), incident spectrum
(`reference_qc.py`), and per-channel core/annulus SNR, outer-wing totals and the dark-vs-dark null
(`p0b_check.py`).

`finalize_p0b.py` collects these into the dataset `qc/` directory, deliberately by whitelist rather than
by glob, because the ops directory is shared with P0 and a glob would copy P0's derived files into the
P0b record and mislabel them. The bracketing assertion still runs: every plan starts after the opening
dark and ends before the closing dark.
