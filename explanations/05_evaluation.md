# Phase 5: Evaluation and testing

## Goal
Measure how well the model recognises abnormal cycles it has not seen, compare it with a baseline, and
check that it learns the fault and not something that merely goes along with it (lab task 10).

## What we did and why
- **Ground truth**: the operator labels, recorded during the runs.
- **5-fold stratified cross-validation** over the 195 cycles (shuffled, `random_state=42`). One row is
  one cycle, so a cycle is never in training and test at once; every fold keeps the class ratio. Each
  fold trains a fresh forest on four fifths and predicts the last fifth.
- **Metrics**, positive class = abnormal: accuracy, precision, recall (= TPR), F1 and FPR as mean ± std
  over the folds, and the confusion matrix of all out-of-fold predictions.
- **Baseline**: always "normal" (the majority class).
- **Checks against confounders**: a forest that sees only programme and speed settings; results per
  programme; leave-one-day-out (train on 10 days, test on the 11th; pooled, because single days often
  contain only one class); recall per fault family; a look at every false alarm.

## Results
| Evaluation | Accuracy | Precision | Recall (TPR) | F1 | FPR |
|---|---|---|---|---|---|
| **Random Forest, 5-fold CV** | **0.92 ± 0.03** | **0.89 ± 0.07** | **0.86 ± 0.09** | **0.87 ± 0.05** | **0.05 ± 0.03** |
| Majority baseline | 0.68 ± 0.01 | 0 | 0 | 0 | 0 |
| Settings only | 0.71 ± 0.07 | 0.57 ± 0.16 | 0.48 ± 0.14 | 0.51 ± 0.13 | 0.19 ± 0.11 |
| Random Forest, day held out (pooled) | 0.87 | 0.82 | 0.76 | 0.79 | 0.08 |

- Confusion matrix (5-fold CV): 126 normal correct, 7 false alarms, 9 missed, 53 abnormal found
  (`figures/05_confusion_matrix.png`).
- Short and long programme: accuracy 0.92 and 0.91.
- Recall per fault family, CV / day held out: unbalance 0.95 / 1.00, water inlet 0.90 / 0.80, actuator
  off 0.87 / 0.60, low speed or movement 0.75 / 0.50 (`figures/05_results.png`).
- Abnormal cycles at settings that normal cycles also use are found more often (0.90, 49 cycles) than
  those at unusual settings (0.69, 13 cycles). So the model is not a settings detector.
- 5 of the 7 false alarms are cycles labelled normal whose notes name blocks, cubes or a removed wire
  (44, 199, 202, 203, 205). Without them the FPR is 0.016.

## Limits
- Only 62 abnormal cycles: a test fold holds 12–13 of them, so recall varies by ± 0.09.
- Day effect: on a new day the model is weaker (recall 0.76 instead of 0.86), especially for actuator
  and speed faults. The day-held-out numbers are the more honest estimate for new recordings.
- The groups labelled the same condition differently (4 blocks normal or abnormal); this limits every
  measured number.

## Likely exam questions
1. **How did you evaluate?** 5-fold stratified cross-validation by cycle: every cycle is predicted once,
   by a forest that never saw it. Metrics as mean ± std over the folds, next to a majority baseline.
2. **Is 92 % accuracy good?** Always saying "normal" already gives 68 %. Better measures here are recall
   0.86 (abnormal cycles found) at FPR 0.05 (false alarms), and F1 0.87.
3. **How do you know the model does not just learn the settings or the day?** Settings alone give only
   accuracy 0.71. With whole days held out the model still reaches 0.87 / recall 0.76, lower but far
   above the baseline, so part of it is day-specific, most of it is not.
4. **Which faults does it miss?** Mostly actuator faults and low speed / movement, especially on a new
   day: few examples, and their effects depend on the speed. Unbalance is found almost always.
5. **Why are most false alarms not really errors?** Their own notes say there were blocks, cubes or a
   removed wire in the machine. Physically the model is right; the label convention of that group differs.
