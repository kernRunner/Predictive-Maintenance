# Phase 3: Feature engineering

## Goal
Describe every cycle by a few numbers, find the ones that separate normal from abnormal cycles, and
explain them physically (lab task 9).

## What we did and why
- **Phases Wash and Spin**: both programmes have them, and the drum moves in both. Fill and drain mostly
  show water and the pump.
- **Vibration strength** = length of the vibration vector without the static offset. It does not depend
  on how a sensor was mounted, which changed between days.
- **Five statistics per phase and sensor**: `rms` (energy), `std` (fluctuation), `ptp` (strongest shock),
  `kurtosis` (peakiness) and `dom_freq` (frequency with the most energy, ≥ 1 Hz). The spectrum is the
  sum of the x, y and z spectra, averaged over the gap-free pieces (Welch, 2.56 s windows, 0.4 Hz
  resolution), because the gateway gaps break the signal.
- 2 phases × 2 sensors × 5 statistics = **20 features** for 195 cycles, no missing values
  (`data/processed/features.parquet`).
- **Ranking** by the ROC AUC of each feature alone. It only explains the data: the model gets all 20
  features, so no selection step can leak test information.
- Plots: `figures/03_feature_boxplots.png` (like fig. 5.7), `03_top_features_scatter.png` (like fig. 5.8),
  `03_features_by_fault.png`.

## Results
| Rank | Feature | AUC | Physics |
|---|---|---|---|
| 1 | `spin_438_dom_freq` | 0.12 (lower) | unbalance: the rotation frequency (≈ 12 Hz at 75 % spin speed) dominates instead of 40–95 Hz |
| 2 | `wash_438_kurtosis` | 0.82 | tumbling blocks hit the drum: short shocks |
| 3 | `wash_438_ptp` | 0.72 | the same shocks: higher peaks |
| 4 | `wash_620_kurtosis` | 0.72 | the same shocks, weaker at the second sensor |
| 5 | `spin_620_dom_freq` | 0.29 (lower) | rotation frequency also at the second sensor |

- Energy features separate less (AUC 0.59–0.68): unbalance raises the energy, a drum that does not move
  lowers it, so the abnormal class spreads to both sides.
- The unbalance signature (spin dominated by < 20 Hz) appears in 34 abnormal and 5 normal cycles. Four of
  these normal cycles had blocks or cubes in the drum (44, 202, 203, 205), the fifth cloth (204).
- **Label check**: cycle 12 ("MRright_only") vibrates in the wash only under clockwise commands
  (0.32 g vs. 0.015 g counter-clockwise), cycle 88 ("no_wash_movement") hardly moves (0.04 g vs. 0.8 g
  in normal cycles). Both reviewed labels are confirmed; cycle 45 stays excluded.

## Limits
- The dominant frequency also depends on the spin speed setting, so it is partly a confounder (checked in
  phase 5).
- One number per phase hides the time course, e.g. an unbalance that builds up during the spin.
- No feature compares clockwise with counter-clockwise movement, so actuator faults show only indirectly.

## Likely exam questions
1. **Why Wash and Spin?** They exist in every programme and the drum moves in them, so the features are
   comparable between short and long cycles.
2. **Why the vector length and not single axes?** The sensors were mounted differently on different days;
   the length of the vector does not depend on the orientation.
3. **Why is the dominant frequency so strong?** An off-centre mass creates a centrifugal force that turns
   with the drum and shakes the tub once per revolution. This force grows with the square of the speed,
   so in the spin the rotation frequency becomes the strongest component.
4. **What does kurtosis measure here?** How peaky the signal is. Single impacts of tumbling blocks give
   heavy tails (high kurtosis); a steady vibration gives a low one.
5. **Did you select features before training?** Only to explain them. The model gets all 20 features;
   selecting on all data before cross-validation would leak information from the test folds.
