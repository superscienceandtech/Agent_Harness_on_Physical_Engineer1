#!/usr/bin/env bash
# End-to-end test of the toolkit on FAKE data. Writes only inside demo/.
set -euo pipefail
cd "$(dirname "$0")/.."
export EXP_WORKSPACE="$PWD/demo"
rm -rf demo/data demo/figures demo/reports demo/runs

uv run -q demo/make_demo_runs.py
for d in demo/runs/*/; do
  name=$(basename "$d")               # demo-<experiment>-<model>
  exp=$(echo "$name" | sed -E 's/^demo-(E[0-9]+-[a-z]+)-.*/\1/')
  uv run -q scripts/collect.py "$d" --exp "$exp" --version demo --notes "synthetic"
done

# Pretend Tayef labeled the baseline failures (random codes, demo only).
uv run -q --with pandas python - <<'PY'
import random, pandas as pd
f = pd.read_csv("demo/data/failures.csv", dtype=str)
rng = random.Random(1)
codes = ["F02","F07","F08","F03","F04","F11","F06","F05","OK"]
w = [6,5,4,3,3,3,2,1,2]
m = f["experiment"] == "E0-baseline"
f.loc[m, "failure_code"] = [rng.choices(codes, w)[0] for _ in range(m.sum())]
f.to_csv("demo/data/failures.csv", index=False)
PY

uv run -q scripts/report.py
uv run -q scripts/make_figures.py --exp E0-baseline --banner "SYNTHETIC DEMO DATA"
echo "Demo done: see demo/figures/ and demo/reports/summary.md"
