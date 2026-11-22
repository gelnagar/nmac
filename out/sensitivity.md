# Sensitivity of the window to fixed assumptions

One synthetic dataset (200 cases), generated with the default assumptions. Each assumption is halved and doubled in the fitting model only. True window 2.38 months; fitted with correct assumptions 2.13. CV loss with correct assumptions 0.268.

| Assumption | Default | Window if halved | Window if doubled | CV loss if halved | CV loss if doubled |
| --- | --- | --- | --- | --- | --- |
| beta_a | 0.3 | 8.71 | 1.83 | 0.432 | 0.458 |
| a0 | 0.05 | 8.47 | 1.53 | 0.467 | 0.636 |
| b0 | 0.15 | 1.42 | 8.42 | 0.629 | 0.469 |
| beta0 | 0.4 | 1.70 | 5.25 | 0.538 | 0.387 |
| d_creep | 1.5 | 3.23 | 1.63 | 0.311 | 0.311 |
| d_break | 3 | 2.96 | 2.15 | 0.297 | 0.295 |
| v0 | 10 | 2.96 | 2.17 | 0.279 | 0.276 |
| t_close | 1 | 2.96 | 2.17 | 0.279 | 0.276 |
| sigma_ab | 0.25 | 2.22 | 1.88 | 0.284 | 0.281 |
| d_zone | 8 | 2.14 | 2.14 | 0.345 | 0.281 |
| sigma_depth | 0.15 | 2.14 | 2.14 | 0.268 | 0.268 |

Rows are sorted by how far the window moves. A CV loss well above the correct-assumption loss means the data would reveal that error; a moved window with unchanged CV loss is the dangerous case, because the data cannot catch it.
