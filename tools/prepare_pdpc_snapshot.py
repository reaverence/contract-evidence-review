"""Convert the approved PDPC PDF into the project's citeable JSON snapshot."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

import pdfplumber

SOURCE_ID = "sg-pdpc-key-concepts-2021"
SOURCE_URL = (
    "https://www.pdpc.gov.sg/-/media/Files/PDPC/PDF-Files/Advisory-Guidelines/"
    "AG-on-Key-Concepts/Advisory-Guidelines-on-Key-Concepts-in-the-PDPA-1-Oct-2021.pdf"
)


def _sha256_bytes(path: Path) -> str:
    """Return the SHA-256 hash of the exact source artifact."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _normalize_page_text(text: str) -> str:
    """Keep page order while removing extraction-only whitespace noise."""
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    return "\n".join(line for line in lines if line)


def _page_heading(text: str, page_number: int) -> str:
    """Choose a short human-readable heading without changing the source text."""
    ignored_prefixes = (
        "ADVISORY GUIDELINES ON KEY CONCEPTS IN THE PDPA",
        "Issued ",
        "Revised ",
    )
    for line in text.splitlines():
        candidate = line.strip()
        if not candidate or candidate.isdigit():
            continue
        if candidate.startswith(ignored_prefixes):
            continue
        return candidate[:120]
    return f"PDPC guidance page {page_number}"


def build_snapshot(pdf_path: Path, output_path: Path, retrieved_at: str) -> dict:
    """Extract one citeable passage per PDF page into an approved source snapshot."""
    pdf_path = pdf_path.resolve(strict=True)
    passages = []
    with pdfplumber.open(pdf_path) as reader:
        for page_index, page in enumerate(reader.pages, start=1):
            page_text = _normalize_page_text(page.extract_text(x_tolerance=1) or "")
            if not page_text:
                raise ValueError(f"PDF page {page_index} has no extractable text")
            passages.append(
                {
                    "passage_id": f"{SOURCE_ID}-p{page_index:03d}",
                    "source_id": SOURCE_ID,
                    "heading": _page_heading(page_text, page_index),
                    "locator": f"PDF page {page_index}",
                    "text": page_text,
                }
            )

    snapshot_sha256 = _sha256_bytes(pdf_path)
    snapshot = {
        "review_status": "approved",
        "review_record": {
            "reviewer": "Ren (project owner)",
            "reviewed_at": retrieved_at[:10],
            "version_confirmed": (
                "The official PDF cover states issued 23 September 2013 and revised 1 October "
                "2021; the exact downloaded artifact is recorded by snapshot_sha256."
            ),
            "usage_confirmed": (
                "Approved for this public, non-commercial educational portfolio demo under the "
                "PDPC Terms and Conditions, with the required source notice and terms link."
            ),
            "effective_date_confirmed": (
                "No separate legal effective date is stated on the cover; 2021-10-01 is used as "
                "the document revision/as-of date and is not asserted as a separate legal "
                "effect date."
            ),
        },
        "source": {
            "source_id": SOURCE_ID,
            "title": "Advisory Guidelines on Key Concepts in the PDPA",
            "authority": "Personal Data Protection Commission Singapore",
            "jurisdiction": "SG",
            "source_url": SOURCE_URL,
            "source_kind": "guidance",
            "version_label": "Revised 1 October 2021",
            "effective_from": "2021-10-01",
            "retrieved_at": retrieved_at,
            "snapshot_sha256": snapshot_sha256,
            "usage_note": (
                "Public educational portfolio snapshot under the PDPC Terms and Conditions; "
                "see SOURCE_NOTICES.md for attribution and no-endorsement boundary."
            ),
        },
        "passages": passages,
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return snapshot


def _build_parser() -> argparse.ArgumentParser:
    """Build the command-line parser."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pdf", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--retrieved-at", required=True)
    return parser


def main() -> int:
    """Prepare the approved source snapshot."""
    args = _build_parser().parse_args()
    try:
        snapshot = build_snapshot(args.pdf, args.output, args.retrieved_at)
    except (OSError, ValueError) as error:
        print(f"snapshot preparation failed: {error}")
        return 2
    print(f"prepared {len(snapshot['passages'])} passages")
    print(f"snapshot SHA-256: {snapshot['source']['snapshot_sha256']}")
    print(f"wrote {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
