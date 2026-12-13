# Feedback on commit `6da4a2a` on `main` (runnable demo)

This note is for the teammate who wrote "Add runnable notebooks with synthetic demo data" on 11 December
2026. It explains what does not fit our solution on the branch `pipeline`, what that solution looks like
and why. Section 6 lists what was run to check the findings.

## In short

- **Two branches, two states.** Your commit builds on the first `init` commit, not on `pipeline`.
  `pipeline` holds the complete solution: export, preparation, exploration, features, model, evaluation,
  explanations and slides. Every number on the slides comes from it. `main`, the branch GitHub shows
  first, contains none of it.
- **Your code runs.** Both notebooks run on the demo data. The full-export path also runs when it gets
  our real export converted to your file layout.
- **One change breaks consistency with our results.** The new label rule drops every cycle whose notes
  carry different labels. That removes cycles 12 and 88, although the vibration supports their abnormal
  labels. The data set shrinks to 193 cycles instead of 195, with 60 abnormal instead of 62.
- **Proposal:** merge `pipeline` into `main` and keep one preparation path for the Q&A on Tuesday,
  15 December (section 5). Please read sections 3 and 4 before Tuesday: the professor asks each of us
  about the team's code and results.

## 1 · What works well

- **The idea is right.** Nobody can run `pipeline` without the private export. Your notebooks run
  anywhere.
- **Clean data handling.** `data/sample/` is clearly synthetic: year 2000, sine waves, notes called
  "Synthetic …". The commit contains no token, no real data and no operator notes. You also removed the
  quoted operator notes from the old notebook.
- **A solid exporter.** `export_full_data.py`:
  - asks for the token with `getpass`,
  - resumes after an interruption,
  - reuses our export functions unchanged (`detect_cycles`, `to_long_vibration`, `to_utc`,
    `window_query`),
  - takes a 12 s margin around each vibration window. That is better than our 1 s: after the 4.5 s
    clock shift, our export misses the last seconds of a cycle. We only lose Finalisation there, which
    we do not use.
- **Nothing invented.** Part 2 copies the functions of `pmcm.py` exactly. Its 13 stored reference
  outputs are identical to the outputs of our notebook 01.

## 2 · What does not fit

### 2.1 The label review changes the data set (most important)

- **What changed.** The original notebook kept three documented decisions for the cycles whose notes
  contradict each other: **12 → abnormal, 45 → excluded, 88 → abnormal**. It also had a check that stops
  when the set of conflicting cycles changes. Your version removes both and sets every conflicting cycle
  to "no label".
- **Effect.** Measured with our real export in your layout: 193 usable cycles (133 normal, 60 abnormal)
  instead of 195 (133 normal, 62 abnormal). Cycle 12 is one of the 15 actuator faults, cycle 88 one of
  the 8 low-speed cycles.
- **What the vibration shows** (`03_feature_engineering.ipynb` §5):
  - Cycle 12 vibrates in the wash only under clockwise commands: 0.32 g against 0.015 g
    counter-clockwise. That is the signature of a missing motor direction.
  - Cycle 88 hardly moves: 0.04 g against 0.6–0.8 g, as its note says.
  - Cycle 45 cannot be settled from the data, so it stays excluded.
- **Assessment.** Excluding every conflict is a defensible rule in itself, because it needs no manual
  decision. But the rule changed while nothing else did: the slides, `explanations/` and all metrics rest
  on 195 cycles.
- **Contradiction in demo mode.** Part 2 shows our stored outputs (12 and 88 abnormal, 195 usable) under
  code that produces 193.

### 2.2 `main` does not contain the solution

`main` lacks:
- `pmcm.py`, notebooks 01–05 and the JupyterHub export,
- `results/` and `figures/`,
- `explanations/`, including `decisions.md`, which ties every decision to a lab-guide page,
- the slides.

Its README mentions `pipeline` only for "the original phase preparation notebook". Whoever opens the
repository sees data preparation, not the model and its evaluation.

### 2.3 `.gitignore` on `main` does not protect data and course material

