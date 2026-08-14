"""Validate official-source candidate metadata without downloading legal text."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.parse import urlparse

ALLOWED_HOSTS = {"sso.agc.gov.sg", "pdpc.gov.sg", "www.pdpc.gov.sg"}
REQUIRED_FIELDS = {
    "candidate_id",
    "title",
    "authority",
    "jurisdiction",
    "source_kind",
    "canonical_url",
    "status",
    "usage_note",
}


def validate_candidates(path: Path) -> list[str]:
    """Return metadata findings for one candidate register."""
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return ["candidate register root must be an object"]
    candidates = raw.get("candidates")
    if raw.get("jurisdiction") != "SG" or raw.get("status") != "candidate_only":
        return ["candidate register must be SG and candidate_only"]
    if not isinstance(candidates, list) or not candidates:
        return ["candidate register must contain a non-empty candidates list"]

    findings: list[str] = []
    seen_ids: set[str] = set()
    for candidate in candidates:
        if not isinstance(candidate, dict):
            findings.append("every candidate must be an object")
            continue
        missing = REQUIRED_FIELDS.difference(candidate)
        if missing:
            findings.append(
                f"{candidate.get('candidate_id', '<unknown>')}: missing {sorted(missing)}"
            )
        candidate_id = candidate.get("candidate_id")
        if candidate_id in seen_ids:
            findings.append(f"duplicate candidate_id: {candidate_id}")
        seen_ids.add(candidate_id)
        parsed = urlparse(candidate.get("canonical_url", ""))
        if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
            findings.append(f"{candidate_id}: canonical_url must use an approved HTTPS host")
        if candidate.get("jurisdiction") != "SG":
            findings.append(f"{candidate_id}: jurisdiction must be SG")
        if candidate.get("status") != "pending_human_review":
            findings.append(f"{candidate_id}: status must remain pending_human_review")
        if "passages" in candidate or "content" in candidate:
            findings.append(f"{candidate_id}: candidate register must not contain legal text")
    return findings


def main() -> int:
    """Validate candidate metadata and return a shell-friendly exit code."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    args = parser.parse_args()
    try:
        findings = validate_candidates(args.input.resolve(strict=True))
    except (OSError, ValueError, json.JSONDecodeError) as error:
        print(f"candidate validation failed: {error}")
        return 2
    if findings:
        for finding in findings:
            print(finding)
        return 1
    print(f"source candidate metadata passed: {args.input}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
