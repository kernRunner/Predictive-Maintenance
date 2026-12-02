# Phase 1: Data preparation

## Goal
Clean cycles on one common time axis, split into phases and labelled by the operators, so that
features can be computed per cycle and phase (lab tasks 5, 7 and 8).

## What we did and why
- **Export in JupyterHub** (`01_data_export_jupyterhub.ipynb`): a cycle runs from door lock on to door
  lock off (bit 11). An operator note belongs to the cycle that was running when it was written; the
  latest note wins. Only cycles with a note are exported (196 of 215), one file per cycle.
- **Ground truth** is the operator's field `machine_cycle` (normal / anormal), recorded during the run.
  The team's review of three contradicting cycles stays: 12 → abnormal, 45 → excluded, 88 → abnormal.
- **PLC cleaning**: `outputWord0 & 0xFFFF`, because the database stores the 16-bit word sign-extended;
  then the bits are unpacked.
- **Time alignment**: the vibration follows the motor, pump and spin commands 4–5 s too late
  (`figures/01_time_alignment.png`). A motor reacts within a fraction of a second, so this is a delay
  in the data path. Per cycle we cross-correlate the vibration level of the drum sensor (438) with the
  motor bit and shift all vibration timestamps by the median delay. Without this, 4.4 of the 20 spin
  seconds would contain drain data.
- **Segmentation** from the output bits only (lab 5.4.2): Fill = inlet bit, Drain = pump without
  motor, Spin = pump with motor; Prewash, Wash and Finalisation by their order. The anchors are the
  pump blocks, not the inlets as in listing 5.5.3, because some faulty cycles have no inlet command.
- **Merge** with `merge_asof` (backward, 2 s tolerance): every vibration sample gets the last PLC
  state before it, never a future one.
- **Usable cycle**: has a label, has Wash and Spin, and both sensors deliver at least 80 % of the
  expected samples in both phases (the features come from these phases).

## Results
| Check | Result |
|---|---|
| Delay vibration behind PLC | 4.4 s median, middle half of the cycles 4.3–4.7 s, day medians 4.3–4.8 s |
| Phases vs. PLC step counter `stepNr` (not used for segmenting) | 100 % of the phase rows on the expected step |
| Phase durations | Wash 60 s, Drain 30 s, Spin 20 s in every cycle; Fill varies with the water flow |
| Programme from the PLC vs. note | 103 short, 93 long; the note disagrees once (cycle 60), 6 notes name none |
| Data coverage | about 95 % of the samples per phase (gateway gaps); worst cycle 90 % in Wash/Spin |
| **Usable cycles** | **195: 133 normal, 62 abnormal** (long programme 92, short 103) |

The first preparation notebook excluded cycle 29 for low coverage of the whole cycle (70 % / 73 %).
Its gaps lie outside Wash and Spin (96 %), so we keep it.

## Limits
- One global delay; per cycle it varies by about ±0.2 s, i.e. 1 % of the 20 s spin window.
- The ground truth exists only where operators wrote a note: 19 cycles without a note and notes
  written after a cycle had ended are not used.
- "abnormal" mixes different induced faults, and the classes are unbalanced (about 2 : 1).
- After the shift, the last seconds of the Finalisation phase are missing (export window). We do not use it.

## Likely exam questions
1. **Why `& 0xFFFF`?** The PLC sends 16-bit words; InfluxDB stores them as signed 64-bit numbers, so
   a word with bit 15 (motor clockwise) set turns negative. The mask restores the 16 original bits.
2. **How did you find the time offset, and is it physical?** The drum vibration starts 4.4 s after the
   motor command in almost every cycle, across all recording days. Mechanics would react in well under
   a second, so it is a data delay. We estimated it by cross-correlation and shifted the vibration.
3. **How do you know your phases are right?** We compared them with the PLC's own step counter, which
   the segmentation does not use: 100 % agreement. And the timed phases last exactly as long as the
   program says (Wash 60 s, Drain 30 s, Spin 20 s).
4. **Why `merge_asof` backward with a tolerance?** A vibration sample can only belong to a PLC state that
   was already set. The 2 s tolerance (four PLC readings) stops an old state from filling a data gap.
5. **Which cycles did you drop?** Only cycle 45 (contradicting notes, no clear label). All 195 labelled
   cycles have Wash and Spin with at least 90 % of the samples.