- `data/`, `docs/`, `*.zip`, `.env` and `.venv/` are not ignored. The repository is public, so one
  `git add .` after unzipping an export would publish lab data or the lab guide. `pipeline` ignores all
  of them.
- If `data/sample/` stays, write `data/*` and `!data/sample/`. With `data/`, git never looks inside the
  folder, so the exception would not work.
- `.pmcm-cache/` and `.pmcm-snapshot/` are not used by any code.

### 2.4 The database is not reachable from a laptop

- The README on `main` says to connect to the university network and run `export_full_data.py`. The lab
  guide (p. 12) says the InfluxDB server can be reached only inside the lab or from the JupyterHub.
- That is why `pipeline` exports once inside the JupyterHub (`01_data_export_jupyterhub.ipynb`) and
  analyses the downloaded ZIP locally.
- The script has not run against the database yet. Its output folder `.pmcm-full-data/` uses another file
  layout, which our notebooks do not read.

### 2.5 The feature example contradicts our features

Part 1 §6 computes RMS, standard deviation, peak-to-peak and maximum over the whole cycle, after
subtracting each axis' median. We deliberately do not do that, for three reasons:

- **Absolute levels also measure the mounting.** The sensors were mounted differently on different days.
  The spin RMS of sensor 620 relative to 438 is 0.17–0.73 on most days, but 1.96 on 16 November, the day
  with only abnormal cycles. A model on absolute levels can learn the day instead of the fault. Our 20
  features are scale-free: signal shape, dominant frequency, and ratios of two levels of the same sensor.
- **The whole cycle mixes phases.** Fill, drain and the prewash of the long programme vibrate
  differently, so a whole-cycle value partly encodes the programme. We use Wash and Spin: the drum moves
  in both, and both exist in every programme.
- **A median baseline misses the gateway offsets.** 5.5 % of the 960-sample gateway blocks arrive without
  gravity. With one median per cycle these blocks keep an offset of about 1 g, which inflates RMS,
  peak-to-peak and maximum. `pipeline` removes every block's own mean.

In the Q&A this example would look like a second feature set that contradicts the first.

### 2.6 Two copies of the same code

Part 2 contains a copy of `pmcm.py`, and `PMCM01_Data_Preparation.ipynb` repeats Part 1. A fix in one
copy does not reach the other. `pipeline` deleted the old notebook; its content now lives in the export
notebook and in notebook 01.

### 2.7 Smaller points

- **Label names.** Part 1 and the old notebook use `Good` / `Bad`; everything else uses `normal` /
  `abnormal`. The database spells it `anormal`.
- **Output folder.** Part 2 says it writes to `data/processed/`, but it writes to
  `.pmcm-full-data/processed/`.
- **Self-reading notebook.** The notebook opens its own file to read the stored reference outputs. It
  fails after renaming or when started from another folder.
- **Operator notes in outputs.** With a real export, Part 1 prints operator notes: the observations
  table, the duplicate and unmatched notes, and the coverage exceptions. Outputs of such a run must not be
  committed, because the repository is public.

## 3 · Our solution on `pipeline`, and why

**Flow:**
1. `01_data_export_jupyterhub.ipynb` runs in the JupyterHub. It asks for the token via `getpass` and
   writes one file per cycle into one ZIP.
2. The ZIP is unpacked into `data/raw/`.
3. Locally: `01_data_preparation` → `02_data_exploration` → `03_feature_engineering` →
   `04_model_training` → `05_evaluation`.

Shared functions are in `pmcm.py`, and `explanations/` has one explanation file per phase.
`explanations/decisions.md` names the lab-guide page, data finding or own choice behind every decision.

