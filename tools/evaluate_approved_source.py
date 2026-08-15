"""Evaluate retrieval against the approved PDPC source snapshot."""

from __future__ import annotations

import argparse
import json
import sqlite3
from datetime import date
from pathlib import Path

from legal_gateway.models import SourceKind
from legal_gateway.search import hybrid_search
from legal_gateway.semantic import ChromaSemanticIndex, sentence_transformer_embedding
from legal_gateway.sources import SourceStore

CASES = (
    {
        "id": "pdpc-personal-data-definition",
        "query": "personal data definition identifiable individual",
        "expected_first_passage_id": "sg-pdpc-key-concepts-2021-p012",
    },
    {
        "id": "pdpc-protection-obligation",
        "query": "reasonable security arrangements protect personal data",
        "expected_first_passage_id": "sg-pdpc-key-concepts-2021-p113",
    },
)


def evaluate(database_path: Path, index_path: Path, model_cache_dir: Path) -> int:
    """Run the small, deterministic retrieval gate for the approved source."""
    connection = sqlite3.connect(database_path.resolve(strict=True))
    try:
        store = SourceStore(connection)
        embedding = sentence_transformer_embedding(
            cache_folder=model_cache_dir,
            local_files_only=True,
        )
        semantic_index = ChromaSemanticIndex(index_path.resolve(strict=True), embedding)
        results = []
        for case in CASES:
            passages = hybrid_search(
                store,
                semantic_index,
                query=case["query"],
                jurisdiction="SG",
                as_of=date(2026, 8, 15),
                limit=5,
                source_kinds=(SourceKind.GUIDANCE,),
            )
            actual_ids = [passage.passage_id for passage in passages]
            results.append(
                {
                    "id": case["id"],
                    "passed": bool(actual_ids)
                    and actual_ids[0] == case["expected_first_passage_id"],
                    "actual_passage_ids": actual_ids,
                    "expected_first_passage_id": case["expected_first_passage_id"],
                }
            )
    finally:
        connection.close()

    passed = sum(result["passed"] for result in results)
    summary = {
        "cases": len(results),
        "passed": passed,
        "failed": len(results) - passed,
        "all_passed": passed == len(results),
        "results": results,
    }
    print(json.dumps(summary, indent=2))
    return 0 if summary["all_passed"] else 1


def main() -> int:
    """Parse paths and run the approved-source retrieval evaluation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--index", type=Path, required=True)
    parser.add_argument("--model-cache-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        return evaluate(args.database, args.index, args.model_cache_dir)
    except (OSError, ValueError) as error:
        print(f"approved-source evaluation failed: {error}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
