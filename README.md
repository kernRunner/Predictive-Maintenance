# Predictive Maintenance: washing-machine anomaly detection (PMCM01)

Team project in the Master course "Predictive Maintenance and Condition Monitoring" at Hof University.
We classify the wash cycles of a lab washing machine as **normal** or **abnormal** from PLC states and
vibration data, and explain how and why. Principle: simple, explainable methods.

## Pipeline

| Phase | Notebook | What it does |
|---|---|---|
| 1a | `01_data_export_jupyterhub.ipynb` | Runs only in the university JupyterHub: finds cycles, matches operator labels, exports one file per cycle as a ZIP |
| 1c | `01_data_preparation.ipynb` | Unpacks PLC bits, removes gateway offsets, corrects the 4.5 s time delay, merges PLC and vibration, segments phases, checks plausibility |
| 2 | `02_data_exploration.ipynb` | Raw vibration, PLC + vibration plots, phases, confounder table |
| 3 | `03_feature_engineering.ipynb` | Statistics per cycle, phase (Wash, Spin) and sensor; scale-free model features; physics per fault family |
| 4 | `04_model_training.ipynb` | Seven models compared, k-Means clustering without labels, Random Forest and feature importance |
| 5 | `05_evaluation.ipynb` | Repeated cross-validation by cycle, ROC, baseline, confounder checks, unseen fault families, task-4 label check |

Shared code is in `pmcm.py`. Every phase has a one-page explanation in `explanations/`.
Figures are in `figures/`, metrics in `results/`.

## Setup

Python 3.13 (3.11 or newer should work). On Windows PowerShell:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

On macOS or Linux use `.venv/bin/python` instead of `.venv\Scripts\python`.
Open the notebooks with the `.venv` kernel (`.venv\Scripts\jupyter lab`, VS Code or PyCharm).

## Data

The lab InfluxDB is reachable only from the lab network or the university JupyterHub, not from our laptops.

1. Upload `01_data_export_jupyterhub.ipynb` to JupyterHub and run it. It asks for the InfluxDB token at runtime.
2. Download the ZIP it creates and unzip it into `data/raw/`.
3. Run the local notebooks `01_data_preparation` to `05_evaluation` in order.

`data/` and `docs/` are not part of the repository: the repository is public, and the lab data and the course
material stay private. Never commit a token.

## Results

**Data:** 195 usable cycles with operator labels recorded during the runs: 133 normal, 62 abnormal
(unbalance 26, actuator off 15, water inlet 10, low speed 8, not described 3).

**Model:** Random Forest (scikit-learn defaults, `random_state=42`) on 20 scale-free vibration features
from Wash and Spin of both sensors: kurtosis, dominant frequency, crest factor, std / RMS, spin/wash RMS
ratio and clockwise/counter-clockwise asymmetry. Chosen from seven models; an SVM is on par.

**Performance** (5-fold stratified cross-validation by cycle, repeated with 10 shuffles, mean ± std over
the 50 test folds, abnormal = positive):

| Model | Accuracy | Precision | Recall (TPR) | F1 | FPR | AUC |
|---|---|---|---|---|---|---|
| Random Forest | 0.92 ± 0.04 | 0.89 ± 0.09 | 0.85 ± 0.09 | 0.87 ± 0.07 | 0.05 ± 0.04 | 0.96 ± 0.03 |
| Majority baseline | 0.68 ± 0.01 | 0 | 0 | 0 | 0 | 0.50 |
| Settings only (programme, speeds) | 0.74 ± 0.06 | 0.61 ± 0.12 | 0.56 ± 0.15 | 0.57 ± 0.10 | 0.18 ± 0.09 | 0.81 ± 0.07 |

With whole recording days held out: accuracy 0.91, recall 0.84, FPR 0.05 (pooled; with absolute
vibration levels as features 0.87 / 0.76 / 0.08).

**Findings:**
- Three data problems had to be fixed first: sign-extended 16-bit PLC words, gateway blocks without
  gravity (5.5 %), and vibration timestamps 4.5 s behind the PLC.
- The sensor mounting changed between days, so absolute vibration levels mix fault and mounting. The
  model uses shapes, frequencies and ratios instead.
- The strongest feature is physical: with an unbalance, the drum rotation frequency (≈ 12 Hz at 75 %
  spin speed) dominates the spin vibration.
- Known fault families are found almost always (unbalance 0.96, actuator off 1.00). A family never seen in
  training is often missed (actuator 0.33); an Isolation Forest trained on normal cycles finds 0.93 of it.
- Without labels, k-Means finds a normal, an unbalance and an actuator group.
- Ground truth: the definition of an anomaly in lab task 4 changes 5 operator labels and cannot judge 11
  cycles; 12 of the 17 errors lie in these 16 cycles. With the task-4 labels the forest reaches accuracy
  0.98 (sensitivity analysis).

Details and likely exam questions per phase: `explanations/`. Every decision and the lab-guide page,
data finding or own choice it rests on: `explanations/decisions.md`. Slides:
`presentation/PMCM01_presentation.pptx` (outline in `explanations/06_presentation.md`).