| Step | What we do | Why |
|---|---|---|
| Cycles | Door-lock bit 11, split at PLC gaps over 5 s: 215 complete cycles | Lab guide 5.4 |
| Ground truth | Operator label of the latest note per cycle; review 12 / 45 / 88 as above: 195 cycles (133 normal, 62 abnormal) | Task 10 asks for the recorded observations |
| PLC words | `outputWord0 & 0xFFFF` | The 16-bit words arrive sign-extended (5.2.1) |
| Offsets | Subtract each gateway block's mean | 5.5 % of the blocks arrive without gravity |
| Clock | Shift the vibration by 4.5 s onto the PLC clock, then `merge_asof` backward | The vibration lags the PLC by 4.5 s (median; middle half 4.3–4.7 s), more than the guide's 2 s tolerance |
| Phases | From the PLC output bits; 100 % of the rows match the PLC step counter | Phase list p. 54; plausibility check of task 8 |
| Features | 20 scale-free features from Wash and Spin, per sensor | The mounting changed between days; Wash and Spin move the drum and exist in both programmes |
| Model | Random Forest, scikit-learn defaults, chosen from seven models | Needs no tuning or scaling and shows what it uses; the SVM is on par |
| Evaluation | 5-fold stratified CV by cycle, repeated 10 times; baseline; settings only; whole days held out; one fault family left out | Task 10; day confounding: 16 Nov only abnormal, 23 and 25 Nov only normal |
| Label check | Task-4 definition of an anomaly, as a sensitivity analysis only | Main results stay on the recorded labels |
| Augmentation | None | 195 real cycles are enough; copies would leak across folds |

## 4 · Numbers to know for Tuesday

Random Forest, 10 × 5-fold CV, abnormal = positive class:

| Metric | Value |
|---|---|
| Accuracy | 0.92 ± 0.04 |
| Precision | 0.89 ± 0.09 |
| Recall | 0.85 ± 0.09 |
| F1 | 0.87 ± 0.07 |
| FPR | 0.05 ± 0.04 |
| AUC | 0.96 ± 0.03 |

Comparisons:
- **Majority baseline.** Always predicting "normal" gives accuracy 0.68.
- **Settings only.** Programme and speeds alone give F1 0.57.
- **Whole recording days held out.** Accuracy 0.91, recall 0.84, FPR 0.05.
- **Unseen fault family.** A family never seen in training is often missed: the forest finds 0.33 of the
  actuator faults. An Isolation Forest trained on normal cycles finds 0.93 of them.
- **Task-4 labels.** The forest reaches 0.98. This is a sensitivity analysis, not an independent test.

Read before Tuesday:
- `explanations/01_…` to `06_presentation.md`: one page each, with likely exam questions,
- `explanations/decisions.md`,
- the deck `presentation/PMCM01_presentation.pptx`.

## 5 · How to bring `main` up to date

Merge `pipeline` into `main`; your commit stays in the history. In this merge `--theirs` means `pipeline`.

```bash
git checkout main
git pull
git merge origin/pipeline        # stops with four conflicts
git checkout --theirs .gitignore README.md requirements.txt
git rm PMCM01_Data_Preparation.ipynb
git rm -r PMCM01_Combined_Data_Preparation.ipynb export_full_data.py data/sample
git add .gitignore README.md requirements.txt
git commit                       # completes the merge
git push
```

The `git rm -r` line removes the demo. That is the recommended choice before Tuesday, because then there
is only one preparation path to explain. To keep the demo instead, skip that line and first fix sections
2.1 and 2.3–2.7. With all lines, `main` ends up identical to `pipeline` (tested in a separate clone).

## 6 · How this was checked

- **Demo run.** Both of your notebooks were executed on the demo data with
  `jupyter nbconvert --execute`: no errors.
- **Full-export run.** A `.pmcm-full-data/` folder in your layout was built from our JupyterHub export
  (196 cycles with a note, 235 notes). The combined notebook then ran in full mode without errors:
  - Part 2 reproduces the 4.5 s delay, the 1,071 of 19,481 gateway blocks without gravity, and the 100 %
    agreement between phases and PLC steps.
  - It ends with 193 usable cycles; the dropped cycles are 12, 45 and 88.
- **Comparisons.**
  - Every function in Part 2 matches `pmcm.py`, except `load_vibration`, which reads your file layout.
  - All 13 stored reference outputs match our notebook 01.
- **Merge test.** The merge in section 5 was tested in a separate clone. It gives exactly the four
  conflicts above, and afterwards there is no difference to `pipeline`.
