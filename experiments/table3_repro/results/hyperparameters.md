# Hyperparameters used per method (Table 3 reproduction)

Every value here was read from our code (`bench/run.py`, `bench/adapters.py`, `run_*.sh`) or from the run outputs (`results/baselines/<method>/<ds>/best_hp.json` and `timing.json`). For what each knob means, see `../HYPERPARAMETERS.md`.

**Common to all methods**
- Data protocol: lc = input window and lf = max horizon. GoogleTrends horizons are 13/26/39 weeks; Covid horizons are 7/14/21 days.
- Forecast origins step 4: 312..632 for GoogleTrends, 400..964 for Covid.
- Scoring follows the official `accuracy.py`. MAE and RMSE are reported ×10⁻².
- Everything runs on CPU with 1 thread under `nice -n 19`. No GPU.

## 1. Overview

| Method | How the values were set | Budget | Window lc |
|---|---|---|---|
| D-Tracker (init=0) | authors' `bin/run.sh`, unchanged | streaming, no tuning | 104 (Covid 56) |
| D-Tracker (init=1) | same flags, but `--init 1` (MDL grid search for starting ranks) | streaming, no tuning | 104 (Covid 56) |
| DISMO | repo defaults (`run_dismo_stream.sh`), own grid search inside | streaming, no tuning | 104 (Covid 56) |
| PatchTST (**excluded from Table 3**) | Optuna TPE (seed 0) over paper search space | **reduced**: 5 trials, ≤ 30 epochs, patience 5 | tuned |
| Autoformer (d_model 512) | Optuna TPE (seed 0) over paper search space | full: 20 trials, ≤ 100 epochs, patience 10 | tuned |
| Autoformer (small, d_model 64) | same search, first run with smaller width | full: 20 trials, ≤ 100 epochs, patience 10 | tuned |
| DeepAR (GluonTS 0.17) | Optuna TPE (seed 0) over paper search space | full: 20 trials, ≤ 100 epochs, patience 10 (on val_loss) | tuned |
| LaST | Optuna TPE (seed 0), **Language only** | reduced: 5 trials, ≤ 30 epochs, patience 5 | 104 |

All tuned methods share these settings:
- Training data: everything before 2015.
- Validation: the year 2015 (Covid: January 2021). The trial with the lowest validation MAE wins.
- Optimizer: Adam, batch size 32.
- After tuning, the best configuration is refit at each forecast origin.

## 2. D-Tracker

| Flag | init=0 (official `run.sh`) | init=1 | What it does |
|---|---|---|---|
| `--lc` / `--lf` | 104 / 39 (Covid 56 / 21) | same | window / max horizon |
| `--init` | **0** = fixed start ranks (dk, dl, ds) = (3, 2, 1) | **1** = MDL grid search | starting model size |
| `--maxdk` / `--maxdl` / `--maxds` | 4 / 4 / 2 | same | upper limits on ranks |
| `--rankupdate` | **1** | **1** | grow/shrink ranks after each model switch |
| `--outlier` | 1 | 1 | sparse outlier tensor on |
| `--seasonal_period` | 52 (Covid also 52, code default) | same | seasonal cycle length |
| `--stl` / `--stl_period` | 0 / 26 | same | STL init off |
| `--ablation_seasonal` / `--ablation_diffusion` | 0 / 0 | same | full model (no ablation) |
| Date range | 2010-01-01 → 2022-12-31 (Covid 2020-01-01 → 2022-09-30) | same | stream length |

Fig. 3 ablation changes only one flag from the init=0 column:
- nodiff: `ablation_diffusion=1`
- noseason: `ablation_seasonal=1`
- nooutlier: `outlier=0`
- norank: `rankupdate=0`

## 3. DISMO (fixed, repo defaults)

| Setting | Value |
|---|---|
| components c, s | own grid search, c ∈ [2, 8], s ∈ [2, 8], n_trial 5 |
| n_season | 52 (Covid 7) |
| window / slide | 104 (Covid 56) / 4 |
| online_max_iter, max_time | 5, 1 |
| interaction_type, self-interaction | full, off |
| regime_shift, carrying capacity | on, on |
| non-negative seasonality, normalise ML projection | off, off |
| init complementary matrices | on |

The DISMO forecasts diverged on some datasets. Those scores were computed after clipping the forecasts to [0, 1], marked † in Table 3.

## 4. PatchTST (excluded from Table 3)

