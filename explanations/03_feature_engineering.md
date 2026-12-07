# Phase 3: Feature engineering

## Goal
Describe every cycle by a few numbers, find the ones that separate normal from abnormal cycles, and
explain them physically (lab task 9).

## What we did and why
- **Phases Wash and Spin**: both programmes have them, and the drum moves in both.
- **Vibration strength** = length of the vibration vector without the static offset, so the direction in
  which a sensor was mounted does not matter.
- **Five statistics per phase and sensor**: `rms` (energy), `std` (fluctuation), `ptp` (strongest shock),
  `kurtosis` (peakiness), `dom_freq` (frequency with the most energy, ≥ 1 Hz; sum of the x, y, z Welch
  spectra over the gap-free pieces). In the wash also the energy per motor direction (PLC bits 14, 15).
- **The mounting changed between days**: the spin energy of sensor 620 relative to 438 is 0.2–0.7 on most
  days and 2.0 on 16 November, the day with only abnormal cycles. Absolute levels (`rms`, `std`, `ptp`)
  therefore also measure how firmly and where a sensor sat that day.
- **20 model features that do not change with the mounting**: `kurtosis`, `dom_freq`, `crest` = ptp / rms,
  `variation` = std / rms (each for 2 phases × 2 sensors), `spin_wash_ratio` = spin rms / wash rms, and
  `direction_asym` = |ln(wash rms clockwise / wash rms counter-clockwise)| (each per sensor).
  `data/processed/features.parquet`, no missing values.
- **Ranking** by the ROC AUC of each feature alone, only to explain the data: the model gets all 20.
- Plots: `figures/03_feature_boxplots.png` and `03_top_features_scatter.png` (the summary box and scatter
  plots of task 9.2), `03_features_by_fault.png`.

## Results
| Rank | Feature | AUC | Physics |
|---|---|---|---|
| 1 | `spin_438_dom_freq` | 0.12 (lower) | unbalance: the rotation frequency (≈ 12 Hz at 75 % spin speed) dominates instead of 40–95 Hz |
| 2 | `wash_438_variation` | 0.83 | tumbling blocks hit the drum: the vibration becomes unsteady |
| 3 | `wash_438_kurtosis` | 0.82 | the same impacts: short, peaky shocks |
| 4 | `wash_620_variation` | 0.79 | the same impacts at the second sensor |
| 5 | `wash_620_kurtosis` | 0.72 | the same, weaker |

- `wash_438_direction_asym` has an AUC of only 0.58 over all abnormal cycles, but it separates the
  actuator faults completely: median about 4 (the RMS in one direction is about 50 times that in the
  other) against 0.15 for normal cycles.
- The unbalance signature (spin dominated by < 20 Hz) appears in 34 abnormal and 5 normal cycles. Four of
  these normal cycles had blocks or cubes in the drum (44, 202, 203, 205), the fifth cloth (204).
- **Label check**: cycle 12 ("MRright_only") vibrates in the wash only under clockwise commands (0.32 g
  vs. 0.015 g counter-clockwise); cycle 88 ("no_wash_movement") hardly moves (0.04 g vs. 0.6–0.8 g), because
  its wash speed is set to 30 %. Both reviewed labels match the notes; cycle 45 stays excluded.

## Limits
- The dominant frequency also depends on the spin speed setting (checked in phase 5).
- One number per phase hides the time course, e.g. an unbalance that builds up during the spin.
- Ratios miss a fault that makes the whole vibration weaker or stronger by the same factor. With fixed
  sensors, absolute levels would be useful again.

## Likely exam questions
1. **Why ratios and not the vibration energy?** The sensors were mounted differently on different days:
   sensor 620 saw 0.2–0.7 times the spin energy of 438 on most days, but 2 times on 16 November, the
   all-abnormal day. An energy feature mixes fault and mounting; a ratio of two levels of the same sensor
   cancels the mounting out.
2. **Why is the dominant frequency so strong?** An off-centre mass creates a centrifugal force that turns
   with the drum and shakes the tub once per revolution. It grows with the square of the speed, so in the
   spin the rotation frequency becomes the strongest component.
3. **How do you see an actuator fault?** With one motor phase disconnected the drum turns in one direction
   only. The PLC still commands both directions, so the energy under clockwise and counter-clockwise
   commands differs strongly: `direction_asym`.
4. **What do kurtosis and variation measure?** How peaky and how unsteady the signal is. Single impacts of
   tumbling blocks give heavy tails and fluctuation; a steady vibration gives low values.
5. **Did you select features before training?** Only to explain them. The model gets all 20 features;
   selecting on all data before cross-validation would leak information from the test folds.
