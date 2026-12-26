"""Explainable mastery from repeated, independent assessment evidence."""

from collections.abc import Mapping

from pydantic import BaseModel, Field

from .evaluation import Report
from .skill_pack import SkillPack

LEARNING_WEIGHT = 0.35


class MasteryRow(BaseModel):
    id: str
    title: str
    score: float | None = Field(default=None, ge=0, le=100)
    attempts: int = Field(default=0, ge=0)
    prerequisites: list[str] = Field(default_factory=list)


def mastery_rows(
    pack: SkillPack, previous: Mapping[str, MasteryRow]
) -> list[MasteryRow]:
    rows = []
    for competency in pack.competencies.values():
        stored = previous.get(competency.id)
        rows.append(
            MasteryRow(
                id=competency.id,
                title=competency.title,
                score=stored.score if stored else None,
                attempts=stored.attempts if stored else 0,
                prerequisites=competency.prerequisites,
            )
        )
    return rows


def update_mastery(
    pack: SkillPack,
    previous: Mapping[str, MasteryRow],
    report: Report,
    *,
    coached: bool = False,
) -> dict[str, MasteryRow]:
    """Call once inside the finalized, idempotent assessment transaction."""
    updated = {row.id: row for row in mastery_rows(pack, previous)}
    if (
        coached
        or report.source != "sarvam"
        or report.rubric_version != pack.rubric.version
    ):
        return updated
    for result in report.competencies:
        if (
            result.id not in updated
            or result.evidence_quality != "strong"
            or result.score is None
            or not result.evidence
        ):
            continue
        row = updated[result.id]
        score = float(result.score)
        if row.score is not None:
            score = (1 - LEARNING_WEIGHT) * row.score + LEARNING_WEIGHT * score
        updated[result.id] = row.model_copy(
            update={"score": round(score, 2), "attempts": row.attempts + 1}
        )
    return updated
