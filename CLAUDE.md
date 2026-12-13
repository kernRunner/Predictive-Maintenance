# PMCM01 · Washing-machine anomaly detection

Team project in the Master course "Predictive Maintenance and Condition Monitoring" (HS Hof).
Goal: classify wash cycles as normal or abnormal from PLC and vibration data, and explain how and why.
Principle: as little as possible, as much as necessary. Prefer simple, explainable methods.

## What the professor expects (verified 2026-12-02)
- Q&A sessions from 2026-12-15 in room A009. Each team gives a ~5-minute presentation on:
  1. Prediction goal: what does the model predict (normal / abnormal, or more)?
  2. Evaluation: how is the model evaluated? Is the ground truth based on recorded observations?
  3. Model: which model is used?
  4. Performance: accuracy, F1, ...
- Afterwards the professor asks each student individually about the team's results and code.
  Every teammate must be able to explain every phase: code comments and explanation files serve this.
- Lab instructions `docs/PmCm01.pdf` (v0.9), chapter 2, tasks for the data work (p. 14–16):
  - Task 4 (p. 14): normal runs vary wash speed, spin speed and programme on purpose; anomalies are
    unbalance payloads (weights in the drum) or actuator failures (e.g. a disconnected motor phase);
    groups keep written logs for validation.
  - Task 5 (p. 14): connect to InfluxDB, list the operator observations.
  - Task 6 (p. 15): plot raw vibration of 3–4 cycles; can normal and anomalous runs be told apart by eye?
  - Task 7 (p. 15): clean, align and merge PLC and vibration data (5.2); combined plots (fig. 5.2, 5.3).
  - Task 8 (p. 15): segment into cycles and phases (5.4.2); plot them (fig. 5.6); check plausibility.
  - Task 9 (p. 16): statistical and frequency features per cycle and phase (5.5); box/scatter plots
    normal vs anomalous (fig. 5.7, 5.8); select the most discriminative features, justify them physically.
  - Task 10 (p. 16): either a supervised classifier on the operator ground truth (4.4, 5.6) or
    unsupervised clustering (examples: Random Forest, SVM, k-Means); augmentation only if necessary;
    cross-validation across all cycles; accuracy, confusion matrix, TPR, FPR; discuss results. The
    guide's own example (5.10) clusters first and then trains a Random Forest on the cluster IDs.

## PDF pointers (`docs/PmCm01.pdf`; printed page = PDF page)
Read only the pages you need.
- 4.4 operator notes p. 29 · 4.5 InfluxDB p. 30 · 5.1.2 queries p. 32–34 · 5.2 preparation p. 35–40
- 5.3 exploration plots p. 41–43 · 5.4 cycles p. 43–50 · 5.5 features and phases p. 50–60
- 5.6 merging observations p. 60–64 · 5.7 augmentation p. 64–67 · 5.8 feature selection p. 67–70
- 5.10 clustering and Random Forest p. 71–76
- Listings: B.3 time-series plot p. 90 · B.5 phase plot p. 93 · B.6 phase aggregation p. 94 ·
  B.7 fig. 5.7 p. 98 · B.8 fig. 5.8 p. 103

## Data access (important)
- InfluxDB `http://labplenk.hof-university.de:8086`, org `mein-zuhause`, bucket `wama-daten`.
- Reachable only from the lab network or https://jupyterhub.ki-awz.iisys.de (p. 12), not from our
  laptops. Never try to query it locally.
- Workflow: a self-contained export notebook runs in JupyterHub; the user downloads its ZIP into
  `data/raw/`; everything else runs locally on those files.
- Export one file per cycle to keep JupyterHub memory low. Parquet if `pyarrow` is available, else `.csv.gz`.
- Token only via `getpass` at runtime. Never write it into code, notebooks, outputs or files.

## Data model
| Measurement | Content | Rate |
|---|---|---|
| `WaMa` | PLC state; `outputWord0` is a 16-bit word, normalise with `& 0xFFFF` | 2 Hz |
| `tail` | acceleration `xAxis_438` … `zAxis_620` (sensors 438 and 620) | 200 Hz |
| `cycle_description` | operator notes: `machine_cycle` (`normal`/`anormal`), `note`, `sensor_438`, `sensor_620` | ≤ 1 per cycle |

- `outputWord0` bits: 11 door lock = cycle active · 15 motor clockwise · 14 motor counter-clockwise ·
  13 drain pump · 10 main water inlet · 8 prewash inlet. Output bits are commands, not feedback.
- Phases (p. 54): PrewashFill (bit 8), Prewash, PrewashDrain, Fill (bit 10), Wash, Drain
  (bit 13 AND NOT 15), Spin (bit 13 AND 15), Finalisation. Wash and Prewash are defined by order
  (between fill and drain). Fill, Wash, Drain and Spin occur in every programme; prewash phases only
  in the long one.
- `note` should hold the lines `WashSpeed: 45%`, `SpinSpeed: 100%`, `Programme: Short`, `Anomaly: …`
  (p. 29). Groups did not always follow it: parse robustly and allow missing values.
- Sensor 438 sits on the drum, 620 on the housing by default; placement changed between runs.
- All timestamps are UTC.

## State (export of 2026-12-02, `01_data_preparation.ipynb`)
- 215 complete cycles; 235 operator notes (208 matched, 27 unmatched); the 196 cycles with a note are exported.
- Review kept: cycle 12 → abnormal, 45 → excluded, 88 → abnormal.
- 5.5 % of the gateway blocks (960 samples) arrive without gravity; notebook 01 subtracts every block's
  mean. Vibration timestamps lag the PLC by 4.5 s (median, middle half 4.3–4.7 s); notebook 01 shifts
  them before merging. Merged files in `data/processed/merged/` are offset-free and on the PLC clock.
