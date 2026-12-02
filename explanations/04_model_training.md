# Phase 4: Model training

## Goal
Choose and train the classifier (lab task 10) and explain what it uses.

## What we did and why
- **Prediction target**: per cycle, normal (0) or abnormal (1); abnormal is the positive class. The
  ground truth is the operator label (phase 1).
- **Input**: the 20 vibration features of phase 3. No IDs, timestamps, labels or settings.
- **Model**: `RandomForestClassifier` with the scikit-learn defaults (100 trees, no depth limit, √20 ≈ 4
  features tried per split) and `random_state=42` for repeatable results. Reasons:
  - works with few examples and features on very different scales, without scaling;
  - finds thresholds and combinations of features by itself;
  - reports which features it uses;
  - suggested by the lab guide (5.10).
- **No tuning, no scaling, no augmentation**: with 195 cycles, tuned settings would mostly fit noise.
- Trained on all 195 usable cycles; importance = mean decrease of the Gini impurity
  (`figures/04_feature_importance.png`, `results/04_feature_importance.csv`).

## Results
- Accuracy on the training cycles: 1.00. This is no quality measure: every tree grows until its leaves
  are pure. Phase 5 measures the performance on unseen cycles.
- Most used features: `spin_438_dom_freq` 0.13, `wash_438_std` 0.10, `wash_438_ptp` 0.09,
  `wash_438_rms` 0.07, `wash_620_std` 0.07.
- By group: drum sensor 438 65 %, sensor 620 35 %; Wash 54 %, Spin 46 %.
- The energy features matter more in the forest than alone (phase 3), because a tree can use two
  thresholds: unbalance raises the energy, a drum that does not move lowers it.

## Limits
- Impurity importance comes from the training data and is shared among similar features (`rms`, `std`,
  `ptp`); it shows what the model uses, not what causes a fault.
- The model only says normal or abnormal, not which fault.
- Defaults may not be optimal, but averaging 100 trees already limits overfitting.

## Likely exam questions
1. **Why a Random Forest?** Few cycles, features on different scales, non-linear thresholds, and it shows
   which features it uses. k-Means is unsupervised and would ignore our labels; an SVM would need scaling
   and gives no feature importance.
2. **How does it decide?** Each of the 100 trees is grown on a bootstrap sample of the cycles and asks a
   sequence of threshold questions, choosing from 4 random features at every split. The forest takes the
   majority vote; the share of trees that vote abnormal is the predicted probability.
3. **The training accuracy is 100 %. Is the model perfect?** No. The trees have memorised the training
   cycles. Only cross-validation on unseen cycles (phase 5) tells how good it is.
4. **Why no hyperparameter tuning?** With 195 cycles, tuning mainly adapts to noise, and honest tuning
   would need a second, nested cross-validation. The defaults are robust.
5. **What does the importance tell you?** The forest mainly uses the unbalance frequency in the spin and
   the energy and shocks in the wash, measured by the drum sensor. That matches the physics of phase 3.
