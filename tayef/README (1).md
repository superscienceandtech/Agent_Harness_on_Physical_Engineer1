# Tayef's PLE experiment toolkit

Turns every `eval/run.py` run into one ledger, then into the Writeup tables and
figures. Nothing here touches the harness, so it is safe to use from day one.

```
config/failure_codes.yaml   failure taxonomy F01–F11 (+ OK) for Figure 3
config/prices.yaml          USD per 1M tokens per model -> fill from the Kaggle pricing post
data/task_catalog.csv       the 29 dev tasks (auto) + columns you fill by hand
data/ledger.csv             one row per task per run (created by collect.py)
data/failures.csv           every task scoring < 1.0, for you to label
reports/summary.md          experiment, ablation, discipline, cross-model, failure tables
figures/                    fig2_score_vs_cost.png, fig3_failure_breakdown.png (+ .svg, .csv)
demo/                       fake data to test everything (stamped SYNTHETIC)
```

## The loop (after every dev-set run)

From this folder:

```bash
# 1. add the run to the ledger
uv run scripts/collect.py ../ple/runs/<run-folder> --exp E0-baseline --version v0.1 --notes "what changed"

# 2. open data/failures.csv and fill failure_code (+ root_cause) for the new rows

# 3. rebuild tables and figures
uv run scripts/report.py --baseline E0-baseline
uv run scripts/make_figures.py --exp E0-baseline
```

## Rules that keep the numbers honest

- One change per experiment. Name experiments `E<n>-<what>` (E0-baseline, E3-verifier).
- Same model and same 29 tasks when comparing; the ablation table pairs tasks automatically.
- Never delete rows from the ledger. A bad run gets a note, not an erase.
- Write the judge model in the Writeup (it is in the ledger's `judge_model` column).
- Figures come only from `data/`. Demo figures say SYNTHETIC and never go in the Writeup.

## Test it

```bash
bash demo/run_demo.sh     # writes demo/figures and demo/reports only
```

## Rebuild the task catalog (if the official dev set changes)

```bash
uv run scripts/task_catalog.py      # keeps your hand-written columns
```
