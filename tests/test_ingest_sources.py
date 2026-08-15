import json
import shutil
import sqlite3
from datetime import date
from pathlib import Path

import pytest

from legal_gateway.models import SourceKind
from legal_gateway.search import search_passages
from legal_gateway.sources import SourceStore
from tools.ingest_sources import ingest_directory

FIXTURE_DIR = Path(__file__).parents[1] / "data" / "fixtures"


def test_ingestion_builds_persistent_database_and_manifest(tmp_path: Path) -> None:
    database_path = tmp_path / "runtime" / "sources.sqlite3"
    manifest_path = tmp_path / "runtime" / "source-manifest.json"

    entries = ingest_directory(FIXTURE_DIR, database_path, manifest_path)

    assert database_path.exists()
    assert manifest_path.exists()
    assert {entry["source_id"] for entry in entries} == {
        "synthetic-vendor-contract-v1",
        "synthetic-requirement-v1",
    }
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert manifest["jurisdiction"] == "SG"
    assert all(entry["content_hash"] for entry in manifest["sources"])

    connection = sqlite3.connect(database_path)
    store = SourceStore(connection)
    results = search_passages(
        store,
        "report security incidents",
        jurisdiction="SG",
        as_of=date(2026, 8, 15),
        source_kinds=(SourceKind.SYNTHETIC_POLICY,),
    )
    assert [passage.passage_id for passage in results] == ["synthetic-requirement-v1-p1"]
    connection.close()


def test_ingestion_rejects_non_singapore_source(tmp_path: Path) -> None:
    input_dir = tmp_path / "fixtures"
    input_dir.mkdir()
    source = {
        "source": {
            "source_id": "philippines-source",
            "title": "Out-of-scope fixture",
            "authority": "Synthetic fixture",
            "jurisdiction": "PH",
            "source_kind": "synthetic_policy",
            "version_label": "v1",
            "effective_from": "2026-01-01",
            "retrieved_at": "2026-08-15T00:00:00+00:00",
            "usage_note": "Out-of-scope test fixture"
        },
        "passages": [
            {
                "passage_id": "philippines-source-p1",
                "source_id": "philippines-source",
                "heading": "Scope",
                "locator": "1",
                "text": "This source must not enter the Singapore corpus."
            }
        ]
    }
    (input_dir / "out_of_scope.json").write_text(json.dumps(source), encoding="utf-8")

    with pytest.raises(ValueError, match="Singapore"):
        ingest_directory(input_dir, tmp_path / "sources.sqlite3", tmp_path / "manifest.json")


def test_ingestion_refuses_existing_database(tmp_path: Path) -> None:
    database_path = tmp_path / "sources.sqlite3"
    database_path.write_text("do not overwrite", encoding="utf-8")

    with pytest.raises(FileExistsError, match="already exists"):
        ingest_directory(FIXTURE_DIR, database_path, tmp_path / "manifest.json")


def test_content_hash_changes_when_snapshot_content_changes(tmp_path: Path) -> None:
    first_input = tmp_path / "first"
    second_input = tmp_path / "second"
    first_input.mkdir()
    second_input.mkdir()
    shutil.copy(FIXTURE_DIR / "vendor_contract.json", first_input / "vendor_contract.json")
    shutil.copy(FIXTURE_DIR / "vendor_contract.json", second_input / "vendor_contract.json")

    changed_path = second_input / "vendor_contract.json"
    changed = json.loads(changed_path.read_text(encoding="utf-8"))
    changed["passages"][0]["text"] += " The vendor must contact the incident lead."
    changed_path.write_text(json.dumps(changed), encoding="utf-8")

    first_entries = ingest_directory(
        first_input,
        tmp_path / "first.sqlite3",
        tmp_path / "first-manifest.json",
    )
    second_entries = ingest_directory(
        second_input,
        tmp_path / "second.sqlite3",
        tmp_path / "second-manifest.json",
    )

    assert first_entries[0]["content_hash"] != second_entries[0]["content_hash"]


def test_real_source_snapshot_requires_approval_record(tmp_path: Path) -> None:
    input_dir = tmp_path / "real-source"
    input_dir.mkdir()
    source = {
        "source": {
            "source_id": "real-looking-source",
            "title": "Synthetic legal-looking source",
            "authority": "Synthetic authority",
            "jurisdiction": "SG",
            "source_url": "https://sso.agc.gov.sg/Act/PDPA2012",
            "source_kind": "legislation",
            "version_label": "candidate",
            "effective_from": "2026-01-01",
            "retrieved_at": "2026-08-15T00:00:00+00:00",
            "usage_note": "Synthetic test only",
        },
        "passages": [
            {
                "passage_id": "real-looking-source-p1",
                "source_id": "real-looking-source",
                "heading": "Synthetic section",
                "locator": "1",
                "text": "Synthetic text",
            }
        ],
    }
    (input_dir / "source.json").write_text(json.dumps(source), encoding="utf-8")

    with pytest.raises(ValueError, match="review_status"):
        ingest_directory(input_dir, tmp_path / "sources.sqlite3", tmp_path / "manifest.json")


def test_approved_real_source_records_review_status(tmp_path: Path) -> None:
    input_dir = tmp_path / "approved-source"
    input_dir.mkdir()
    source = {
        "review_status": "approved",
        "review_record": {
            "reviewer": "Ren",
            "reviewed_at": "2026-08-15",
            "version_confirmed": True,
            "usage_confirmed": True,
            "effective_date_confirmed": True,
        },
        "source": {
            "source_id": "approved-looking-source",
            "title": "Synthetic approved legal-looking source",
            "authority": "Synthetic authority",
            "jurisdiction": "SG",
            "source_url": "https://sso.agc.gov.sg/Act/PDPA2012",
            "source_kind": "legislation",
            "version_label": "candidate",
            "effective_from": "2026-01-01",
            "retrieved_at": "2026-08-15T00:00:00+00:00",
            "snapshot_sha256": "abc123",
            "usage_note": "Synthetic test only",
        },
        "passages": [
            {
                "passage_id": "approved-looking-source-p1",
                "source_id": "approved-looking-source",
                "heading": "Synthetic section",
                "locator": "1",
                "text": "Synthetic text",
            }
        ],
    }
    (input_dir / "source.json").write_text(json.dumps(source), encoding="utf-8")

    entries = ingest_directory(input_dir, tmp_path / "sources.sqlite3", tmp_path / "manifest.json")

    assert entries[0]["review_status"] == "approved"
    connection = sqlite3.connect(tmp_path / "sources.sqlite3")
    assert SourceStore(connection).get_source("approved-looking-source").snapshot_sha256 == "abc123"
    connection.close()
