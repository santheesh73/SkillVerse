"""Score only anchored judgments with verifiable learner evidence."""

import json
import re
from collections.abc import Sequence
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .adaptive_simulation import TextProvider, Turn, TurnInput, normalize_turns
from .skill_pack import Language, Scenario, Score, SkillPack

_MIN_LIVE_COVERAGE_PERCENT = 50
_TAMIL_LETTER = re.compile(r"[அ-ஹ]")
_LATIN_LETTER = re.compile(r"[A-Za-z]")
_INSUFFICIENT_EVIDENCE: dict[Language, str] = {
    "en-IN": "There is not enough verified evidence to score this competency.",
    "ta-IN": "இந்தத் திறனை மதிப்பிடப் போதுமான சரிபார்க்கப்பட்ட ஆதாரம் இல்லை.",
}


def _matches_language(text: str, language: Language) -> bool:
    """Check script compatibility while allowing Tamil coaching with English terms."""
    if language == "ta-IN":
        return bool(_TAMIL_LETTER.search(text))
    return bool(_LATIN_LETTER.search(text)) and not _TAMIL_LETTER.search(text)


class Evidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    turn_id: str = Field(min_length=1)
    quote: str = Field(min_length=1, max_length=1800)


class ProviderJudgment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    score: Score | None
    evidence: Evidence | None
    evidence_quality: Literal["partial", "strong"] | None
    feedback: str = Field(min_length=1, max_length=1100)
    example: str = Field(max_length=1100)

    @model_validator(mode="after")
    def validate_evidence_presence(self) -> "ProviderJudgment":
        assessed = self.score is not None
        if assessed != (self.evidence is not None) or assessed != (
            self.evidence_quality is not None
        ):
            raise ValueError(
                "Only scored competencies must have evidence and evidence quality"
            )
        return self


class ProviderAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    competencies: list[ProviderJudgment] = Field(max_length=24)


class SarvamJudgment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    score: Score | None
    turn_id: str
    quote: str
    evidence_quality: Literal["partial", "strong", "none"]
    feedback: str = Field(min_length=1, max_length=1100)
    example: str = Field(max_length=1100)

    def to_judgment(
        self,
        turn_ids: dict[str, str],
        language: Language,
        *,
        allow_abstention: bool,
    ) -> ProviderJudgment:
        if self.turn_id and self.turn_id not in turn_ids:
            raise ValueError(
                "Evaluation evidence does not match a learner turn verbatim"
            )
        if (
            allow_abstention
            and self.score is not None
            and not self.turn_id
            and not self.quote
        ):
            return ProviderJudgment(
                id=self.id,
                score=None,
                evidence=None,
                evidence_quality=None,
                feedback=_INSUFFICIENT_EVIDENCE[language],
                example="",
            )
        return ProviderJudgment(
            id=self.id,
            score=self.score,
            evidence=Evidence(
                turn_id=turn_ids.get(self.turn_id, self.turn_id), quote=self.quote
            )
            if self.turn_id or self.quote
            else None,
            evidence_quality=None
            if self.evidence_quality == "none"
            else self.evidence_quality,
            feedback=self.feedback,
            example=self.example,
        )


class SarvamAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    competencies: list[SarvamJudgment] = Field(max_length=24)


class CompetencyResult(BaseModel):
    id: str
    title: str
    score: Score | None
    evidence: list[Evidence]
    feedback: str
    example: str
    evidence_quality: Literal["partial", "strong"] | None
    exercise: str
    rubric_version: str


class RetryTarget(BaseModel):
    competency_id: str
    prompt: str
    original: str
    score: Score
    exercise: str
    is_followup: bool


class Report(BaseModel):
    overall: int | None
    competencies: list[CompetencyResult]
    retry: RetryTarget | None
    rubric_version: str
    source: Literal["sarvam", "demo-rules"]


def _turn_context(
    transcript: list[Turn],
) -> dict[str, tuple[Turn, Turn, bool]]:
    contexts: dict[str, tuple[Turn, Turn, bool]] = {}
    question: Turn | None = None
    learner_count = 0
    for turn in transcript:
        if turn.role == "character":
            question = turn
        elif question is not None:
            contexts[turn.id] = (question, turn, learner_count > 0)
            learner_count += 1
            question = None
    return contexts


