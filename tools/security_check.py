"""Run lightweight repository security checks without contacting external services."""

from __future__ import annotations

import argparse
import re
import subprocess
from pathlib import Path

SECRET_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bsk-[A-Za-z0-9]{20,}\b"),
    re.compile(r"(?i)(?:password|secret|token|api[_-]?key)\s*[:=]\s*['\"][^'\"]{20,}['\"]"),
)
REQUIRED_IGNORES = (".env", "data/runtime/")


def _tracked_files(root: Path) -> list[Path]:
    """Return tracked files so ignored runtime artifacts are out of scope."""
    result = subprocess.run(
        ["git", "ls-files"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return [root / line for line in result.stdout.splitlines() if line]


def check_repository(root: Path) -> list[str]:
    """Return security findings without printing sensitive line contents."""
    findings: list[str] = []
    gitignore = (root / ".gitignore").read_text(encoding="utf-8")
    for required in REQUIRED_IGNORES:
        if required not in gitignore:
            findings.append(f".gitignore is missing required ignore: {required}")

    for path in _tracked_files(root):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for line_number, line in enumerate(text.splitlines(), start=1):
            if any(pattern.search(line) for pattern in SECRET_PATTERNS):
                findings.append(
                    f"possible secret pattern in {path.relative_to(root)}:{line_number}"
                )
    return findings


def main() -> int:
    """Run the repository checks and return a shell-friendly exit code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    findings = check_repository(root)
    if findings:
        for finding in findings:
            print(finding)
        return 1
    print(f"security check passed: {len(_tracked_files(root))} tracked files scanned")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
