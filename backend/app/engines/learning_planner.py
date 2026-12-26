"""Deterministic challenge selection from evidence and prerequisites."""

from collections.abc import Mapping

from pydantic import BaseModel

from .mastery import MasteryRow
from .skill_graph import available_competencies
from .skill_pack import SkillPack


class Plan(BaseModel):
    title: str
    description: str
    scenario_id: str
    competency_id: str
    difficulty: int


def plan_next(pack: SkillPack, previous: Mapping[str, MasteryRow]) -> Plan:
    scores = {key: row.score for key, row in previous.items()}
    offered = {
        key for scenario in pack.scenarios.values() for key in scenario.competency_ids
    }
    available = [key for key in available_competencies(pack, scores) if key in offered]
    competency_id = min(
        available or sorted(offered),
        key=lambda key: (
            scores.get(key) is not None and (scores.get(key) or 0) >= 50,
            scores.get(key) if scores.get(key) is not None else 25,
            -pack.rubric.criteria[key].weight,
        ),
    )
    competency = pack.competencies[competency_id]
    proficiency = previous.get(competency_id)
    observed = proficiency.score if proficiency else None
    challenge_ready = bool(
        proficiency
        and proficiency.attempts >= 2
        and observed is not None
        and observed >= 75
    )
    related_scenarios = [
        scenario
        for scenario in pack.scenarios.values()
        if competency_id in scenario.competency_ids
    ]
    scenario = min(related_scenarios, key=lambda item: item.difficulty)
    difficulty = min(scenario.difficulty + int(challenge_ready), 5)
    description = (
        f"Gather evidence for {competency.title.lower()}. {competency.description}"
        if observed is None
        else f"Build on your {observed:g}/100 assessment in {competency.title.lower()}. "
        f"{competency.description}"
    )
    return Plan(
        title=scenario.title,
        description=description,
        scenario_id=scenario.id,
        competency_id=competency_id,
        difficulty=difficulty,
    )
