# Table 3 reproduction (MAE / RMSE, ×10⁻², lower is better)

Bold = best MAE in the row among our runs. `not run (paper MAE x)` = we did not run it; the paper's MAE is shown for reference and is not part of the bold ranking. `excluded (paper MAE x)` = PatchTST ran, but only under a reduced tuning budget (5 trials, ≤30 epochs, patience 5 vs 20 / 100 / 10 for the other tuned baselines), so the team left it out of the comparison; the paper's MAE is shown instead. † = raw forecasts diverged; scored after clipping to [0,1] (our post-processing).

| Dataset | lf | D-Tracker (init=0) | D-Tracker (init=1) | DISMO | PatchTST | Autoformer | Autoformer (small) | DeepAR | LaST | CoST |
|---|---|---|---|---|---|---|---|---|---|---|
| Device | 13 | 0.78 / 1.72 | 0.77 / 1.70 | 0.98 / 1.99 | excluded (paper MAE 1.39) | 1.46 / 2.28 | 1.33 / 2.40 | **0.62 / 1.63** | not run (paper MAE 1.91) | not run (paper MAE 1.63) |
| Device | 26 | 0.85 / 1.88 | 0.83 / 1.83 | 1.01 / 2.05 | excluded (paper MAE 1.54) | 1.58 / 2.46 | 1.38 / 2.50 | **0.77 / 1.88** | not run (paper MAE 2.07) | not run (paper MAE 1.80) |
| Device | 39 | 0.92 / 2.09 | **0.89 / 2.04** | 1.06 / 2.21 | excluded (paper MAE 1.21) | 2.05 / 3.11 | 1.70 / 2.91 | 0.90 / 2.17 | not run (paper MAE 2.37) | not run (paper MAE 1.74) |
| Pythonlib | 13 | 0.26 / 1.19 | 0.30 / 1.43 | 2.08 / 12.71† | excluded (paper MAE 0.89) | 0.67 / 1.33 | 0.37 / 1.17 | **0.24 / 1.22** | not run (paper MAE 0.71) | not run (paper MAE 0.40) |
| Pythonlib | 26 | **0.28 / 1.33** | 0.32 / 1.55 | 2.14 / 12.73† | excluded (paper MAE 0.95) | 0.75 / 1.56 | 0.41 / 1.39 | 0.29 / 1.59 | not run (paper MAE 0.86) | not run (paper MAE 0.45) |
| Pythonlib | 39 | **0.32 / 1.56** | 0.37 / 1.78 | 0.70 / 3.57† | excluded (paper MAE 0.83) | 1.00 / 1.94 | 0.60 / 1.67 | 0.34 / 1.92 | not run (paper MAE 0.92) | not run (paper MAE 0.47) |
| VoD | 13 | 0.55 / 1.68 | 0.56 / 1.76 | 1.80 / 9.05† | excluded (paper MAE 0.95) | 0.83 / 1.72 | 0.61 / 1.59 | **0.29 / 0.91** | not run (paper MAE 2.91) | not run (paper MAE 2.98) |
| VoD | 26 | 0.61 / 1.96 | 0.62 / 2.01 | 2.09 / 9.66† | excluded (paper MAE 0.84) | 0.90 / 1.91 | 0.69 / 1.80 | **0.38 / 1.22** | not run (paper MAE 2.53) | not run (paper MAE 2.36) |
| VoD | 39 | 0.67 / 2.21 | 0.66 / 2.18 | 2.45 / 10.36† | excluded (paper MAE 1.69) | 1.25 / 2.27 | 0.94 / 2.06 | **0.46 / 1.49** | not run (paper MAE 1.55) | not run (paper MAE 3.27) |
| Chatapp | 13 | 0.25 / 0.78 | 0.26 / 0.80 | 0.46 / 1.23 | excluded (paper MAE 0.47) | 0.78 / 1.45 | 0.49 / 1.19 | **0.13 / 0.38** | not run (paper MAE 2.66) | not run (paper MAE 1.76) |
| Chatapp | 26 | 0.30 / 0.96 | 0.31 / 0.99 | 0.49 / 1.30 | excluded (paper MAE 0.74) | 0.88 / 1.69 | 0.55 / 1.38 | **0.18 / 0.49** | not run (paper MAE 2.34) | not run (paper MAE 2.09) |
| Chatapp | 39 | 0.35 / 1.15 | 0.36 / 1.22 | 0.52 / 1.40 | excluded (paper MAE 0.88) | 1.44 / 2.28 | 0.79 / 1.72 | **0.22 / 0.60** | not run (paper MAE 2.18) | not run (paper MAE 2.18) |
| Language | 13 | 0.32 / 1.02 | 0.30 / 0.92 | 0.65 / 1.75 | excluded (paper MAE 0.41) | 0.68 / 1.12 | 0.55 / 1.18 | **0.19 / 0.82** | 5.05 / 7.40 | not run (paper MAE 0.40) |
| Language | 26 | 0.35 / 1.27 | 0.33 / 1.17 | 0.70 / 1.87 | excluded (paper MAE 0.50) | 0.74 / 1.22 | 0.59 / 1.25 | **0.23 / 1.07** | 5.19 / 7.57 | not run (paper MAE 0.47) |
| Language | 39 | 0.39 / 1.56 | 0.37 / 1.48 | 0.77 / 2.08 | excluded (paper MAE 0.51) | 1.01 / 1.55 | 0.72 / 1.40 | **0.27 / 1.23** | 5.04 / 7.38 | not run (paper MAE 0.49) |
| Covid-19 | 7 | 0.65 / 1.96 | 0.64 / 1.95 | 0.78 / 2.02 | excluded (paper MAE 1.60) | 0.97 / 2.20 | 0.76 / 2.22 | **0.37 / 1.77** | not run (paper MAE 2.39) | not run (paper MAE 1.23) |
| Covid-19 | 14 | 0.89 / 2.92 | 0.90 / 2.92 | 0.91 / 2.50 | excluded (paper MAE 2.04) | 0.96 / 2.39 | 0.82 / 2.49 | **0.46 / 2.06** | not run (paper MAE 2.10) | not run (paper MAE 1.45) |
| Covid-19 | 21 | 1.18 / 4.09 | 1.20 / 4.11 | 1.02 / 2.99 | excluded (paper MAE 2.24) | 1.47 / 2.81 | 1.07 / 2.90 | **0.53 / 2.28** | not run (paper MAE 1.74) | not run (paper MAE 1.72) |

