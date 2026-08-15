"""Build and run the complete local portfolio demo."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from build_demo_runtime import build_demo_runtime
from demo_smoke import run_smoke


def main() -> int:
    """Build the demo runtime and exercise its local boundaries."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", action="store_true")
    parser.add_argument("--model", default="qwen2.5:3b")
    parser.add_argument("--timeout-seconds", type=int, default=90)
    args = parser.parse_args()
    try:
        runtime = build_demo_runtime(rebuild=args.rebuild)
        smoke = run_smoke(
            Path(runtime["database"]),
            Path(runtime["index"]),
            Path("data/runtime/pdpc-embedding-cache"),
            model=args.model,
            timeout_seconds=args.timeout_seconds,
        )
    except (FileExistsError, FileNotFoundError, OSError, RuntimeError, ValueError) as error:
        print(f"demo failed: {error}")
        return 2
    print(json.dumps({"runtime": runtime, "smoke": smoke}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
