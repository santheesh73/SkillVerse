"""Compare a coached attempt against its original competency baseline."""

from typing import TypedDict

from .evaluation import Report


class Comparison(TypedDict):
    before: int
    after: int | None
    delta: int | None
    competency_id: str
    comparable: bool


def compare_retry(report: Report, retry_report: Report) -> Comparison:
    target = report.retry
    if target is None:
        raise ValueError("The original report does not have a retry target")
    original = next(
        (item for item in report.competencies if item.id == target.competency_id), None
    )
    result = next(
        (item for item in retry_report.competencies if item.id == target.competency_id),
        None,
    )
    after = None
    if (
        original is not None
        and original.score == target.score
        and original.evidence_quality is not None
        and any(
            item.quote and item.quote in target.original for item in original.evidence
        )
        and original.rubric_version == report.rubric_version
        and result is not None
        and result.evidence_quality is not None
        and result.evidence
        and result.rubric_version == retry_report.rubric_version
        and report.rubric_version == retry_report.rubric_version
        and report.source == retry_report.source
    ):
        after = result.score
    return {
        "before": target.score,
        "after": after,
        "delta": after - target.score if after is not None else None,
        "competency_id": target.competency_id,
        "comparable": after is not None,
    }
