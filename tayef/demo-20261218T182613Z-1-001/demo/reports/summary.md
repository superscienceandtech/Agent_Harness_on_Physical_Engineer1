# Experiment summary

Generated from `data/ledger.csv` (6 runs, 174 task rows).
_Cost is empty: fill `config/prices.yaml`, then re-run collect.py on each run._

## 1. Experiments

| experiment   | model                         |   runs |   tasks |   score |   score_sd |   unmeasured |   Mtokens_per_task |   cost_per_task |   runtime_min |
|:-------------|:------------------------------|-------:|--------:|--------:|-----------:|-------------:|-------------------:|----------------:|--------------:|
| E0-baseline  | google-cloud/gemini-3.8-flash |      1 |      29 |   0.246 |        nan |            0 |              2.246 |             nan |        60.278 |
| E0-baseline  | google-cloud/glm-5.2          |      1 |      29 |   0.218 |        nan |            0 |              2.602 |             nan |        54.133 |
| E1-retrieval | google-cloud/gemini-3.8-flash |      1 |      29 |   0.314 |        nan |            0 |              2.966 |             nan |        60.831 |
| E3-verifier  | google-cloud/gemini-3.8-flash |      1 |      29 |   0.338 |        nan |            0 |              4.164 |             nan |        58.550 |
| E3-verifier  | google-cloud/glm-5.2          |      1 |      29 |   0.304 |        nan |            0 |              3.999 |             nan |        67.931 |
| E4-repair    | google-cloud/gemini-3.8-flash |      1 |      29 |   0.376 |        nan |            0 |              4.974 |             nan |        56.019 |

## 2. Ablations vs `E0-baseline` (paired, same tasks and model)

Writeup sentence pattern: *We added X, and the dev score went from A to B.*

| experiment   | model                         |   paired_tasks |   baseline_score |   new_score |   delta |   tasks_up |   tasks_down |
|:-------------|:------------------------------|---------------:|-----------------:|------------:|--------:|-----------:|-------------:|
| E1-retrieval | google-cloud/gemini-3.8-flash |             29 |            0.246 |       0.314 |   0.068 |         22 |            4 |
| E3-verifier  | google-cloud/gemini-3.8-flash |             29 |            0.246 |       0.338 |   0.092 |         26 |            1 |
| E3-verifier  | google-cloud/glm-5.2          |             29 |            0.218 |       0.304 |   0.086 |         24 |            3 |
| E4-repair    | google-cloud/gemini-3.8-flash |             29 |            0.246 |       0.376 |   0.129 |         29 |            0 |

## 3. Score by discipline

Hidden test mix: Structural 6, Civil 9, Electrical 18, Mechanical 23 (of 56).
`test_weighted` re-weights the discipline means to that mix: a rough guess, not a test score.

| experiment   | model                         |   Structural |   Civil |   Electrical |   Mechanical |   test_weighted |
|:-------------|:------------------------------|-------------:|--------:|-------------:|-------------:|----------------:|
| E0-baseline  | google-cloud/gemini-3.8-flash |        0.257 |   0.227 |        0.196 |        0.331 |           0.263 |
| E0-baseline  | google-cloud/glm-5.2          |        0.206 |   0.177 |        0.170 |        0.338 |           0.244 |
| E1-retrieval | google-cloud/gemini-3.8-flash |        0.302 |   0.279 |        0.281 |        0.409 |           0.335 |
| E3-verifier  | google-cloud/gemini-3.8-flash |        0.277 |   0.323 |        0.307 |        0.433 |           0.358 |
| E3-verifier  | google-cloud/glm-5.2          |        0.293 |   0.244 |        0.275 |        0.424 |           0.333 |
| E4-repair    | google-cloud/gemini-3.8-flash |        0.363 |   0.322 |        0.350 |        0.484 |           0.402 |

## 4. Cross-model

| experiment   | model                         |   score |   Mtokens_per_task |   cost_per_task |
|:-------------|:------------------------------|--------:|-------------------:|----------------:|
| E0-baseline  | google-cloud/gemini-3.8-flash |   0.246 |              2.246 |             nan |
| E0-baseline  | google-cloud/glm-5.2          |   0.218 |              2.602 |             nan |
| E3-verifier  | google-cloud/gemini-3.8-flash |   0.338 |              4.164 |             nan |
| E3-verifier  | google-cloud/glm-5.2          |   0.304 |              3.999 |             nan |

## 5. Failure codes (your labels)

| experiment   |   F02 |   F03 |   F04 |   F05 |   F06 |   F07 |   F08 |   F11 |   OK |   UNLABELED |
|:-------------|------:|------:|------:|------:|------:|------:|------:|------:|-----:|------------:|
| E0-baseline  |    11 |     4 |     6 |     1 |     7 |    11 |    11 |     3 |    4 |           0 |
| E1-retrieval |     0 |     0 |     0 |     0 |     0 |     0 |     0 |     0 |    0 |          29 |
| E3-verifier  |     0 |     0 |     0 |     0 |     0 |     0 |     0 |     0 |    0 |          58 |
| E4-repair    |     0 |     0 |     0 |     0 |     0 |     0 |     0 |     0 |    0 |          29 |
