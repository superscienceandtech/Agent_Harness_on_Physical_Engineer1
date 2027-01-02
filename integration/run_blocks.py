"""Run the public Blocks workflow with local runtime and verifier checkouts."""

import argparse
import json
from pathlib import Path
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-src", required=True, type=Path)
    parser.add_argument("--verifier-root", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    for path in (root, args.runtime_src, args.verifier_root):
        if not path.is_dir():
            parser.error(f"directory not found: {path}")
        sys.path.insert(0, str(path.resolve()))

    from evaluations.run_public_cases import CASES
    from integration.blocks_workflow import run_blocks_case

    results = [run_blocks_case(case) for case in CASES]
    report = {
        "scope": "Local component run on manually translated public Blocks cases",
        "timing": "Includes plan checking, execution, and state verification on this machine",
        "cases": results,
    }
    output = json.dumps(report, indent=2) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if all(case["passed"] for case in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
