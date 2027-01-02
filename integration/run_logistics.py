"""Run public Logistics cases with local runtime and verifier checkouts."""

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
    for path in (Path(__file__).resolve().parents[1], args.runtime_src, args.verifier_root):
        if not path.is_dir():
            parser.error(f"directory not found: {path}")
        sys.path.insert(0, str(path.resolve()))

    from evaluations.run_logistics_case import make_instance_1, make_instance_2
    from integration.logistics_workflow import run_logistics_case

    results = [run_logistics_case(make()) for make in (make_instance_1, make_instance_2)]
    output = json.dumps({
        "scope": "Local component run on manually translated public Logistics cases",
        "timing": "Includes plan checking, execution, and state verification on this machine",
        "cases": results,
    }, indent=2) + "\n"
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    print(output, end="")
    return 0 if all(case["passed"] for case in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
