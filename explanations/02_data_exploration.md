# Phase 2: Data exploration

## Goal
Look at the data before modelling (lab tasks 6, 7 and 8): can normal and abnormal cycles be told apart
by eye, do PLC and vibration fit together, are the phases plausible, and what else goes along with the
label that a model could learn instead of the fault?

## What we did and why
- **Raw vibration** of four short cycles with equal settings (wash and spin 75 %, both sensors on the
  drum): two normal, two with plastic blocks in the drum (`figures/02_raw_vibration.png`). Equal
  settings, so that only the label differs.
- **PLC bits and vibration** of one long cycle on one time axis (`figures/02_plc_and_vibration.png`,
  like fig. 5.3), and the drum vibration coloured by phase (`figures/02_phases.png`, like fig. 5.6).
- **Confounders**: the label against programme, cycle duration, sensor position, recording day and
  speed setting (`figures/02_confounders.png`). The speed comes from the PLC (`analogIn0`; 2 × value =
  speed in %, equal to the note within 5 % in 99 % of the cycles), so it does not depend on the notes.
- **Fault families** from the notes (`pmcm.fault_type`), because "abnormal" is not one fault.

## Results
- **By eye:** with blocks in the drum, sensor 438 shows larger impacts in the wash (up to ±8 g instead
  of ±4–6 g) and a 2–3 times stronger, growing vibration in the spin. Visible, but not clear-cut:
  normal cycles also have single peaks. So we need numbers per phase (phase 3).
- **Merge and phases fit:** every burst starts and ends with a motor command; the phase borders fall
  where the signal changes; Wash, Drain and Spin last 60 s, 30 s and 20 s.
- **What goes along with the label** (195 usable cycles, 32 % abnormal):

| Factor | Abnormal share | Meaning |
|---|---|---|
| Programme long / short | 29 % / 34 % | weak |
| Cycle duration | same median for both labels in each programme | none |
| Sensor 620 on housing / on drum | 50–56 % / 26 % | changed only between days |
| Recording day | one day 100 %, two days (77 normal cycles) 0 % | **strong** |
| Speed setting | 13 of 62 abnormal cycles use a setting no normal cycle uses | partly the fault itself |

- **Fault families** of the 62 abnormal cycles: unbalance 26, actuator off 15, water inlet 10, low speed 8,
  not described 3. A payload counts before a speed setting (4 cycles had blocks *and* a low speed).
  The 8 "low speed" cycles differ from normal runs only by their speed setting, which lab task 4 calls
  normal operating variability (checked in phase 5).
- **Questionable labels:** 7 cycles are labelled normal although their note names a fault (44, 66, 67,
  199, 202, 203, 205: blocks or cubes, water inlet 75 %, wire removed). One group treated 4 blocks as
  normal load, the others as an anomaly. We keep the operator labels and check in phase 5 how the model
  classifies these cycles.

## Limits
- The plots show single examples; the statistics over all cycles follow in phase 3.
- The day effect is built into the data and cannot be removed; we can only measure it (phase 5 holds
  out whole days).

## Likely exam questions
1. **Can you see the anomaly by eye?** Partly: unbalance gives larger wash impacts and a stronger spin on
   the drum sensor, but single normal cycles have peaks too. That is why we use features and a model.
2. **Is your ground truth reliable?** It is based on recorded observations: the operators wrote it during
   the run. But groups used different definitions (4 blocks normal vs. abnormal), and 7 notes contradict
   their label. We keep the labels and report these cases.
3. **What is a confounder here, and how do you deal with it?** The recording day: some days have only one
   class, so a model could learn the day. We validate with whole days held out (phase 5).
4. **Why compare cycles with the same settings?** Speed and programme change the vibration by themselves;
   with equal settings, a difference can only come from the fault.
5. **Why is "abnormal" hard for one model?** It mixes faults with opposite effects: unbalance adds
   vibration, low speed and missing motor directions remove it.
