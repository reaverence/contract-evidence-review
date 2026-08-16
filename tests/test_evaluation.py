from pathlib import Path

from legal_gateway.evaluation import build_evaluation_report


def test_evaluation_report_covers_categories_and_review_audit_fields() -> None:
    report = build_evaluation_report(Path("data/evaluation/cases.json"))

    assert report.cases == 30
    assert report.passed == 30
    assert report.failed == 0
    assert report.pass_rate == 1.0
    assert report.all_passed is True
    assert {category.category for category in report.categories} == {
        "supported",
        "evidence_gap",
        "scope_refusal",
        "retrieval_scope",
        "source_safety",
        "retrieval_support",
        "retrieval_gap",
        "input_boundary",
    }

    supported = next(result for result in report.results if result.id == "review-supported")
    assert supported.accepted_evidence_count == 1
    assert supported.authority_source_count == 1

    incomplete = next(
        result for result in report.results if result.id == "review-missing-evidence"
    )
    assert incomplete.actual_status == "incomplete"
    assert incomplete.accepted_evidence_count == 0
