# Table 3 reproduction: D-Tracker + baselines

Re-runs the **official D-Tracker code** (unmodified, commit `11c181d`) and 4 baselines (DISMO, PatchTST, Autoformer, DeepAR; LaST only on Language; CoST and FluxCube use paper numbers) on the paper's 6 datasets, and compares with Table 3 of the paper.
This folder holds **only our own scripts and small result summaries**. The author code and baseline repos are cloned locally (no license → not committed, see `third_party/README.md`).

Full write-up of the D-Tracker part: [`REPORT.md`](REPORT.md). Results table: [`results/table3.md`](results/table3.md), CSV: [`results/table3.csv`](results/table3.csv).

## Status (2026-11-29, final)

| Part | Status |
|---|---|
| D-Tracker init=0 (as `bin/run.sh`), 5 GoogleTrends datasets | done; 8/30 cells within ±0.02 or ±5% of paper |
| D-Tracker init=1 (MDL rank search) | done; 14/30 cells pass |
| D-Tracker Covid-19 (seasonal period 52 and 7, init 0 and 1) | done; errors higher than paper |
| DISMO (repo settings) | done, 6 datasets |
| PatchTST (**reduced budget**) | done, 6 datasets; **leakage check passed** (`bench/test_leakage.py`) |
| DeepAR (GluonTS, full budget) | done, 6 datasets; leakage check passed |
| Autoformer, repo-default width d_model 512 (full budget) | done, 6 datasets |
| Autoformer (small), d_model 64 — first run, kept for comparison | done, 6 datasets |
| CoST | **dropped (team decision, 2026-11-29)**: paper MAE shown. Our first run was undertrained (30 steps vs the repo's 200–600); the rerun at repo default needed ~1–1.5 h per fit (~15 h per dataset), so it was stopped. Old numbers in `results/baselines_v1/`, not used |
| Naive "repeat last value" reference | done (`bench/naive.py`), not in the paper |
| LaST | **not run except Language (team decision, 2026-11-28)**: paper MAE shown. One LaST job with latent=128 needs ~24 GB RAM and ~4 days on CPU; 4 parallel jobs were killed, Covid crashed with NaN. The Language run finished but fits badly (MAE ≈ 5, validation error ~10× the other models) |
| Fig. 3 ablation (24 runs: w/o diffusion / seasonal / outlier / RankUpdate × 6 datasets) | done |
| Paper-style Fig. 1, 3, 5 + Table 3 chart | done → [`FIGURES.md`](FIGURES.md), files in `figures/` |
| Hyperparameter guide | [`HYPERPARAMETERS.md`](HYPERPARAMETERS.md) |
| Hyperparameters per method (table) | [`results/hyperparameters.md`](results/hyperparameters.md) |

## Results (MAE / RMSE, ×10⁻², lower is better)

Bold = best MAE in the row among our runs. `not run (paper MAE x)` = not run by us; the paper's MAE is shown for reference only (not ranked). † = DISMO forecasts diverged; scored after clipping to [0,1] (our post-processing, not DISMO's). Covid D-Tracker = seasonal period 52. Naive = repeat the last observed week (reference only, not in the paper).

