# Phase 6: Presentation summary (about 5 minutes)

## The four questions

**1. Prediction goal.** For every wash cycle: *normal* or *abnormal* (abnormal = positive class). We do
not predict the fault type: "abnormal" mixes four induced fault families (unbalance 22, actuator off 15,
low speed / movement 12, water inlet 10, not described 3), too few cycles per family for a reliable
multi-class model. Instead we report how many cycles of each family the model finds.

**2. Evaluation and ground truth.** The ground truth is based on recorded observations: the operators'
`machine_cycle` field, written during each run. After the team's review of three contradicting cycles,
195 cycles are usable (133 normal, 62 abnormal). Evaluation: 5-fold stratified cross-validation by
cycle, metrics as mean ± std over the folds, next to a majority baseline. Checks: a model on the
settings only, results per programme, and whole recording days held out. Weak points: the groups
labelled the same condition differently (4 blocks normal or abnormal), and some days hold only one class.

**3. Model.** Random Forest (scikit-learn defaults, `random_state=42`) on 20 vibration features: RMS,
std, peak-to-peak, kurtosis and dominant frequency of the vibration strength in Wash and Spin for both
sensors. Before that: 16-bit masking of the PLC words, removal of the gateway offsets, a 4.5 s time
correction, and phases from the PLC bits (100 % agreement with the PLC step counter).

**4. Performance** (5-fold CV, mean ± std):

| Accuracy | Precision | Recall (TPR) | F1 | FPR |
|---|---|---|---|---|
| 0.92 ± 0.03 | 0.89 ± 0.07 | 0.86 ± 0.09 | 0.87 ± 0.05 | 0.05 ± 0.03 |

Baseline "always normal" 0.68 accuracy; settings only 0.71; whole days held out 0.87 accuracy and
0.76 recall. Confusion matrix: 126 normal correct, 7 false alarms, 9 missed, 53 abnormal found.

## Slides
| # | Time | Message | Figure |
|---|---|---|---|
| 1 | 0:40 | Machine, two sensors, PLC; goal normal/abnormal per cycle; 195 labelled cycles | `figures/02_plc_and_vibration.png` |
| 2 | 1:00 | Three data fixes: 16-bit words, gateway blocks without gravity, vibration 4.5 s late; phases verified | `figures/01_time_alignment.png` |
| 3 | 1:00 | Features with physics: unbalance shakes at the rotation frequency (≈ 12 Hz), loose blocks cause shocks | `figures/03_top_features_scatter.png` |
| 4 | 0:30 | Random Forest: why, and what it uses (spin frequency, wash energy and shocks, drum sensor) | `figures/04_feature_importance.png` |
| 5 | 1:10 | Performance vs. baseline; confusion matrix; day held out; found per fault family | `figures/05_confusion_matrix.png`, `figures/05_results.png` |
| 6 | 0:40 | Ground truth and limits: label conventions, day effect, questionable labels; next steps | `figures/02_confounders.png` |

## Key sentences
- "Most of what looks like a fault in the raw data is first a data problem: we fixed three of them before
  computing a single feature."
- "The strongest feature is physics: an off-centre mass shakes the tub once per revolution."
- "The model is not reading the settings: settings alone give 71 %, the vibration gives 92 %."
- "On a new recording day the model is weaker (recall 0.76), mainly for actuator and speed faults."
- "Five of seven false alarms had blocks or a removed wire in the machine according to their own notes."

## Next steps (if asked)
More abnormal cycles per fault family and one labelling convention for all groups; a feature that
compares clockwise and counter-clockwise movement for actuator faults; then a multi-class model.
