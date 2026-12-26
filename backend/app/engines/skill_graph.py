"""Prerequisite navigation shared by competency views and planning."""

from collections.abc import Mapping

from .skill_pack import SkillPack


def available_competencies(
    pack: SkillPack, proficiency: Mapping[str, float | None], threshold: float = 50
) -> list[str]:
    return [
        competency.id
        for competency in pack.competencies.values()
        if all(
            (proficiency.get(prerequisite) or 0) >= threshold
            for prerequisite in competency.prerequisites
        )
    ]