def _demo_assessment(
    pack: SkillPack,
    competency_ids: list[str],
    contexts: dict[str, tuple[Turn, Turn, bool]],
    language: Language,
) -> ProviderAssessment:
    """A conservative, labeled heuristic for structure cues in a local demo."""
    unassessed = {
        "en-IN": "The local demo did not assess this competency.",
        "ta-IN": "உள்ளூர் விளக்க முறையில் இந்தத் திறன் மதிப்பிடப்படவில்லை.",
    }
    cue_scores: dict[int, Score] = {1: 25, 2: 50, 3: 75}
    judgments = []
    for competency_id in competency_ids:
        criteria = pack.rubric.criteria[competency_id]
        best_score: Score | None = None
        best_evidence: Evidence | None = None
        if criteria.demo_evidence_patterns:
            for _, learner, _ in contexts.values():
                match_count = sum(
                    bool(re.search(pattern, learner.text, re.IGNORECASE))
                    for pattern in criteria.demo_evidence_patterns
                )
                score = cue_scores.get(match_count)
                if score is not None and (best_score is None or score > best_score):
                    best_score = score
                    best_evidence = Evidence(
                        turn_id=learner.id, quote=learner.text[:1800]
                    )
        judgments.append(
            ProviderJudgment(
                id=competency_id,
                score=best_score,
                evidence=best_evidence,
                evidence_quality="partial" if best_evidence else None,
                feedback=criteria.coaching[language]
                if best_evidence
                else unassessed[language],
                example=criteria.example[language] if best_evidence else "",
            )
        )
    return ProviderAssessment(competencies=judgments)


async def assess(
    provider: TextProvider | None,
    pack: SkillPack,
    scenario: Scenario,
    turns: Sequence[TurnInput],
    coaching_language: Language,
    *,
    target_id: str | None = None,
    practice_language: Language | None = None,
    is_replay_followup: bool = False,
) -> Report:
    if coaching_language not in pack.languages.coaching:
        raise ValueError("Unsupported coaching language")
    if target_id is not None and target_id not in scenario.competency_ids:
        raise ValueError("Retry competency is not part of the scenario")
    example_language = practice_language or coaching_language
    transcript = normalize_turns(turns)
    contexts = _turn_context(transcript)
    ids = [target_id] if target_id is not None else scenario.competency_ids
    if provider is None:
        return _build_report(
            pack,
            ids,
            _demo_assessment(pack, ids, contexts, coaching_language),
            contexts,
            coaching_language,
            False,
            is_replay_followup,
            example_language,
        )

    system = (
        f"{pack.prompts.evaluation}\n"
        f"Scenario: {scenario.title}. Rubric: {pack.rubric.version}. "
        f"Coaching language: {coaching_language}. "
        f"Practice language: {example_language}. "
        "Write feedback in the coaching language, using Tamil script for Tamil. "
        "Write the hypothetical revised answer in the practice language even if it differs from the coaching language. "
        f"Assessment scope: {'a single replay' if target_id else 'the full interview'}. "
        "For active listening, use turns marked follow_up=true. "
        "Return one competency judgment per supplied rubric ID. "
        "For a numeric score provide a learner turn_id and a short, exactly copied quote "
        "from that turn. Do not translate, normalize, or join pieces of the quote. "
        "For unassessed judgments return a null score, empty turn_id and quote, "
        "and evidence_quality='none'. "
        "Return compact JSON. Limit each feedback and hypothetical example to one sentence. "
        "A strong reference explicitly demonstrates the anchor; a partial reference supports it with limited detail.\n"
        + json.dumps(
            {key: pack.rubric.criteria[key].anchors for key in ids},
            ensure_ascii=False,
        )
    )
    evidence_turns = [
        {
            "turn_id": str(index),
            "question": question.text,
            "learner_answer": learner.text,
            "follow_up": follow_up or is_replay_followup,
        }
        for index, (question, learner, follow_up) in enumerate(
            contexts.values(), start=1
        )
    ]
    turn_ids = {
        item["turn_id"]: original_id
        for item, original_id in zip(evidence_turns, contexts, strict=True)
    }
    for attempt in range(2):
        instructions = system
        if attempt:
            instructions += "\nThe previous assessment failed validation. Check every score, evidence reference, and exact quote before responding."
        response = await provider.complete(
            [
                {"role": "system", "content": instructions},
                {
                    "role": "user",
                    "content": json.dumps(evidence_turns, ensure_ascii=False),
                },
            ],
            schema=SarvamAssessment.model_json_schema(),
            max_tokens=1000 if target_id else 2200,
        )
        try:
            payload = SarvamAssessment.model_validate_json(response)
            assessment = ProviderAssessment(
                competencies=[
                    item.to_judgment(
                        turn_ids, coaching_language, allow_abstention=bool(attempt)
                    )
                    for item in payload.competencies
                ]
            )
            return _build_report(
                pack,
                ids,
                assessment,
                contexts,
                coaching_language,
                True,
                is_replay_followup,
                example_language,
            )
        except ValueError:
            if attempt:
                raise
    raise RuntimeError("Assessment attempt limit reached")


