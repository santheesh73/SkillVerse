"""Owner-scoped learning projections over finalized assessment records."""

from collections.abc import Iterable, Mapping, Sequence
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel

from .evaluation import Report
from .mastery import LEARNING_WEIGHT, MasteryRow, mastery_rows, update_mastery
from .skill_graph import available_competencies
from .skill_pack import SkillPack

MASTERY_POLICY_VERSION = "strong-unassisted-v1"


class MasteryEvent(BaseModel):
    session_id: str
    scenario_id: str
    competency_id: str
    skill_pack_version: str | None
    rubric_version: str
    policy_version: str
    evaluated_at: datetime | None
    evidence_turn_ids: list[str]
    input_score: int
    previous_score: float | None
    new_score: float
    effective_weight: float
    assessment_count: int


class MasteryHistory(BaseModel):
    skill_id: str
    rubric_version: str
    mastery: list[MasteryRow]
    events: list[MasteryEvent]


class CompetencyNode(BaseModel):
    id: str
    label: str
    description: str
    mastery: float | None
    assessment_count: int
    status: Literal["unassessed", "developing", "demonstrated"]
    prerequisites_ready: bool
    scenario_ids: list[str]


class PrerequisiteEdge(BaseModel):
    prerequisite_id: str
    competency_id: str


class SkillGraph(BaseModel):
    skill_id: str
    skill_pack_version: str
    rubric_version: str
    nodes: list[CompetencyNode]
    edges: list[PrerequisiteEdge]


def project_mastery(
    pack: SkillPack,
    records: Iterable[Mapping[str, Any]],
) -> MasteryHistory:
    """Fold finalized reports in repository order and explain each accepted update."""
    previous: dict[str, MasteryRow] = {}
    events: list[MasteryEvent] = []
    seen: set[str] = set()
    for record in records:
        session = record["session"]
        session_id = session["id"]
        scenario_id = session["scenario_id"]
        raw_report = record.get("report")
        if (
            session["status"] != "completed"
            or not raw_report
            or scenario_id not in pack.scenarios
            or session_id in seen
        ):
            continue
        seen.add(session_id)
        report = Report.model_validate(raw_report)
        updated = update_mastery(pack, previous, report)
        for result in report.competencies:
            before = previous.get(result.id)
            after = updated.get(result.id)
            if (
                result.score is None
                or after is None
                or after.score is None
                or after.attempts == (before.attempts if before else 0)
            ):
                continue
            previous_score = before.score if before else None
            events.append(
                MasteryEvent(
                    session_id=session_id,
                    scenario_id=scenario_id,
                    competency_id=result.id,
                    skill_pack_version=record.get("pack_version"),
                    rubric_version=report.rubric_version,
                    policy_version=MASTERY_POLICY_VERSION,
                    evaluated_at=record.get("evaluated_at"),
                    evidence_turn_ids=list(
                        dict.fromkeys(item.turn_id for item in result.evidence)
                    ),
                    input_score=result.score,
                    previous_score=previous_score,
                    new_score=after.score,
                    effective_weight=1.0 if previous_score is None else LEARNING_WEIGHT,
                    assessment_count=after.attempts,
                )
            )
        previous = updated
    return MasteryHistory(
        skill_id=pack.id,
        rubric_version=pack.rubric.version,
        mastery=mastery_rows(pack, previous),
        events=events,
    )


def project_skill_graph(
    pack: SkillPack,
    mastery: Sequence[MasteryRow],
) -> SkillGraph:
    """Join the validated prerequisite graph to one learner's mastery."""
    rows = mastery_rows(pack, {row.id: row for row in mastery})
    available = set(available_competencies(pack, {row.id: row.score for row in rows}))
    nodes = []
    edges = []
    for row in rows:
        competency = pack.competencies[row.id]
        status: Literal["unassessed", "developing", "demonstrated"] = "unassessed"
        if row.score is not None:
            status = (
                "demonstrated"
                if row.score >= 75 and row.attempts >= 2
                else "developing"
            )
        nodes.append(
            CompetencyNode(
                id=row.id,
                label=row.title,
                description=competency.description,
                mastery=row.score,
                assessment_count=row.attempts,
                status=status,
                prerequisites_ready=row.id in available,
                scenario_ids=[
                    scenario.id
                    for scenario in pack.scenarios.values()
                    if row.id in scenario.competency_ids
                ],
            )
        )
        edges.extend(
            PrerequisiteEdge(prerequisite_id=prerequisite, competency_id=row.id)
            for prerequisite in competency.prerequisites
        )
    return SkillGraph(
        skill_id=pack.id,
        skill_pack_version=pack.version,
        rubric_version=pack.rubric.version,
        nodes=nodes,
        edges=edges,
    )
