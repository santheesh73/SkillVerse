"""Validated, configuration-driven learning content."""

import re
from pathlib import Path
from typing import Annotated, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Language = Literal["en-IN", "ta-IN"]
Identifier = Annotated[str, StringConstraints(pattern=r"^[a-z0-9]+(?:[-_][a-z0-9]+)*$")]
Nonempty = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Localized = dict[Language, Nonempty]
Difficulty = Annotated[int, Field(ge=1, le=5)]
Score = Literal[0, 25, 50, 75, 100]
SCORE_LEVELS: tuple[Score, ...] = (0, 25, 50, 75, 100)


class PackModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Languages(PackModel):
    practice: list[Language] = Field(min_length=1)
    coaching: list[Language] = Field(min_length=1)

    @model_validator(mode="after")
    def unique_languages(self) -> "Languages":
        if len(set(self.practice)) != len(self.practice) or len(
            set(self.coaching)
        ) != len(self.coaching):
            raise ValueError("Language lists cannot contain duplicates")
        return self


class Competency(PackModel):
    id: Identifier
    title: Nonempty
    description: Nonempty
    prerequisites: list[Identifier] = Field(default_factory=list)


class Persona(PackModel):
    id: Identifier
    name: Nonempty
    title: Nonempty
    instruction: Nonempty


class Scenario(PackModel):
    id: Identifier
    title: Nonempty
    description: Nonempty
    persona_id: Identifier
    competency_ids: list[Identifier] = Field(min_length=1)
    objectives: dict[Language, list[Nonempty]]
    openings: Localized
    followups: dict[Language, list[Nonempty]]
    closings: Localized
    hints: Localized
    min_turns: int = Field(ge=1, le=8)
    max_turns: int = Field(ge=1, le=8)
    difficulty: Difficulty
    completion_condition: Nonempty

    @model_validator(mode="after")
    def validate_sequence(self) -> "Scenario":
        if self.min_turns > self.max_turns:
            raise ValueError("Minimum turns cannot exceed maximum turns")
        if len(self.competency_ids) != len(set(self.competency_ids)):
            raise ValueError("Scenario competency IDs must be distinct")
        if any(len(lines) < self.max_turns - 1 for lines in self.followups.values()):
            raise ValueError("Scripted demo needs enough follow-up questions")
        return self


class Criteria(PackModel):
    weight: int = Field(gt=0, le=100)
    anchors: dict[int, Nonempty]
    coaching: Localized
    exercise: Localized
    example: Localized
    demo_evidence_patterns: list[Nonempty] = Field(default_factory=list, max_length=3)

    @model_validator(mode="after")
    def validate_anchors(self) -> "Criteria":
        if set(self.anchors) != set(SCORE_LEVELS):
            raise ValueError(
                "Each competency requires anchors for 0, 25, 50, 75 and 100"
            )
        for pattern in self.demo_evidence_patterns:
            try:
                re.compile(pattern)
            except re.error as error:
                raise ValueError("Invalid demo evidence pattern") from error
        return self


class Rubric(PackModel):
    version: Identifier
    criteria: dict[Identifier, Criteria] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_weights(self) -> "Rubric":
        if sum(item.weight for item in self.criteria.values()) != 100:
            raise ValueError("Rubric weights must total 100")
        return self


class Prompts(PackModel):
    roleplay: Nonempty
    evaluation: Nonempty


class SkillPack(PackModel):
    id: Identifier
    version: Annotated[str, StringConstraints(pattern=r"^\d+\.\d+\.\d+$")]
    name: Nonempty
    description: Nonempty
    languages: Languages
    competencies: dict[Identifier, Competency] = Field(min_length=1)
    personas: dict[Identifier, Persona] = Field(min_length=1)
    scenarios: dict[Identifier, Scenario] = Field(min_length=1)
    rubric: Rubric
    prompts: Prompts

    @model_validator(mode="after")
    def validate_references(self) -> "SkillPack":
        for entries in (self.competencies, self.personas, self.scenarios):
            if any(key != value.id for key, value in entries.items()):
                raise ValueError("Content keys must match their record IDs")

        competency_ids = set(self.competencies)
        if set(self.rubric.criteria) != competency_ids:
            raise ValueError("Rubric competency IDs must match the skill pack")
        self._validate_prerequisites()
        for scenario in self.scenarios.values():
            if scenario.persona_id not in self.personas:
                raise ValueError(f"Unknown scenario persona: {scenario.persona_id}")
            if not set(scenario.competency_ids) <= competency_ids:
                raise ValueError(f"Unknown scenario competency in {scenario.id}")
            for translations in (
                scenario.objectives,
                scenario.openings,
                scenario.followups,
                scenario.closings,
                scenario.hints,
            ):
                if not set(self.languages.practice) <= set(translations):
                    raise ValueError(f"Missing practice translation in {scenario.id}")
            if any(not objectives for objectives in scenario.objectives.values()):
                raise ValueError(f"Missing objectives in {scenario.id}")
        for criteria in self.rubric.criteria.values():
            for translations in (
                criteria.coaching,
                criteria.exercise,
                criteria.example,
            ):
                if not set(self.languages.coaching) <= set(translations):
                    raise ValueError("Missing coaching translation in rubric")
        return self

    def _validate_prerequisites(self) -> None:
        visited: set[str] = set()
        visiting: set[str] = set()

        def visit(competency_id: str) -> None:
            if competency_id in visited:
                return
            if competency_id in visiting:
                raise ValueError("Competency prerequisites contain a cycle")
            if competency_id not in self.competencies:
                raise ValueError(f"Unknown prerequisite: {competency_id}")
            visiting.add(competency_id)
            prerequisites = self.competencies[competency_id].prerequisites
            if len(set(prerequisites)) != len(prerequisites):
                raise ValueError(f"Duplicate prerequisite for {competency_id}")
            for prerequisite in prerequisites:
                visit(prerequisite)
            visiting.remove(competency_id)
            visited.add(competency_id)

        for competency_id in self.competencies:
            visit(competency_id)


def _read_yaml(path: Path) -> object:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_skill_packs(root: Path) -> dict[str, SkillPack]:
    packs: dict[str, SkillPack] = {}
    scenario_ids: set[str] = set()
    for manifest_file in sorted(root.glob("*/manifest.yaml")):
        directory = manifest_file.parent
        manifest = _read_yaml(manifest_file)
        if not isinstance(manifest, dict):
            raise TypeError(f"Manifest must contain a mapping: {manifest_file}")
        pack = SkillPack.model_validate(
            {
                **manifest,
                **{
                    category: _read_yaml(directory / f"{category}.yaml")
                    for category in ("competencies", "personas", "scenarios")
                },
                "rubric": _read_yaml(directory / "rubrics.yaml"),
                "prompts": {
                    name: (directory / "prompts" / f"{name}.txt").read_text(
                        encoding="utf-8"
                    )
                    for name in ("roleplay", "evaluation")
                },
            }
        )
        if pack.id in packs:
            raise ValueError(f"Duplicate skill pack ID: {pack.id}")
        if scenario_ids.intersection(pack.scenarios):
            raise ValueError(f"Duplicate scenario ID in {pack.id}")
        scenario_ids.update(pack.scenarios)
        packs[pack.id] = pack
    if not packs:
        raise ValueError(f"No skill packs found under {root}")
    return packs