| Dataset | lf | D-Tracker (init=0) | D-Tracker (init=1) | DISMO | PatchTST | Autoformer | Autoformer (small) | DeepAR | LaST | CoST | Naive: last value |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Device | 13 | 0.78 / 1.72 | 0.77 / 1.70 | 0.98 / 1.99 | **0.61 / 1.55** | 1.46 / 2.28 | 1.33 / 2.40 | 0.62 / 1.63 | not run (paper MAE 1.91) | not run (paper MAE 1.63) | 0.74 / 1.91 |
| Device | 26 | 0.85 / 1.88 | 0.83 / 1.83 | 1.01 / 2.05 | **0.64 / 1.59** | 1.58 / 2.46 | 1.38 / 2.50 | 0.77 / 1.88 | not run (paper MAE 2.07) | not run (paper MAE 1.80) | 0.90 / 2.25 |
| Device | 39 | 0.92 / 2.09 | 0.89 / 2.04 | 1.06 / 2.21 | **0.68 / 1.67** | 2.05 / 3.11 | 1.70 / 2.91 | 0.90 / 2.17 | not run (paper MAE 2.37) | not run (paper MAE 1.74) | 0.89 / 2.14 |
| Pythonlib | 13 | 0.26 / 1.19 | 0.30 / 1.43 | 2.08 / 12.71† | **0.22 / 0.98** | 0.67 / 1.33 | 0.37 / 1.17 | 0.24 / 1.22 | not run (paper MAE 0.71) | not run (paper MAE 0.40) | 0.23 / 0.93 |
| Pythonlib | 26 | 0.28 / 1.33 | 0.32 / 1.55 | 2.14 / 12.73† | **0.26 / 1.18** | 0.75 / 1.56 | 0.41 / 1.39 | 0.29 / 1.59 | not run (paper MAE 0.86) | not run (paper MAE 0.45) | **0.26 / 1.09** |
| Pythonlib | 39 | 0.32 / 1.56 | 0.37 / 1.78 | 0.70 / 3.57† | 0.30 / 1.43 | 1.00 / 1.94 | 0.60 / 1.67 | 0.34 / 1.92 | not run (paper MAE 0.92) | not run (paper MAE 0.47) | **0.29 / 1.25** |
| VoD | 13 | 0.55 / 1.68 | 0.56 / 1.76 | 1.80 / 9.05† | **0.28 / 0.85** | 0.83 / 1.72 | 0.61 / 1.59 | 0.29 / 0.91 | not run (paper MAE 2.91) | not run (paper MAE 2.98) | 0.29 / 0.90 |
| VoD | 26 | 0.61 / 1.96 | 0.62 / 2.01 | 2.09 / 9.66† | **0.34 / 1.05** | 0.90 / 1.91 | 0.69 / 1.80 | 0.38 / 1.22 | not run (paper MAE 2.53) | not run (paper MAE 2.36) | 0.36 / 1.13 |
| VoD | 39 | 0.67 / 2.21 | 0.66 / 2.18 | 2.45 / 10.36† | **0.40 / 1.22** | 1.25 / 2.27 | 0.94 / 2.06 | 0.46 / 1.49 | not run (paper MAE 1.55) | not run (paper MAE 3.27) | 0.42 / 1.35 |
| Chatapp | 13 | 0.25 / 0.78 | 0.26 / 0.80 | 0.46 / 1.23 | 0.14 / 0.40 | 0.78 / 1.45 | 0.49 / 1.19 | **0.13 / 0.38** | not run (paper MAE 2.66) | not run (paper MAE 1.76) | 0.14 / 0.43 |
| Chatapp | 26 | 0.30 / 0.96 | 0.31 / 0.99 | 0.49 / 1.30 | 0.19 / 0.54 | 0.88 / 1.69 | 0.55 / 1.38 | **0.18 / 0.49** | not run (paper MAE 2.34) | not run (paper MAE 2.09) | 0.21 / 0.65 |
| Chatapp | 39 | 0.35 / 1.15 | 0.36 / 1.22 | 0.52 / 1.40 | 0.23 / 0.69 | 1.44 / 2.28 | 0.79 / 1.72 | **0.22 / 0.60** | not run (paper MAE 2.18) | not run (paper MAE 2.18) | 0.28 / 0.89 |
| Language | 13 | 0.32 / 1.02 | 0.30 / 0.92 | 0.65 / 1.75 | 0.20 / 0.74 | 0.68 / 1.12 | 0.55 / 1.18 | **0.19 / 0.82** | 5.05 / 7.40 | not run (paper MAE 0.40) | 0.23 / 0.86 |
| Language | 26 | 0.35 / 1.27 | 0.33 / 1.17 | 0.70 / 1.87 | 0.24 / 1.02 | 0.74 / 1.22 | 0.59 / 1.25 | **0.23 / 1.07** | 5.19 / 7.57 | not run (paper MAE 0.47) | 0.26 / 0.95 |
| Language | 39 | 0.39 / 1.56 | 0.37 / 1.48 | 0.77 / 2.08 | 0.29 / 1.28 | 1.01 / 1.55 | 0.72 / 1.40 | **0.27 / 1.23** | 5.04 / 7.38 | not run (paper MAE 0.49) | 0.29 / 1.05 |
| Covid-19 | 7 | 0.65 / 1.96 | 0.64 / 1.95 | 0.78 / 2.02 | **0.21 / 1.03** | 0.97 / 2.20 | 0.76 / 2.22 | 0.37 / 1.77 | not run (paper MAE 2.39) | not run (paper MAE 1.23) | 0.23 / 1.20 |
| Covid-19 | 14 | 0.89 / 2.92 | 0.90 / 2.92 | 0.91 / 2.50 | **0.31 / 1.49** | 0.96 / 2.39 | 0.82 / 2.49 | 0.46 / 2.06 | not run (paper MAE 2.10) | not run (paper MAE 1.45) | 0.34 / 1.63 |
| Covid-19 | 21 | 1.18 / 4.09 | 1.20 / 4.11 | 1.02 / 2.99 | **0.42 / 1.93** | 1.47 / 2.81 | 1.07 / 2.90 | 0.53 / 2.28 | not run (paper MAE 1.74) | not run (paper MAE 1.72) | 0.44 / 2.05 |

