# Run plan (23 Dec 2026 → 5 Jan 2027)

Every run uses `uv run experiments/run_experiment.py <EXP> --model <m> --tasks <set>`
from `tayef-work/`. Each run lands in the ledger automatically.

## Compute reality: read first

- This Mac (Apple silicon, 10 CPUs, 16 GB RAM, ~52 GB free disk) runs the task
  containers as `linux/amd64` under emulation. `eval/run.py` sizes each slot for the
  largest selected task, so with the full dev set it runs **one task at a time**.
- Up to 6 h per task. Most harnesses finish far sooner, but a full 29-task run on
  this Mac can still take a day or more.
- The 12 rubric tasks with MCP "world" apps use Docker images of about 17 GB each:
  **not enough disk here for all of them.**
- So: use the Mac for `smoke` and `quick` (mostly checks-graded tasks), and run
  `full` on a Linux x86 machine: a teammate's PC or a cloud VM with 16+ vCPUs,
  64 GB RAM and 400 GB disk. The same commands work there.

## Order of runs

| # | Day | Run | Purpose | Writeup use |
|---|---|---|---|---|
| 1 | 24 Dec | `E0-baseline --tasks smoke` | Pipeline works end to end | none (test) |
| 2 | 24–25 Dec | `E0-baseline --tasks full` (primary) | Baseline + failure labels | Ablation base, Figure 3 |
| 3 | 25–27 Dec | `E1`…`E4 --tasks quick` (primary) | Screen each component | Ablation table |
| 4 | 27 Dec | `E5-combined --tasks full` (primary) | Components that helped, together | Headline number |
| 5 | 27–28 Dec | `E0-baseline` and `E5-combined --model second --tasks quick` (or full) | Cross-model | Cross-model table |
| 6 | 28–29 Dec | `B-steps-15/40/100`, `B-effort-low/medium --tasks quick` | Budget sweep | Figure 2, plateau |
| 7 | 30 Dec | `E5-combined --tasks full --final` (submission model) | Writes `harness/artifacts/` | Required for submission |

Rules:
- Before step 4, edit `E5-combined` in `experiments.yaml` to keep only the switches
  that helped in step 3, and say in the Writeup which ones you dropped and why.
- After each run, label new rows in `tayef-experiments/data/failures.csv`
  (`failure_code` F01–F11, plus a one-line `root_cause`).
- Then rebuild: `(cd ../tayef-experiments && uv run scripts/report.py && uv run scripts/make_figures.py --exp E0-baseline)`
  and `uv run writeup/render_writeup.py`.
- The quick set (8 tasks) is for screening only. Any number quoted as "the dev score"
  must come from a `full` run.
- The submitted `artifacts/` must come from the exact `model_api` you submit, and
  `kit check` must pass afterwards.

## If time runs short (cut in this order)
1. Drop the `B-effort-*` runs (keep the step sweep).
2. Run cross-model on `quick` only, and say so in the Writeup.
3. Never drop: E0 full, E5 full, the `--final` run, and failure labels.
