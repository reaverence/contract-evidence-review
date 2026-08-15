"""Run the deterministic legal-review evaluation and optionally save its report."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from legal_gateway.evaluation import build_evaluation_report


def main() -> int:
    """Parse paths, print the report, and return a shell-friendly status code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--cases",
        type=Path,
        default=Path("data/evaluation/cases.json"),
    )
    parser.add_argument(
        "--report",
        type=Path,
        help="also write the JSON report to this path",
    )
    args = parser.parse_args()
    try:
        report = build_evaluation_report(args.cases.resolve(strict=True))
        payload = report.model_dump(mode="json")
        if args.report:
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError) as error:
        print(f"evaluation failed: {error}")
        return 2
    print(json.dumps(payload, indent=2))
    return 0 if report.all_passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
