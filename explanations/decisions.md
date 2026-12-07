# Decisions and what they rest on

Every analysis decision of the project and its basis: the lab guide *PmCm01* v0.9 (printed page
numbers; the PDF is course material and stays out of this repository), our data (notebook and section),
or our own judgement where the guide says nothing. Use it to answer "why did you do it this way?".

**Basis:** **Guide** = the guide asks for it · **Option** = the guide offers it as one of several choices ·
**Data** = forced by what we found in the data · **Own** = our choice, the guide is silent ·
**Differs** = we deliberately do it differently from the guide (reason given).

## 1 · Data access and preparation (tasks 5 and 7)

| Decision | Basis | Source and reason |
|---|---|---|
| Export once inside the university JupyterHub, one file per cycle; analyse locally | Guide + Own | The database is reachable only from the lab or the JupyterHub (p. 12). One file per cycle keeps the JupyterHub memory low; the guide's deployment sketch also queries cycle by cycle (p. 78). |
| Database token only via `getpass`, never in a file | Guide | Tokens must never be hard-coded (p. 33, footnote 1); our repository is public. |
| PLC words masked to 16 bit (`& 0xFFFF`) | Guide | The words arrive sign-extended (5.2.1, p. 36). |
| Each 960-sample gateway block of the vibration has its mean removed | Data | 5.5 % of the blocks arrive without gravity (`01` §1). The guide does not mention it (5.2, p. 35–41); its feature listing keeps gravity in the magnitude (B.6, p. 96), so levels would jump with these blocks and the spectrum peak would sit at 0 Hz. Cost: frequencies below about 0.2 Hz are lost. |
| Vibration shifted by 4.5 s onto the PLC clock before merging | Data | The guide assumes synchronised clocks (clock care: p. 26, footnote 1) and merges with a 2 s backward tolerance (5.2.2, p. 36–37). Our vibration lags the PLC by 4.5 s (median, middle half 4.3–4.7 s, `01` §2), more than that tolerance (`figures/01_time_alignment.png`). |
| Merge: each vibration sample gets the last PLC state | Guide | `merge_asof`, backward (p. 37). |

## 2 · Cycles, phases and labels (tasks 4, 5, 8 and 10)

| Decision | Basis | Source and reason |
|---|---|---|
| A cycle is the time the door-lock bit 11 is set; only complete cycles (both edges) | Guide | Door-lock bit 11, cycles split at gaps over 5 s (5.4.2–5.4.3, p. 46–47); a complete cycle has both edges (p. 78). 215 complete cycles. |
| Phases from the PLC output bits; Prewash and Wash by their order | Guide | Phase list p. 54, drain split p. 55. Our code takes the last pump block before Spin as the main drain, while the listing anchors on the first inlet: some cycles have no inlet command at all (`pmcm.py`). Check: 100 % of the phase rows lie on the expected PLC step `stepNr` (`01` §4, task 8.4). |
| One set of phase names in our own code (`Fill`, `Wash`, `Drain`, `Spin`, …) | Differs | The guide's listings disagree: the segmentation writes `PrewashPhase`, `WashPhase`, `FinalisationPhase` (p. 58–59), listings B.5–B.7 expect `prewashPhase`, `washPhase`, `FinalizationPhase` (p. 93, 97, 98), so those phases would end up empty and filled with 0. B.11 also queries `waMaData`/`vibrationData` (p. 109) instead of `WaMa`/`tail` (p. 30). |
| Ground truth = the operator field `machine_cycle`; a note belongs to the cycle whose span contains it, the latest note wins | Guide | Task 10 (p. 16), note format 4.4 (p. 29), matching rule 5.6 (p. 62–64). 27 of 235 notes match no complete cycle; task 4.3 asks to submit the note while the cycle runs (p. 14). |
| Teammate's label review: cycles 12 and 88 abnormal, 45 excluded | Data | Contradicting notes in one cycle. The vibration confirms 12 (drum turns one way only) and 88 (no wash movement); 45 cannot be settled (`03` §5). Differs from "latest note wins" only for 45. |
| Cycles without a usable label are left out: 195 of 215 used | Own | A supervised model and its scores need a label. Task 10.2 asks for cross-validation across all available cycles: all 195 labelled ones are in it. |
| Target: normal vs. abnormal; fault families only for reporting | Option | Task 10 allows normal vs. anomalous or several classes (p. 16); free-text notes can be parsed into categories (p. 60, footnote 10). With 3–26 cycles per family a multi-class model is not reliable. Order of the families: actuator off, water inlet, unbalance, low speed; most water-inlet cycles also had blocks in the drum (`03` §4). |
| The labels as recorded stay the main ground truth | Guide | Task 10 (p. 16); the professor's question 2 asks whether the ground truth rests on recorded observations. |
| Task-4 labels only as a sensitivity analysis: 5 relabelled, 11 left out | Own, built on task 4 | Task 4.1 (p. 14): normal runs vary wash speed, spin speed and programme on purpose; task 4.2: anomalies are unbalance payloads or actuator failures. So the 8 "low speed" anomalies are settings, and 5 normal-labelled cycles with blocks or a removed wire are anomalies (`05` §4). The guide never discusses correcting labels. |
| The groups' written logs are not used | Differs | Task 4.4 asks the groups to keep logs for validation (p. 14), and p. 45 uses them to test hypotheses. They are not available to us. Instead we check conflicting labels against physical signatures (`03` §4, `04` §2). Stated as a limitation. |

