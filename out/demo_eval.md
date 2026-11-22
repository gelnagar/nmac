# Model comparison (120 cases, 34 campaigns, DEMO DATA)

Leave-campaigns-out cross-validation. Loss = Brier(broke) + Brier(exploited) + squared error of log depth; lower is better.

| Model | Loss | SE | Fame 1 | Fame 2 | Fame 3 |
| --- | --- | --- | --- | --- | --- |
| Base rate | 0.482 | 0.063 | 0.628 | 0.362 | 0.407 |
| Force ratio only | 0.334 | 0.053 | 0.405 | 0.236 | 0.338 |
| Logistic | 0.282 | 0.036 | 0.373 | 0.172 | 0.271 |
| Nearest neighbours | 0.398 | 0.048 | 0.513 | 0.285 | 0.359 |
| Sim, countermeasures fixed 0.5 | 0.262 | 0.034 | 0.223 | 0.225 | 0.353 |
| Sim, countermeasures fitted | 0.259 | 0.034 | 0.224 | 0.230 | 0.337 |

Novelty score ranks first uses above other cases with AUC 0.72 (0.5 = chance).
