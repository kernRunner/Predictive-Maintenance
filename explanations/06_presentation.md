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
Deck: `presentation/PMCM01_presentation.pptx` (English, speaker notes with timing on every slide).

| # | Time | Message | Visual |
|---|---|---|---|
| 1 | 0:10 | Title: 195 cycles, 20 physics-based features, 85 % of the faults found at 5 % false alarms | key figures |
| 2 | 0:35 | Q1: one verdict per cycle; why no fault-type model | cycles per fault family |
| 3 | 0:35 | Q2: 10 × 5-fold CV by cycle, the metrics of task 10, checks against shortcuts | evaluation flow |
| 4 | 0:40 | Q2: ground truth recorded, but 16 labels conflict with task 4; the vibration agrees with the notes | conflicting cycles |
| 5 | 0:30 | Q3: three data problems fixed first | `figures/01_time_alignment.png` |
| 6 | 0:45 | Q3: scale-free features with physics | `figures/03_features_by_fault.png` |
| 7 | 0:35 | Q3: Random Forest chosen from seven models; k-Means check | F1 per model |
| 8 | 0:50 | Q4: metrics, baseline, settings only, new day, where the errors lie | `figures/05_confusion_matrix.png` |
| 9 | 0:25 | Limits and next steps | – |
| 10–13 | backup | Recall per fault family, all models, task-4 labels, decisions vs. lab guide (`decisions.md`) | charts, tables |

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
One recording form for all groups (fault type from a list, settings as fields) and one labelling
convention; fixed sensor mounting (then absolute levels become usable); more cycles per fault family, then a
multi-class model; in operation, the forest for known faults plus the Isolation Forest for new ones.