## 3 · Features (task 9)

| Decision | Basis | Source and reason |
|---|---|---|
| Features only from Wash and Spin, per sensor | Differs (partly) | Task 9.1 asks for features per cycle and phase (p. 16); the guide calls phase-wise aggregation the best approach (5.5.1.2.3, p. 53), and its listing aggregates all eight phases (B.6, p. 94–98). We keep the two phases in which the drum moves, where unbalance and actuator faults act. Fill is low-vibration by the guide's own description (p. 53); the prewash phases exist only in the long programme, and the listings fill missing phases with 0 (p. 74, 103, 105, 107), which would encode the programme. |
| Vibration strength = length of the 3-axis vector, without the static offset | Guide | Orientation-invariant vector magnitude (p. 60). |
| Statistics RMS, std, peak-to-peak, kurtosis; dominant frequency from a Welch spectrum (x + y + z, ≥ 1 Hz) | Guide (choice open) | Task 9.1 (p. 16); aggregation functions in Table 5.1 (p. 51–52), power spectral density p. 51. The listing uses a single FFT (B.6); Welch averages several windows. |
| The model gets only scale-free features (shape, frequency, ratios of the same sensor); absolute levels only for comparison | Data | Sensor 620 can be moved (p. 28), and the mounting changed between days: spin RMS 620/438 is 0.17–0.73 on most days but 1.96 on 16 Nov, the day with only abnormal cycles (`03` §1). Absolute levels would teach the day. The guide's own examples use absolute RMS (p. 45, 60) and do not mention the mounting. |
| Features ranked by single-feature ROC AUC and explained physically; the model gets all 20 | Option / Differs (partly) | Task 9.2–9.3 (p. 16): assess selectivity, select the most discriminative combinations, justify them physically. We rank and justify (`03` §3–4). The guide offers histograms, fold-change, effect size and LASSO (5.8, p. 67–70) and forest importances (p. 76). We do not cut the feature set: selecting and evaluating on the same data inflates the score (p. 76, footnote 15), and 20 features for 195 cycles is not the "few samples, many features" problem of p. 68. |
| Summary plots: box plots per feature and a scatter of the top two | Guide | Task 9.2 asks for summary scatter or box plots (p. 16). The guide's figures 5.7 and 5.8 themselves show a phase overlay and histograms (p. 61, 69). |
| IDs, timestamps, labels, settings and durations are not features | Guide + Own | IDs and timestamps (p. 73, footnote 14) and durations (p. 73: otherwise the model just separates the programmes) as in the guide; settings and sensor placement too, so the model sees only the vibration. |