PatchTST ran on all 6 datasets, but only under the reduced budget. The team therefore left it out of the comparison, and Table 3 shows the paper's values in its column. Its settings are kept here for the record.

**Search space:** patch ∈ {2,4,8,16,24}, heads ∈ {4,8,16}, lr ∈ {1e-3,1e-4}, dropout ∈ {0,.1,.2,.3}, lc ∈ {52,104,156}.

**Fixed:**
- 3 encoder layers, d_model 16, d_ff 128.
- stride = patch, end padding.
- RevIN on (affine off), no decomposition.

**Chosen:**

| Dataset | patch | heads | lr | dropout | lc |
|---|---|---|---|---|---|
| Device | 16 | 8 | 1e-3 | 0 | 52 |
| Pythonlib | 16 | 8 | 1e-3 | 0 | 52 |
| VoD | 16 | 8 | 1e-3 | 0 | 52 |
| Chatapp | 16 | 8 | 1e-3 | 0 | 52 |
| Language | 4 | 4 | 1e-3 | 0.1 | 104 |
| Covid-19 | 4 | 16 | 1e-3 | 0.3 | 56 |

## 5. Autoformer

**Search space:** heads ∈ {2,4,8,16}, enc layers ∈ {1,2,3}, dec layers ∈ {1,2,3}, factor ∈ {1,2,3}, lr ∈ {1e-3,1e-4}, lc ∈ {52,104,156}.

**Fixed:**
- moving_avg 25, dropout 0.05, gelu activation.
- Calendar (timeF) features.
- Width depends on the column: **d_model 512, d_ff 2048** (repo default), or **d_model 64, d_ff 128** for "Autoformer (small)".

**Chosen:**

| Dataset | d512: heads, enc, dec, factor, lr, lc | small (d64): heads, enc, dec, factor, lr, lc |
|---|---|---|
| Device | 8, 2, 2, 3, 1e-3, 52 | 4, 1, 3, 3, 1e-3, 104 |
| Pythonlib | 8, 3, 2, 3, 1e-4, 52 | 4, 3, 1, 2, 1e-3, 52 |
| VoD | 4, 2, 1, 2, 1e-4, 52 | 4, 1, 1, 3, 1e-3, 52 |
| Chatapp | 4, 3, 1, 3, 1e-3, 52 | 4, 1, 1, 2, 1e-3, 52 |
| Language | 8, 3, 2, 3, 1e-4, 52 | 16, 3, 2, 3, 1e-3, 104 |
| Covid-19 | 8, 1, 1, 2, 1e-3, 56 | 4, 2, 1, 2, 1e-3, 56 |

## 6. DeepAR

**Search space:** layers ∈ {2,3,4}, hidden ∈ {32,64,128,256}, lr ∈ {1e-3,5e-3,1e-4}, dropout ∈ {0,.1,.2,.3}, lc ∈ {52,104,156}.

**Fixed:**
- GluonTS defaults: Student-t output, mean scaling, lag and calendar features.
- Training: batch 32, 50 batches per epoch.
- Frequency: W-SUN (Covid: D).
- Forecast = median of 100 sample paths, with seed 0.

**Chosen:**

| Dataset | layers | hidden | lr | dropout | lc |
|---|---|---|---|---|---|
| Device | 3 | 256 | 1e-3 | 0.1 | 104 |
| Pythonlib | 4 | 32 | 5e-3 | 0 | 52 |
| VoD | 2 | 32 | 1e-4 | 0.3 | 104 |
| Chatapp | 3 | 32 | 1e-4 | 0 | 156 |
| Language | 3 | 128 | 5e-3 | 0.3 | 104 |
| Covid-19 | 2 | 128 | 1e-4 | 0.2 | 56 |

## 7. LaST (Language only)

**Search space:** latent ∈ {16,32,64,128}, dropout ∈ {.1,.2,.3}, lr 1e-3, lc 104.

**Fixed:**
- float64.
- Two alternating optimisation passes per batch, as in the repo's `exp_LaST.py`.

**Chosen:**

| Dataset | latent | dropout | lr | lc |
|---|---|---|---|---|
| Language | 128 | 0.3 | 1e-3 | 104 |

LaST was not run on the other datasets because latent 128 needs about 24 GB of RAM per job. Table 3 shows the paper's values for those cells.

## 8. Not run

**CoST and FluxCube:** not run by us. Table 3 shows the paper's numbers. CoST was dropped by team decision.
