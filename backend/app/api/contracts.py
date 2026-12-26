from typing import Literal

from pydantic import BaseModel, Field, field_validator

Language = Literal["en-IN", "ta-IN"]


class SessionStart(BaseModel):
    scenario_id: str = Field(min_length=1, max_length=100)
    practice_language: Language = "en-IN"
    coaching_language: Language = "ta-IN"


class TurnInput(BaseModel):
    text: str = Field(min_length=1, max_length=4000)
    request_id: str = Field(min_length=1, max_length=128)

    @field_validator("text")
    @classmethod
    def strip_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("A reply is required")
        return value


class TurnView(BaseModel):
    id: str
    role: Literal["learner", "character"]
    text: str


class SessionView(SessionStart):
    id: str
    status: Literal["active", "evaluating", "completed"]
    turns: list[TurnView]
    objectives: list[str]
    persona: str
    title: str
    max_turns: int
    min_turns: int
    hint: str
    persona_title: str


class TurnResult(BaseModel):
    session: SessionView
    audio: str | None = None
    warning: str | None = None


class ReplayStart(BaseModel):
    session_id: str


class SpeechInput(BaseModel):
    turn_id: str | None = None


class SpeechResult(BaseModel):
    audio: str | None


class SkillView(BaseModel):
    id: str
    title: str
    description: str


class ScenarioView(SkillView):
    skill_id: str
    objectives: list[str]
    persona: str
    difficulty: str
    min_turns: int
    max_turns: int


class ReplayComparison(BaseModel):
    before: int
    after: int | None
    delta: int | None
    competency_id: str
    comparable: bool


class ReplayView(BaseModel):
    id: str
    competency_id: str
    prompt: str
    original: str
    score: int
    exercise: str
    retry_score: int | None = None
    feedback: str | None = None
    response: str | None = None
    comparison: ReplayComparison | None = None


class HealthView(BaseModel):
    status: Literal["ok"]
    mode: Literal["live", "demo"]


class DemoAccess(BaseModel):
    token: str


class EvaluationStatus(BaseModel):
    state: Literal["pending", "running", "retryable_failure", "completed"]
    attempts: int


class ProfilePatch(BaseModel):
    goal: str | None = Field(default=None, max_length=500)
    practice_language: Language | None = None
    coaching_language: Language | None = None


class LearnerProfile(BaseModel):
    goal: str = ""
    practice_language: Language = "en-IN"
    coaching_language: Language = "ta-IN"
