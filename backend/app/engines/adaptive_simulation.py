"""Bounded interview progression and provider-independent roleplay."""

import json
from collections.abc import Sequence
from typing import Annotated, Literal, Protocol

from pydantic import BaseModel, Field, StringConstraints

from .skill_pack import Language, Scenario, SkillPack


class TextProvider(Protocol):
    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        schema: dict | None = None,
        max_tokens: int = 1000,
    ) -> str: ...


class Turn(BaseModel):
    id: str = Field(min_length=1)
    role: Literal["learner", "character"]
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


TurnInput = Turn | dict


def normalize_turns(turns: Sequence[TurnInput]) -> list[Turn]:
    result = [Turn.model_validate(turn) for turn in turns]
    if len({turn.id for turn in result}) != len(result):
        raise ValueError("Transcript contains duplicate turn IDs")
    return result


def opening(scenario: Scenario, language: Language) -> str:
    return scenario.openings[language]


async def roleplay(
    provider: TextProvider | None,
    pack: SkillPack,
    scenario: Scenario,
    turns: Sequence[TurnInput],
    language: Language,
    difficulty: int = 1,
) -> str:
    if language not in pack.languages.practice:
        raise ValueError("Unsupported practice language")
    transcript = normalize_turns(turns)
    learner_turns = sum(turn.role == "learner" for turn in transcript)
    if not learner_turns:
        return opening(scenario, language)
    if learner_turns >= scenario.max_turns:
        return scenario.closings[language]
    if provider is None:
        return scenario.followups[language][learner_turns - 1]

    persona = pack.personas[scenario.persona_id]
    system = (
        f"{pack.prompts.roleplay}\n"
        f"Persona: {persona.name}, {persona.title}. {persona.instruction}\n"
        f"Scenario: {scenario.title}. {scenario.description}\n"
        f"Objectives: {', '.join(scenario.objectives[language])}\n"
        f"Practice language: {language}. Difficulty: {difficulty}/5. "
        "At higher levels, ask for clearer justification and measurable outcomes. "
        "For spoken delivery, ask one direct follow-up in one short sentence. "
        "Skip recap and filler. Aim for 15 words or fewer."
    )
    reply = await provider.complete(
        [
            {"role": "system", "content": system},
            {
                "role": "user",
                "content": json.dumps(
                    [turn.model_dump() for turn in transcript], ensure_ascii=False
                ),
            },
        ],
        max_tokens=120,
    )
    reply = reply.strip()
    if not reply or len(reply) > 650:
        raise ValueError("Interviewer response is empty or exceeds the turn limit")
    return reply