Paper values for all 8 methods are in [`results/table3.md`](results/table3.md) (second table). Chart: `figures/table3_mae.png`.

### Read this before using the numbers

1. **PatchTST and DeepAR win almost every row here; in the paper both lose to D-Tracker everywhere** (paper DeepAR MAE 1.77–4.60, ours 0.13–0.90). We checked our wrappers: scrambling all data after the forecast origin changes PatchTST/Autoformer/DeepAR forecasts by exactly 0 (`python -m bench.test_leakage patchtst`), so there is no future-data leak. PatchTST (with RevIN) lands close to the naive "repeat last value" forecast, which itself has lower MAE than our D-Tracker runs in 17 of 18 rows, and lower than the paper's own D-Tracker numbers in 17 of 18 rows too (e.g. Chatapp lf=13: 0.14 vs 0.28). One small overlap: tuning validation ends at 2016-01-01 (index 313) while the first test origin is 312, so 1 week is shared, and only for hyperparameter choice.
2. **Budget.** Full (20 Optuna trials, ≤100 epochs, patience 10): DeepAR, Autoformer. Reduced (5 trials, ≤30 epochs, patience 5): PatchTST and LaST. DISMO: repo grid settings. CPU only, 1 thread. A reduced budget can only make a model look worse, so PatchTST's lead is not inflated by it.
3. **Model width.** PatchTST `d_model=16` (repo's small-data/ILI setting). Autoformer is reported twice: repo default `d_model=512, d_ff=2048` (main column) and our first, smaller `d_model=64, d_ff=128` run. **The repo-default Autoformer is worse** (e.g. Pythonlib 0.75 vs 0.41): with only ~300 weeks of training data the large model overfits.
4. **Audit of our wrappers (2026-11-28):** CoST was undertrained (fixed, then dropped); Autoformer width restored to repo default; DISMO checked against the repo's `main.py` (same calls; tensorly alias verified to 1e-16) — its blow-ups come from the model itself; PatchTST and DeepAR leak-free. DeepAR forecasts use a fixed seed for its 100 sample paths (median = point forecast).
5. CoST and FluxCube were **not run** (paper numbers only); FluxCube has no public code.
6. D-Tracker gaps vs paper: main suspect is the `init` flag (`run.sh` uses `init=0`, fixed ranks); see REPORT.md "Hypotheses".

## Baseline protocol (`bench/`)

| Item | Choice |
|---|---|
| Data | same tensor and min-max scaling as D-Tracker (`bench/data.py` loads D-Tracker's own `utils.load_tensor`) |
| Input | tensor (T, K, L) flattened to (T, K·L) |
| Forecast origins | GoogleTrends t = 312, 316, …, 632 (as `run.sh`); Covid t = 400, 404, …, 964 (our assumption) |
| Scoring | identical to D-Tracker `accuracy.py` (4-step blocks at each horizon); checked to 1e-9 on D-Tracker outputs (`bench/test_bench.py`) |
| Tuning split | GoogleTrends: train < 2015, val 2015; Covid: val Jan 2021. Optuna TPE, seed 0 |
| Refit | every 52 steps (GoogleTrends) / 28 (Covid) |
| DeepAR | GluonTS 0.17 `DeepAREstimator` (torch): one global LSTM over all K·L series, 50 batches/epoch, early stopping on validation loss, point forecast = median of 100 samples |
| CPU shims | `.cuda()` made a no-op, LaST `topk_mask` CPU version, DISMO tensorly name aliases — all at runtime, repo files untouched |

Repos used (shallow clones, unmodified): DISMO `afa7c28`, PatchTST `204c21e`, Autoformer `51c7d41`, LaST `5f60862`, CoST `7bb5271` (not used in the final table). DeepAR: `gluonts==0.17.0` from pip, installed with `--no-deps` so pandas stays 3.1.1 (a normal install would downgrade it to 2.3.3 and change D-Tracker's environment); added packages are the diff of `env_before_deepar.txt` → `env.txt`.

## Setup (to re-run)

```bash
cd experiments/table3_repro
git clone https://github.com/Higashiguchi-Shingo/D-Tracker            # commit 11c181d
mkdir baselines && cd baselines                                       # only for bench/
git clone https://github.com/<owner>/<repo> ...                        # DISMO, PatchTST, Autoformer, LaST (commits above)
cd .. && python3 -m venv .venv && .venv/bin/pip install <versions in env.txt>
```

Python 3.13.11; full package list in `env.txt` (`env_before_baselines.txt` = D-Tracker only). Folders `D-Tracker*/`, `baselines/`, `bench_out/`, `logs/` are git-ignored.

## How to run

All jobs: `nice -n 19`, 1 thread (`OMP/OPENBLAS/MKL_NUM_THREADS=1`), no GPU, ≤ 5 at once.

| What | Command | Output |
|---|---|---|
| D-Tracker init=0 | `./run_one.sh device` | `logs/device.txt` |
| D-Tracker init=1 | `./run_variant.sh device` (needs copy `D-Tracker-init1/`) | log |
| Covid | `./run_covid.sh 52 [1]` (needs copy `D-Tracker-covid-sp52[-init1]/`) | log |
| Baseline | `bench/launch.sh patchtst device --trials 5 --max-epochs 30 --patience 5` | `bench_out/<m>/<ds>/` |
| Queue | `EXTRA="..." bench/queue.sh patchtst:device vod ...`; per-method budget: `bench/queue3.sh deepar:vod autoformer:device ...` | — |
| Paper vs ours | `python parse_results.py --compare` | `logs/compare.md` |
| This table | `python -m bench.table3` | `logs/table3.md`, `logs/table3.csv` |
| Naive reference | `python -m bench.naive` | `logs/naive.json` |
| Leakage check | `python -m bench.test_leakage patchtst` (also `autoformer`, `deepar`) | prints OK |
| Fig. 3 ablation | `bash ablation_queue.sh pythonlib:nodiff vod:norank ...` (one run: `sh run_ablation.sh vod nodiff`) | `logs/abl_<ds>_<v>.txt` |
| Figures | `python figs/make_figs.py [fig1 fig3 fig5 table3]` | `figs/out/` (copied to `figures/`) |
| Tests | `python -m unittest test_parse_results bench.test_bench` | — |

`main.py` deletes its own result folder, so each variant (init, seasonal period) runs in its own copy of the D-Tracker folder.

## Files

| Path | Content |
|---|---|
| `REPORT.md` | D-Tracker reproduction report: environment, runtimes, per-cell comparison, hypotheses, pandas warning |
| `results/table3.md`, `table3.csv` | table above + paper values. CSV columns `dataset,method,horizon,metric,value` (docs/interfaces.md §4) plus `source` (ours/paper) and `note` (clip01) |
| `FIGURES.md`, `figures/` | paper-style Fig. 1, 3, 5 and a Table 3 chart (PNG for slides, PDF for report) with a plain-language guide |
| `HYPERPARAMETERS.md` | every D-Tracker flag, learned parameter and internal constant: what it is and why it exists; baseline search spaces and chosen values |
| `results/ablation/` | Fig. 3 numbers (`fig3_ablation.json`) and the score block of each ablation run |
| `results/naive.json` | naive reference scores |
| `results/compare.md` | paper vs init=0 vs init=1, PASS/FAIL per cell |
| `results/baselines/<method>/<dataset>/` | `score.json`, `best_hp.json`, `timing.json` per run |
| `results/baselines_v1/` | superseded runs: Autoformer d_model 64 (shown as "Autoformer (small)") and undertrained CoST (not used) |
| `bench/` | baseline harness (our code): data, protocol, adapters, run, table |
| `docs/` | plans and progress ledger written during the work |
