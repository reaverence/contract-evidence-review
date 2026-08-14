import hashlib
import json
import os
import sqlite3
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from anyio import run
from mcp.client.stdio import StdioServerParameters, stdio_client
from mcp.shared.memory import create_connected_server_and_client_session

from legal_gateway.llm import FakeModelClient
from legal_gateway.mcp_server import create_server
from legal_gateway.models import Obligation, Passage, SourceDocument, SourceKind
from legal_gateway.service import ReviewService
from legal_gateway.sources import SourceStore


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def _source(source_id: str, kind: SourceKind, title: str) -> SourceDocument:
    return SourceDocument(
        source_id=source_id,
        title=title,
        authority="Synthetic authority",
        jurisdiction="SG",
        source_kind=kind,
        version_label="v1",
        effective_from=date(2026, 1, 1),
        retrieved_at=datetime(2026, 8, 15, tzinfo=timezone.utc),
        content_hash=_hash(source_id),
        usage_note="Synthetic fixture for MCP tests.",
    )


def _passage(passage_id: str, source_id: str, locator: str, text: str) -> Passage:
    return Passage(
        passage_id=passage_id,
        source_id=source_id,
        heading="Synthetic section",
        locator=locator,
        text=text,
        text_hash=_hash(text),
    )


def _payload(result) -> dict:
    structured = getattr(result, "structuredContent", None)
    if structured:
        return structured
    return json.loads(result.content[0].text)


def test_real_mcp_client_calls_tools_and_receives_refusals() -> None:
    async def exercise() -> None:
        connection = sqlite3.connect(":memory:")
        store = SourceStore(connection)
        contract = _source("contract-1", SourceKind.SYNTHETIC_CONTRACT, "Synthetic contract")
        contract_passage = _passage(
            "contract-1-p1",
            contract.source_id,
            "8.2",
            "The vendor must report security incidents to the customer.",
        )
        authority = _source("authority-1", SourceKind.LEGISLATION, "Synthetic authority")
        authority_passage = _passage(
            "authority-1-p1",
            authority.source_id,
            "4",
            "A vendor must report security incidents to the responsible organization.",
        )
        store.add_source(contract, [contract_passage])
        store.add_source(authority, [authority_passage])
        obligation = Obligation(
            obligation_id="obligation-1",
            subject="vendor",
            action="report",
            object="security incidents",
            source_passage_ids=[contract_passage.passage_id],
        )
        service = ReviewService(store, FakeModelClient([obligation]))

        async with create_connected_server_and_client_session(create_server(service)) as session:
            await session.initialize()
            tools = await session.list_tools()
            assert {tool.name for tool in tools.tools} == {
                "search_authorities",
                "review_document_against_requirement",
            }

            search_result = await session.call_tool(
                "search_authorities",
                {
                    "query": "report security incidents",
                    "jurisdiction": "SG",
                    "as_of": "2026-08-15",
                },
            )
            assert search_result.isError is False
            search_payload = _payload(search_result)
            assert search_payload["not_legal_advice"] is True
            assert search_payload["results"][0]["passage_id"] == "authority-1-p1"

            review_result = await session.call_tool(
                "review_document_against_requirement",
                {
                    "document_id": "contract-1",
                    "requirement_text": "report security incidents",
                    "jurisdiction": "SG",
                    "as_of": "2026-08-15",
                },
            )
            assert review_result.isError is False
            assert _payload(review_result)["not_legal_advice"] is True

            unknown_document = await session.call_tool(
                "review_document_against_requirement",
                {
                    "document_id": "not-allow-listed",
                    "requirement_text": "report security incidents",
                    "jurisdiction": "SG",
                    "as_of": "2026-08-15",
                },
            )
            assert unknown_document.isError is True

            contract_search = await session.call_tool(
                "search_authorities",
                {
                    "query": "security incidents",
                    "jurisdiction": "SG",
                    "as_of": "2026-08-15",
                    "source_kinds": ["synthetic_contract"],
                },
            )
            assert contract_search.isError is True

        connection.close()

    run(exercise)


def test_stdio_client_calls_the_real_server_process(tmp_path: Path) -> None:
    database_path = tmp_path / "sources.sqlite3"
    connection = sqlite3.connect(database_path)
    store = SourceStore(connection)
    authority = _source("authority-stdio", SourceKind.GUIDANCE, "Synthetic guidance")
    passage = _passage(
        "authority-stdio-p1",
        authority.source_id,
        "2",
        "A vendor must report security incidents to the responsible organization.",
    )
    store.add_source(authority, [passage])
    connection.close()

    async def exercise() -> None:
        project_root = Path(__file__).resolve().parents[1]
        environment = os.environ.copy()
        environment["PYTHONPATH"] = str(project_root / "src")
        parameters = StdioServerParameters(
            command=sys.executable,
            args=["-m", "legal_gateway.mcp_server", "--database", str(database_path)],
            env=environment,
        )
        async with stdio_client(parameters) as (read_stream, write_stream):
            from mcp import ClientSession

            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                result = await session.call_tool(
                    "search_authorities",
                    {
                        "query": "report security incidents",
                        "jurisdiction": "SG",
                        "as_of": "2026-08-15",
                    },
                )
                assert result.isError is False
                assert _payload(result)["results"][0]["passage_id"] == "authority-stdio-p1"

    run(exercise)
