# Phase 6: Presentation summary (about 5 minutes)

## The four questions

**1. Prediction goal.** For every wash cycle: *normal* or *abnormal* (abnormal = positive class). We do
not predict the fault type: "abnormal" mixes several induced fault families (unbalance 26, actuator off
15, water inlet 10, low speed 8, not described 3), too few cycles per family for a reliable multi-class
model. Instead we report how many cycles of each family the model finds.

**2. Evaluation and ground truth.** The ground truth is based on recorded observations: the operators'
`machine_cycle` field, written during each run; 195 usable cycles (133 normal, 62 abnormal). Evaluation:
5-fold stratified cross-validation by cycle, repeated with 10 shuffles (mean ± std over 50 test folds),
next to a majority baseline. Checks: settings only, per programme, whole recording days held out, fault
families never seen in training. The labels themselves we checked against the definition of lab task 4:
it changes 5 labels and cannot judge 11 cycles (sensitivity analysis).

**3. Model.** Random Forest (scikit-learn defaults, `random_state=42`) on 20 scale-free vibration features
from Wash and Spin of both sensors: kurtosis, dominant frequency, crest factor, std / RMS, the spin/wash
RMS ratio and the clockwise/counter-clockwise asymmetry. Scale-free, because the sensor mounting changed
between days. Chosen from seven models (SVM on par). Without labels, k-Means finds the same normal,
unbalance and actuator groups. Before that: 16-bit PLC words, gateway offsets removed, 4.5 s time
correction, phases from the PLC bits (100 % agreement with the PLC step counter).

**4. Performance** (10 × 5-fold CV, mean ± std):

| Accuracy | Precision | Recall (TPR) | F1 | FPR | AUC |
|---|---|---|---|---|---|
| 0.92 ± 0.04 | 0.89 ± 0.09 | 0.85 ± 0.09 | 0.87 ± 0.07 | 0.05 ± 0.04 | 0.96 ± 0.03 |

Baseline "always normal" 0.68; settings only 0.74 (F1 0.57); whole days held out 0.91 / recall 0.84 /
FPR 0.05. Confusion matrix (one shuffle): 126 normal correct, 7 false alarms, 10 missed, 52 found.

## Slides
| # | Time | Message | Figure |
|---|---|---|---|
| 1 | 0:40 | Machine, two sensors, PLC; goal normal/abnormal per cycle; 195 labelled cycles | `figures/02_plc_and_vibration.png` |
| 2 | 0:50 | Three data fixes: 16-bit words, gateway blocks without gravity, vibration 4.5 s late; phases verified | `figures/01_time_alignment.png` |
| 3 | 1:00 | Features with physics, scale-free because the mounting changed: rotation frequency (unbalance), shocks (blocks), direction asymmetry (actuator) | `figures/03_features_by_fault.png` |
| 4 | 0:40 | Seven models compared, Random Forest ≈ SVM; k-Means without labels finds the same fault groups | `figures/04_feature_importance.png` |
| 5 | 1:10 | Performance vs. baseline, ROC, new days, per fault family; unseen faults → Isolation Forest | `figures/05_roc.png`, `figures/05_results.png` |
| 6 | 0:40 | Ground truth: 16 cycles conflict with task 4, 12 of 17 errors among them; limits, next steps | `figures/05_confusion_matrix.png` |

## Key sentences
- "Most of what looks like a fault in the raw data is first a data problem: we fixed three of them before
  computing a single feature."
- "The sensors were mounted differently on different days, so the model sees shapes, frequencies and
  ratios, not absolute levels."
- "The strongest feature is physics: an off-centre mass shakes the tub once per revolution."
- "Not the settings, not the day: settings alone give F1 0.57, and on a day it has never seen the model
  keeps 0.91 accuracy."
- "The forest finds the faults it was shown; for a new kind of fault an Isolation Forest trained only on
  normal cycles is the better alarm (actuator never seen: 0.33 against 0.93)."
- "12 of the 17 errors are cycles whose label conflicts with task 4 or cannot be checked."

## Next steps (if asked)
Check the 16 conflicting cycles against the groups' written logs; one labelling convention for all
groups; fixed sensor mounting (then absolute levels become usable); more cycles per fault family, then a
multi-class model; in operation, the forest for known faults plus the Isolation Forest for new ones.
