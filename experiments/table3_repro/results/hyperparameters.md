# Hyperparameters (Table 3 runs)

lc = input window, lf = max horizon. GoogleTrends: lc 104, lf 39 (weeks). Covid: lc 56, lf 21 (days).

## D-Tracker

| init | maxdk | maxdl | maxds | rankupdate | outlier | seasonal_period | stl |
|---|---|---|---|---|---|---|---|
| 0 (start ranks 3, 2, 1) | 4 | 4 | 2 | 1 | 1 | 52 | 0 |
| 1 (MDL grid search) | 4 | 4 | 2 | 1 | 1 | 52 | 0 |

## DISMO

| c | s | n_season | window | slide |
|---|---|---|---|---|
| 2–8 | 2–8 | 52 (Covid 7) | 104 (Covid 56) | 4 |

## Tuned baselines

All tuned baselines use Adam and batch size 32.

| Method | Trials | Max epochs | Patience |
|---|---|---|---|
| Autoformer | 20 | 100 | 10 |
| DeepAR | 20 | 100 | 10 |
| LaST | 5 | 30 | 5 |

### Autoformer

d_model 512, d_ff 2048, dropout 0.05, moving_avg 25 (small version: d_model 64, d_ff 128).

| Dataset | heads | enc | dec | factor | lr | lc |
|---|---|---|---|---|---|---|
| Device | 8 | 2 | 2 | 3 | 1e-3 | 52 |
| Pythonlib | 8 | 3 | 2 | 3 | 1e-4 | 52 |
| VoD | 4 | 2 | 1 | 2 | 1e-4 | 52 |
| Chatapp | 4 | 3 | 1 | 3 | 1e-3 | 52 |
| Language | 8 | 3 | 2 | 3 | 1e-4 | 52 |
| Covid-19 | 8 | 1 | 1 | 2 | 1e-3 | 56 |

### Autoformer (small)

| Dataset | heads | enc | dec | factor | lr | lc |
|---|---|---|---|---|---|---|
| Device | 4 | 1 | 3 | 3 | 1e-3 | 104 |
| Pythonlib | 4 | 3 | 1 | 2 | 1e-3 | 52 |
| VoD | 4 | 1 | 1 | 3 | 1e-3 | 52 |
| Chatapp | 4 | 1 | 1 | 2 | 1e-3 | 52 |
| Language | 16 | 3 | 2 | 3 | 1e-3 | 104 |
| Covid-19 | 4 | 2 | 1 | 2 | 1e-3 | 56 |

### DeepAR

50 batches per epoch, forecast = median of 100 samples.

| Dataset | layers | hidden | lr | dropout | lc |
|---|---|---|---|---|---|
| Device | 3 | 256 | 1e-3 | 0.1 | 104 |
| Pythonlib | 4 | 32 | 5e-3 | 0 | 52 |
| VoD | 2 | 32 | 1e-4 | 0.3 | 104 |
| Chatapp | 3 | 32 | 1e-4 | 0 | 156 |
| Language | 3 | 128 | 5e-3 | 0.3 | 104 |
| Covid-19 | 2 | 128 | 1e-4 | 0.2 | 56 |

### LaST (Language only)

| latent | dropout | lr | lc |
|---|---|---|---|
| 128 | 0.3 | 1e-3 | 104 |
