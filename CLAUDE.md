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
  - Task 5 (p. 14): connect to InfluxDB, list the operator observations.
  - Task 6 (p. 15): plot raw vibration of 3–4 cycles; can normal and anomalous runs be told apart by eye?
  - Task 7 (p. 15): clean, align and merge PLC and vibration data (5.2); combined plots (fig. 5.2, 5.3).
  - Task 8 (p. 15): segment into cycles and phases (5.4.2); plot them (fig. 5.6); check plausibility.
  - Task 9 (p. 16): statistical and frequency features per cycle and phase (5.5); box/scatter plots
    normal vs anomalous (fig. 5.7, 5.8); select the most discriminative features, justify them physically.
  - Task 10 (p. 16): classifier (e.g. Random Forest, SVM, k-Means) trained on operator ground truth
    (4.4, 5.6); cross-validation across all cycles; accuracy, confusion matrix, TPR, FPR; discuss results.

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
- Strong day confounding: 2026-11-16 only abnormal, 2026-11-23 and 2026-11-25 only normal. Speed
  settings partly define the fault ("low speed / movement"). 7 normal-labelled cycles name a fault in
  their note (44, 66, 67, 199, 202, 203, 205); labels kept, reported in phase 5.
- Random Forest (20 vibration features, defaults): 5-fold CV accuracy 0.92 ± 0.03, recall 0.86 ± 0.09,
  FPR 0.05 ± 0.03, F1 0.87 ± 0.05; baseline 0.68; settings only 0.71; days held out 0.87 / recall 0.76.

## Analysis rules
- Labels are `normal` and `abnormal` in our code (the database spells it `anormal`).
- One row per physical cycle. Split and cross-validate by cycle, never by sample.
- No augmentation: about 100 real cycles are enough, and copies would leak across folds.
- Features from phases that exist in every programme (at least Wash and Spin), per sensor.
- Positive class = abnormal. Report accuracy, precision, recall (= TPR), F1, FPR and the confusion
  matrix as mean ± std over folds, next to a majority-class baseline.
- Confounders: programme (short/long), wash and spin speed, sensor placement, cycle duration. Check
  whether the label depends on them and show that the model does not just learn them.
- "anormal" mixes several induced faults (unbalance weights, actuator failures such as
  `MRright_only_Anomaly`, `no_wash_movement`).
- Keep IDs, timestamps and labels out of the feature matrix.
- Bugs in the lab listings: the segmentation (p. 54, 58–59) writes `PrewashPhase`, `WashPhase`,
  `FinalisationPhase`; B.5–B.7 expect `prewashPhase`, `washPhase`, `FinalizationPhase`.
  B.11 (p. 108–109) queries `waMaData` and `vibrationData` instead of `WaMa` and `tail`.

## Repo conventions
- The GitHub repo is public. `docs/` and `data/` are gitignored. Never commit course material,
  exported data or tokens. Notebooks are committed with outputs (plots, metrics), but no raw-data dumps.
- Work on branch `pipeline`; one commit per phase, message `Phase N: <name>`. Never push unless asked.
- Structure: numbered notebooks in the repo root (`01_…` to `05_…`), shared functions in `pmcm.py`,
  explanation files in `explanations/`, figures in `figures/`, metrics in `results/`.
- Code comments in English on the important parts: why, not what.
- One explanation file per phase in `explanations/`, in English, at most one page: goal, what we did
  and why, results with numbers and figures, limits, 3–5 likely exam questions with short answers.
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
- [ ] Phase 6 Presentation summary
