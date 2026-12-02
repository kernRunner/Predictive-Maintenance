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
| 3 | `03_feature_engineering.ipynb` | Features per cycle, phase (Wash, Spin) and sensor |
| 4 | `04_model_training.ipynb` | Random Forest and feature importance |
| 5 | `05_evaluation.ipynb` | Cross-validation by cycle, baseline, confounder checks |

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
(unbalance 22, actuator off 15, low speed / movement 12, water inlet 10, not described 3).

**Model:** Random Forest (scikit-learn defaults, `random_state=42`) on 20 vibration features (RMS, std,
peak-to-peak, kurtosis, dominant frequency in Wash and Spin, both sensors).

**Performance** (5-fold stratified cross-validation by cycle, mean ± std over the folds, abnormal = positive):

| Model | Accuracy | Precision | Recall (TPR) | F1 | FPR |
|---|---|---|---|---|---|
| Random Forest | 0.92 ± 0.03 | 0.89 ± 0.07 | 0.86 ± 0.09 | 0.87 ± 0.05 | 0.05 ± 0.03 |
| Majority baseline | 0.68 ± 0.01 | 0 | 0 | 0 | 0 |
| Settings only (programme, speeds) | 0.71 ± 0.07 | 0.57 ± 0.16 | 0.48 ± 0.14 | 0.51 ± 0.13 | 0.19 ± 0.11 |

With whole recording days held out: accuracy 0.87, recall 0.76, FPR 0.08 (pooled).

**Findings:**
- Three data problems had to be fixed first: sign-extended 16-bit PLC words, gateway blocks without
  gravity (5.5 %), and vibration timestamps 4.5 s behind the PLC.
- The strongest feature is physical: with an unbalance, the drum rotation frequency (≈ 12 Hz at 75 %
  spin speed) dominates the spin vibration.
- Unbalance is found almost always (recall 0.95); actuator and speed faults are harder, especially on a
  new recording day.
- 5 of the 7 false alarms are cycles labelled normal whose notes name blocks, cubes or a removed wire.

Details and likely exam questions per phase: `explanations/`. Presentation outline:
`explanations/06_presentation.md`.
