# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml"]
# ///
"""Creates FAKE eval/run.py outputs to test the toolkit before real runs exist.

Every number here is random. Figures made from it are stamped
"SYNTHETIC DEMO DATA". Never use them in the Writeup.

Run the whole demo with:  bash demo/run_demo.sh
"""

from __future__ import annotations

import json
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
import common  # noqa: E402

HERE = pathlib.Path(__file__).resolve().parent
CONFIGS = [  # (experiment, model, mean-score shift, token multiplier)
    ("E0-baseline", "google-cloud/gemini-3.8-flash", 0.00, 1.0),
    ("E1-retrieval", "google-cloud/gemini-3.8-flash", 0.05, 1.3),
    ("E3-verifier", "google-cloud/gemini-3.8-flash", 0.09, 1.6),
    ("E4-repair", "google-cloud/gemini-3.8-flash", 0.10, 2.4),
    ("E0-baseline", "google-cloud/glm-5.2", -0.04, 1.1),
    ("E3-verifier", "google-cloud/glm-5.2", 0.04, 1.8),
]


def main() -> None:
    rng = random.Random(7)
    dev = common.load_dev_set(common.DEFAULT_PLE_REPO)
    base = {tid: rng.uniform(0.05, 0.6) for tid in dev}
    runs = HERE / "runs"
    for exp, model, shift, mult in CONFIGS:
        tasks = []
        for tid in dev:
            s = min(1.0, max(0.0, base[tid] + shift + rng.gauss(0, 0.06)))
            inp = int(rng.uniform(0.4e6, 2.5e6) * mult)
            tasks.append({"id": tid, "score": round(s, 4), "reward": s, "measured": True,
                          "status": "ok", "kind": "ok", "seconds": rng.uniform(600, 7200),
                          "tokens": {"input": inp, "cache": int(inp * 0.5), "output": int(inp * 0.04)}})
        name = f"demo-{exp}-{model.split('/')[-1]}"
        d = runs / name
        d.mkdir(parents=True, exist_ok=True)
        (d / "results.json").write_text(json.dumps({
            "submission": "demo", "model": model, "score": sum(t["score"] for t in tasks) / len(tasks),
            "complete": True, "unmeasured": [], "judge_model": "claude-opus-5-5",
            "date": "2026-12-16T00:00:00Z", "tasks": tasks}, indent=2))
        print(d)


if __name__ == "__main__":
    main()
