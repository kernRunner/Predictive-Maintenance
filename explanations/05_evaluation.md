# Phase 5: Evaluation and testing

## Goal
Measure how well the model recognises abnormal cycles it has not seen, compare it with a baseline, check
that it learns the fault and not something that goes along with it, and check the ground truth (task 10).

## What we did and why
- **Ground truth**: the operator labels, recorded during the runs. Section 4 compares them with the
  definition of an anomaly in lab task 4.
- **5-fold stratified cross-validation, repeated with 10 shuffles**: one row is one cycle, so a cycle is
  never in training and test at once. Ten shuffles, because one can be lucky by a few cycles.
- **Metrics**, abnormal = positive: accuracy, precision, recall (= TPR), F1, FPR and AUC as mean ± std
  over the 50 test folds; confusion matrix and ROC curve of one shuffle.
- **Checks**: majority baseline; a forest on the settings only; results per programme; whole recording
  days held out (with the old absolute features for comparison); recall per fault family, also for a
  family removed from training; the Isolation Forest of phase 4 for unknown faults.

## Results
| Evaluation | Accuracy | Precision | Recall (TPR) | F1 | FPR |
|---|---|---|---|---|---|
| **Random Forest, 10 × 5-fold CV** | **0.92 ± 0.04** | **0.89 ± 0.09** | **0.85 ± 0.09** | **0.87 ± 0.07** | **0.05 ± 0.04** |
| Majority baseline | 0.68 ± 0.01 | 0 | 0 | 0 | 0 |
| Settings only (programme, speeds) | 0.74 ± 0.06 | 0.61 ± 0.12 | 0.56 ± 0.15 | 0.57 ± 0.10 | 0.18 ± 0.09 |
| Random Forest, day held out (pooled) | 0.91 | 0.88 | 0.84 | 0.86 | 0.05 |
| Absolute features, day held out | 0.87 | 0.82 | 0.76 | 0.79 | 0.08 |

- AUC 0.96 (settings only 0.81). Confusion matrix (one shuffle): 126 normal correct, 7 false alarms,
  10 missed, 52 found (`figures/05_confusion_matrix.png`). Threshold 0.4 instead of 0.5: recall 0.90 at
  FPR 0.07 (`05_roc.png`). We keep 0.5: a threshold chosen on the test predictions would flatter the result.
- Long and short programme: accuracy 0.93 and 0.89.
- On a new day the scale-free features keep their quality; the absolute features fail exactly on the days
  with an unusual sensor mounting (27 and 29 October, 16 November).
- Recall per fault family (CV / new day / family never seen in training / Isolation Forest): unbalance
  0.96 / 1.00 / 0.69 / 0.65; actuator off 1.00 / 1.00 / 0.33 / 0.93; water inlet 0.80 / 0.90 / 0.70 /
  0.50; low speed 0.38 / 0.12 / 0.00 / 0.25 (`figures/05_results.png`).
- **Task-4 labels** (payload or removed wire = abnormal; 5 cycles relabelled, 11 left out: 8 low speed,
  3 without a named fault): accuracy 0.98 ± 0.02, recall 0.96, FPR 0.01; new day 0.98 / 0.96 / 0.01.
  12 of the 17 errors of one shuffle are among these 16 cycles.

## Limits
- Only 62 abnormal cycles: a test fold holds 12–13 of them, so recall varies by ± 0.09.
- The forest recognises fault types it was shown; a new type is often missed (actuator never seen: 0.33).
- The task-4 rule was written after seeing the errors, and leaving out cycles the forest mostly misses
  raises the numbers by itself. The groups' written logs, which could settle the 16 cycles, are not
  available; for 5 of them the vibration shows the fault named in the note (`03` §4, `04` §2).

## Likely exam questions
1. **How did you evaluate?** 5-fold stratified cross-validation by cycle, repeated with 10 shuffles:
   every cycle is predicted by forests that never saw it. Mean ± std over 50 folds, next to a baseline.
2. **Is 92 % accuracy good?** "Always normal" gives 68 %. Better measures: recall 0.85 at FPR 0.05, F1
   0.87, AUC 0.96. A lower threshold trades false alarms for found faults (0.4: recall 0.90, FPR 0.07).
3. **Does the model learn the settings or the day?** Settings alone give F1 0.57 against 0.87. With whole
   days held out it keeps accuracy 0.91 and recall 0.84; the earlier absolute features dropped to
   0.87 / 0.76 on days with a different sensor mounting.
4. **Can it find a fault it has never seen?** Only partly: without actuator examples it finds 33 % of
   them. An Isolation Forest trained on normal cycles finds 93 %, so it is a useful second alarm.
5. **Is your ground truth right?** It is recorded, but not consistent: 5 cycles with blocks or a removed
   wire are labelled normal, 8 "anomalies" are only low speed settings, which task 4 calls normal
   variability. 12 of 17 errors lie in the 16 cycles that conflict with task 4 or cannot be checked;
   under the task-4 definition the forest reaches 0.98 (a sensitivity analysis, not an independent test).