def _build_report(
    pack: SkillPack,
    competency_ids: list[str],
    assessment: ProviderAssessment,
    contexts: dict[str, tuple[Turn, Turn, bool]],
    language: Language,
    live: bool,
    is_replay_followup: bool,
    example_language: Language,
) -> Report:
    judgments = {result.id: result for result in assessment.competencies}
    if len(judgments) != len(assessment.competencies) or set(judgments) != set(
        competency_ids
    ):
        raise ValueError("Evaluation must contain exactly the requested competencies")

    results: list[CompetencyResult] = []
    eligible_retries: list[tuple[bool, RetryTarget]] = []
    weighted_total = weight_sum = 0
    for competency_id in competency_ids:
        judgment = judgments[competency_id]
        criteria = pack.rubric.criteria[competency_id]
        evidence = judgment.evidence
        if judgment.score is not None and evidence is not None:
            context = contexts.get(evidence.turn_id)
            if (
                context is None
                or not evidence.quote.strip()
                or evidence.quote not in context[1].text
            ):
                raise ValueError(
                    "Evaluation evidence does not match a learner turn verbatim"
                )
            question, learner, is_followup = context
            if competency_id == "active_listening" and not (
                is_followup or is_replay_followup
            ):
                raise ValueError(
                    "Active listening evidence must be linked to a follow-up"
                )
            weighted_total += judgment.score * criteria.weight
            weight_sum += criteria.weight
            if judgment.score < 100:
                eligible_retries.append(
                    (
                        judgment.evidence_quality != "strong",
                        RetryTarget(
                            competency_id=competency_id,
                            prompt=question.text,
                            original=learner.text,
                            score=judgment.score,
                            exercise=criteria.exercise[language],
                            is_followup=is_followup or is_replay_followup,
                        ),
                    )
                )
        feedback = judgment.feedback.strip()
        if not _matches_language(feedback, language):
            feedback = (
                criteria.coaching[language]
                if evidence
                else _INSUFFICIENT_EVIDENCE[language]
            )
        example = judgment.example.strip() if evidence else ""
        if example and not _matches_language(example, example_language):
            example = criteria.example.get(example_language, criteria.example[language])
        results.append(
            CompetencyResult(
                id=competency_id,
                title=pack.competencies[competency_id].title,
                score=judgment.score,
                evidence=[evidence] if evidence else [],
                evidence_quality=judgment.evidence_quality,
                feedback=feedback,
                example=example,
                exercise=criteria.exercise[language],
                rubric_version=pack.rubric.version,
            )
        )
    retry = min(
        eligible_retries,
        key=lambda item: (
            item[0],
            item[1].score,
            -pack.rubric.criteria[item[1].competency_id].weight,
        ),
        default=None,
    )
    requested_weight = sum(pack.rubric.criteria[key].weight for key in competency_ids)
    sufficient_coverage = (
        not live or 100 * weight_sum >= _MIN_LIVE_COVERAGE_PERCENT * requested_weight
    )
    return Report(
        overall=round(weighted_total / weight_sum)
        if weight_sum and sufficient_coverage
        else None,
        competencies=results,
        retry=retry[1] if retry else None,
        rubric_version=pack.rubric.version,
        source="sarvam" if live else "demo-rules",
    )