## Paper Table 3 MAE (×10⁻², for reference)

| Dataset | lf | D-Tracker | DISMO | FluxCube | PatchTST | Autoformer | DeepAR | LaST | CoST |
|---|---|---|---|---|---|---|---|---|---|
| Device | 13 | 0.84 | 1.08 | 3.86 | 1.39 | 1.21 | 2.14 | 1.91 | 1.63 |
| Device | 26 | 0.90 | 1.19 | 3.85 | 1.54 | 1.31 | 2.21 | 2.07 | 1.80 |
| Device | 39 | 0.97 | 1.22 | 3.97 | 1.21 | 1.34 | 2.37 | 2.37 | 1.74 |
| Pythonlib | 13 | 0.27 | 0.47 | 0.86 | 0.89 | 0.49 | 2.01 | 0.71 | 0.40 |
| Pythonlib | 26 | 0.32 | 0.52 | 0.93 | 0.95 | 0.47 | 2.01 | 0.86 | 0.45 |
| Pythonlib | 39 | 0.37 | 0.57 | 1.09 | 0.83 | 0.42 | 2.01 | 0.92 | 0.47 |
| VoD | 13 | 0.53 | 0.56 | 2.83 | 0.95 | 0.56 | 1.77 | 2.91 | 2.98 |
| VoD | 26 | 0.59 | 0.66 | 2.83 | 0.84 | 0.74 | 1.88 | 2.53 | 2.36 |
| VoD | 39 | 0.63 | 0.78 | 2.79 | 1.69 | 1.13 | 1.98 | 1.55 | 3.27 |
| Chatapp | 13 | 0.28 | 0.47 | 1.47 | 0.47 | 0.84 | 1.85 | 2.66 | 1.76 |
| Chatapp | 26 | 0.34 | 0.48 | 1.48 | 0.74 | 0.81 | 2.16 | 2.34 | 2.09 |
| Chatapp | 39 | 0.41 | 0.50 | 1.47 | 0.88 | 0.54 | 1.93 | 2.18 | 2.18 |
| Language | 13 | 0.31 | 0.94 | 1.38 | 0.41 | 0.37 | 1.98 | 0.74 | 0.40 |
| Language | 26 | 0.35 | 1.12 | 1.42 | 0.50 | 0.41 | 2.03 | 0.80 | 0.47 |
| Language | 39 | 0.40 | 1.36 | 1.51 | 0.51 | 0.54 | 2.01 | 0.81 | 0.49 |
| Covid-19 | 7 | 0.47 | 1.12 | 1.95 | 1.60 | 1.10 | 4.60 | 2.39 | 1.23 |
| Covid-19 | 14 | 0.70 | 1.33 | 1.97 | 2.04 | 1.18 | 2.30 | 2.10 | 1.45 |
| Covid-19 | 21 | 0.98 | 1.58 | 1.98 | 2.24 | 1.25 | 2.61 | 1.74 | 1.72 |