- 195 usable cycles: 133 normal, 62 abnormal (long programme 92, short 103). Cycle 29 stays: its gaps
  lie outside Wash and Spin.
- Strong day confounding: 2026-11-16 only abnormal, 2026-11-23 and 2026-11-25 only normal. The sensor
  mounting changed between days (spin RMS 620/438: 0.17–0.73, but 1.96 on 2026-11-16), so absolute
  levels mix fault and mounting. Speed settings partly define the fault ("low speed").
- Fault families of the 62 abnormal cycles: unbalance 26, actuator off 15, water inlet 10, low speed 8,
  not described 3. 7 normal-labelled cycles name a fault in their note (44, 66, 67, 199, 202, 203, 205);
  operator labels kept. Task 4 relabels 5 (44, 199, 202, 203, 205) and cannot judge 11 (8 low speed,
  3 without a named fault).
- Random Forest (20 scale-free features, defaults), 10 × 5-fold CV: accuracy 0.92 ± 0.04, precision
  0.89 ± 0.09, recall 0.85 ± 0.09, F1 0.87 ± 0.07, FPR 0.05 ± 0.04, AUC 0.96 ± 0.03; baseline 0.68;
  settings only 0.74 (F1 0.57); days held out 0.91 / recall 0.84 / FPR 0.05 (absolute features 0.87 /
  0.76 / 0.08). SVM on par, other models weaker. Never-seen actuator faults: forest 0.33, Isolation Forest
  (normal only) 0.93. k-Means (k = 3) finds normal, unbalance and actuator groups (ARI 0.54). Task-4
  labels: 0.98; 12 of the 17 errors of one shuffle lie in the 16 conflicting cycles.
- `main` holds a teammate's separate runnable demo (commit 6da4a2a, 2026-12-11), built on `init`, not on
  `pipeline`. It drops the review of cycles 12 and 88 (193 cycles instead of 195). It is not merged into
  `pipeline`; `explanations/feedback_main_branch.md` lists the differences and the merge steps (resolve in
  favour of `pipeline`).

## Analysis rules
- Labels are `normal` and `abnormal` in our code (the database spells it `anormal`).
- One row per physical cycle. Split and cross-validate by cycle, never by sample.
- No augmentation: 195 real cycles are enough, and copies would leak across folds.
- Features from Wash and Spin, per sensor: the phases in which the drum moves, present in every
  programme (why not the other phases: `explanations/decisions.md`). Model
  features are scale-free (shape, frequency, ratios of two levels of the same sensor), because the sensor
  mounting changed between days; absolute levels (`pmcm.ABSOLUTE_FEATURES`) only for comparison.
- Positive class = abnormal. Report accuracy, precision, recall (= TPR), F1, FPR and AUC as mean ± std
  over 10 × 5 folds (`pmcm.repeated_cv`), the confusion matrix of one shuffle, next to a majority-class
  baseline.
- Main results use the operator labels. The task-4 labels (`pmcm.task_label`) are a sensitivity analysis.
- Confounders: programme (short/long), wash and spin speed, sensor placement, cycle duration. Check
  whether the label depends on them and show that the model does not just learn them.
- "anormal" mixes several induced faults (unbalance weights, actuator failures such as
  `MRright_only_Anomaly`, water inlet, low speed settings). `pmcm.fault_type` checks actuator off, water
  inlet, unbalance, low speed in this order (a payload counts before a speed setting).
- Keep IDs, timestamps and labels out of the feature matrix.
- Bugs in the lab listings: the segmentation (p. 54, 58–59) writes `PrewashPhase`, `WashPhase`,
  `FinalisationPhase`; B.5–B.7 expect `prewashPhase`, `washPhase`, `FinalizationPhase`.
  B.11 (p. 108–109) queries `waMaData` and `vibrationData` instead of `WaMa` and `tail`.

## Repo conventions
- The GitHub repo is public. `docs/` and `data/` are gitignored. Never commit course material,
  exported data or tokens. Notebooks are committed with outputs (plots, metrics), but no raw-data dumps.
- Work on branch `pipeline`; one commit per phase, message `Phase N: <name>`. Never push unless asked.
- Structure: numbered notebooks in the repo root (`01_…` to `05_…`), shared functions in `pmcm.py`,
  explanation files in `explanations/`, figures in `figures/`, metrics in `results/`, the slide deck in
  `presentation/`.
- Code comments in English on the important parts: why, not what.
- One explanation file per phase in `explanations/`, in English, at most one page: goal, what we did
  and why, results with numbers and figures, limits, 3–5 likely exam questions with short answers.
  `explanations/decisions.md` ties every decision to its source (lab-guide page, our data, own choice).
- The teammate's `PMCM01_Data_Preparation.ipynb` may be refactored, merged or deleted. Keep its
  label-review decisions unless the data contradicts them.
- Local stack: Python 3 in `.venv`, pandas, numpy, scipy, scikit-learn, matplotlib, pyarrow, jupyter.

## Work packages (tick when committed)
- [x] Phase 0 Setup
- [x] Phase 1 Data preparation (export notebook → user runs it in JupyterHub → local preparation)
- [x] Phase 2 Data exploration
- [x] Phase 3 Feature engineering
- [x] Phase 4 Model training
- [x] Phase 5 Evaluation and testing
- [x] Phase 6 Presentation summary
- [x] Phase 7 Improvements (task-4 labels, scale-free features, model comparison, clustering)
- [x] Phase 8 Presentation deck and decision sources (`presentation/`, `explanations/decisions.md`)
- [x] Phase 9 Feedback on the teammate's demo commit on `main` (`explanations/feedback_main_branch.md`)
