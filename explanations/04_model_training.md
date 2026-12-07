# Phase 4: Model choice and training

## Goal
Choose the model for lab task 10 (a classifier on the operator labels or a clustering), train it, and
explain what it uses.

## What we did and why
- **Prediction target**: per cycle, normal (0) or abnormal (1); abnormal is the positive class.
- **Input**: the 20 scale-free features of phase 3. No IDs, timestamps, labels or settings.
- **Candidates with default settings, same evaluation** (5-fold CV repeated with 10 shuffles, and whole
  recording days held out): Random Forest, gradient boosting, a decision tree of depth 3, logistic
  regression, SVM (RBF), k-NN, an Isolation Forest that learns only normal cycles (`pmcm.NoveltyDetector`),
  and the majority baseline. No tuning, so every model gets the same chance and no nested CV is needed.
- **Clustering** (the unsupervised option of task 10): k-Means, k = 3 (normal and the two kinds of
  anomaly named in task 4), on standardised features; the labels are only used afterwards.
- **Final model**: `RandomForestClassifier` with defaults and `random_state=42`, trained on all 195
  cycles; importance = mean decrease of the Gini impurity (`figures/04_feature_importance.png`).

## Results
| Model | Accuracy | Recall | FPR | F1 | AUC | New day: accuracy |
|---|---|---|---|---|---|---|
| **Random Forest** | **0.92** | **0.85** | **0.05** | **0.87** | **0.96** | **0.91** |
| SVM (RBF) | 0.92 | 0.89 | 0.07 | 0.87 | 0.95 | 0.90 |
| Gradient boosting | 0.89 | 0.79 | 0.07 | 0.82 | 0.95 | 0.87 |
| k-NN | 0.88 | 0.73 | 0.05 | 0.79 | 0.93 | 0.86 |
| Decision tree (depth 3) | 0.86 | 0.79 | 0.11 | 0.78 | 0.87 | 0.85 |
| Logistic regression | 0.86 | 0.73 | 0.07 | 0.77 | 0.91 | 0.85 |
| Isolation Forest (normal only) | 0.85 | 0.63 | 0.05 | 0.71 | 0.95 | 0.85 |
| Majority baseline | 0.68 | 0 | 0 | 0 | 0.50 | 0.68 |

- Random Forest and SVM are on par; the SVM finds a few more faults at more false alarms, also on new
  days (with threshold 0.4 the forest reaches the same point). The forest needs no scaling, ignores extreme
  values (kurtosis from about −1 to over 1,600) and shows which features it uses. Chosen: **Random Forest**.
- **k-Means without labels** finds three groups that match the notes: normal, unbalance, actuator. The
  payload cycles labelled normal (44, 202, 203, 205) land in the unbalance group, cycle 199 (wire removed)
  in the actuator group, all 8 low-speed cycles in the normal group; 3 normal cycles without a named fault
  (96, 118, 129) also in the unbalance group. Agreement with the label (adjusted Rand index) 0.54, with the
  recording day 0.19.
- Training accuracy 1.00: no quality measure, the trees memorise their training cycles.
- Most used features: `wash_438_variation` 0.17, `spin_438_dom_freq` 0.13, `spin_wash_620_ratio` 0.09,
  `wash_438_kurtosis` 0.09. Sensor 438 57 %, sensor 620 43 %; wash 51 %, spin 36 %, spin/wash ratios 13 %.
  The ratio is weak alone (AUC 0.44) but two-sided: normal cycles lie in a narrow band, blocks lower it
  (more wash energy), a slow wash raises it; a tree uses both sides.

## Limits
- The clustering is not cross-validated and depends on k and the algorithm (agglomerative clustering
  separates only the actuator group); it checks the features, it is not our model.
- Impurity importance comes from the training cycles and is shared among similar features.
- The model says normal or abnormal, not which fault.

## Likely exam questions
1. **Why a Random Forest?** We compared seven models with their defaults under the same cross-validation.
   The forest is as good as the best alternative (SVM); it needs no scaling, is insensitive to extreme
   values and shows which features it uses.
2. **Why not clustering, which task 10 also allows?** We tried it: k-Means finds the unbalance and actuator
   groups without labels, but its groups get a meaning only through the labels, it depends on k, and it
   finds fewer faults. It confirms that the features carry the faults.
3. **How does the forest decide?** 100 trees, each grown on a bootstrap sample, ask threshold questions
   on 4 random features per split; the share of trees voting abnormal is the probability.
4. **Why no tuning?** With 195 cycles tuning mainly fits noise, and honest tuning needs a nested
   cross-validation. The defaults already match the best alternative.
5. **What does the model use?** Mostly sensor 438: how unsteady and peaky the wash vibration is (impacts
   of loose blocks) and the rotation frequency in the spin (unbalance); then the spin/wash ratio of 620.