## 4 · Model (task 10)

| Decision | Basis | Source and reason |
|---|---|---|
| Supervised Random Forest on the operator labels (scikit-learn defaults, 100 trees) | Option | Task 10 and 10.1 name supervised learning on the operator labels, with Random Forest, SVM and k-Means as examples (p. 16). The guide picks a Random Forest because it works without tuning or scaling (p. 74–75). |
| Seven models compared with default settings; no tuning | Own | Same evaluation for all (`04` §1). Honest tuning on 195 cycles would need nested cross-validation. |
| No data augmentation | Guide | Augment only if necessary (task 10, p. 16; 5.7, p. 64–67); validate on real data (p. 67, footnote 11); noisy copies look falsely separable (p. 70, footnote 12) and would leak across folds. |
| k-Means with k = 3 as an unsupervised check | Option | Task 10.1 names k-Means (p. 16). The guide's own example is agglomerative clustering, with the number of groups chosen from gaps or from the expected machine states (5.10.1, p. 71–73). We expect three: normal, unbalance, actuator. At a coarse cut the guide's example separates only the short and long programmes (p. 73). |
| Isolation Forest trained on normal cycles, for fault types never seen | Own | The guide names anomaly detection as an alternative to clustering (p. 71). We use it only as a check for unseen faults (`05` §3). |

## 5 · Evaluation (task 10)

| Decision | Basis | Source and reason |
|---|---|---|
| 5-fold cross-validation by cycle, stratified, repeated with 10 shuffles | Guide + Own | Task 10.2: cross-validation across all cycles (p. 16); the guide's example uses 3-fold and notes that real code must split (p. 74). Stratification and repeats are ours: a test fold holds only 12–13 abnormal cycles. |
| Whole recording days held out | Data | 16 Nov has only abnormal cycles, 23 and 25 Nov only normal ones (`02` §4). The guide does not mention grouped cross-validation. |
| Metrics: accuracy, confusion matrix, TPR, FPR, plus precision, F1, AUC and a majority baseline | Guide + Own | Task 10.3 asks for the first four (p. 16). The extras show the trade-off between found faults and false alarms, and what "good" means. |
| Settings-only model as a confounder check | Own | Programme and speeds vary on purpose (task 4.1, p. 14); the guide's clustering example ends up separating programmes (p. 73). |

## 6 · Lab tasks 4–10: where each is answered

| Task (p.) | Asks for | Where |
|---|---|---|
| 4 (p. 14) | Normal runs with varied settings, induced anomalies, notes during the run, written logs | Done by the lab groups; logs not available (section 2) |
| 5 (p. 14) | List measurements and fields, connect from Jupyter, print all operator observations | `01_data_export_jupyterhub.ipynb` §1–3 |
| 6 (p. 15) | Raw vibration of 3–4 cycles; can normal and abnormal be told apart by eye? | `02` §1 |
| 7 (p. 15) | PLC for the same intervals, clean and align (5.2), merge, combined plots (fig. 5.2, 5.3) | `01` §1–3, `02` §2 (fig. 5.3 style) |
| 8 (p. 15) | Segment cycles and phases, plot them (fig. 5.6), check plausibility | `01` §3–4, `02` §3 |
| 9 (p. 16) | Features per cycle and phase, selectivity with scatter/box plots, physically justified selection | `03` §1–4 |
| 10 (p. 16) | Classifier or clustering, cross-validation over all cycles, accuracy, confusion matrix, TPR, FPR, discussion | `04`, `05`, `explanations/04`–`05` |

## 7 · Where we differ from the guide or leave something out

- **Task 9.1:** features for Wash and Spin only, not for every phase (section 3).
- **Task 9.3:** the selected features are explained, but the model keeps all 20 (section 3).
- **Task 7.4:** no river plot like fig. 5.2 (p. 42); only the time-series style of fig. 5.3.
- **Task 4.4:** no written logs to validate the labels (section 2).
- Not part of the tasks and not done: PCA (5.9, p. 70–71), deployment (5.11, p. 76–82).
