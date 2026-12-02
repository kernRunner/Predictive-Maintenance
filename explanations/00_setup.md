# Phase 0: Setup

## Goal
A reproducible project that every teammate can run and explain, without putting lab data or course
material into the public repository.

## What we did and why
- **One branch, one commit per phase** (`pipeline`, messages `Phase N: <name>`): every step can be
  reviewed on its own.
- **Virtual environment** `.venv` with `requirements.txt` (pandas, numpy, scipy, scikit-learn, matplotlib,
  pyarrow, jupyter). Pinned versions, so everybody gets the same numbers.
- **Folder structure**: numbered notebooks in the root (`01_` to `05_`), shared functions in `pmcm.py`,
  explanations in `explanations/`, figures in `figures/`, metrics in `results/`.
- **Data workflow**: the InfluxDB server is only reachable from the lab network or the university
  JupyterHub. So one export notebook runs in JupyterHub and writes one file per cycle into a ZIP.
  Everything else runs locally on those files in `data/raw/`.
- **Privacy**: `data/`, `docs/` and ZIP files are in `.gitignore`. The InfluxDB token is typed in at
  runtime (`getpass`) and never stored.

## Result
- `README.md` rewritten as UTF-8 (the old file was UTF-16, which GitHub and some tools display badly).
- Environment: Python 3.13 with the packages in `requirements.txt`.

## Limits
- The export notebook cannot be tested against the real database from our laptops; only its logic can be
  tested locally.

## Likely exam questions
1. **Why is the data not in the repository?** The repository is public. Lab data and course material stay
   private; the data is exported from InfluxDB via JupyterHub and kept in the ignored `data/` folder.
2. **How do you reproduce your results?** Create `.venv` from `requirements.txt`, unzip the export into
   `data/raw/`, run notebooks 01 to 05 in order.
3. **Where is the database token stored?** Nowhere. It is asked for at runtime with `getpass`.
4. **Why one file per cycle in the export?** A cycle is the unit we classify, and small files keep the
   JupyterHub memory low.
