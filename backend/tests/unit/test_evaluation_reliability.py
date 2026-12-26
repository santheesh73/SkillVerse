import json
from collections.abc import Sequence
from pathlib import Path

import pytest

from app.engines.evaluation import assess
from app.engines.mistake_replay import compare_retry
from app.engines.skill_pack import load_skill_packs


@pytest.fixture
def interview():
    packs = load_skill_packs(Path(__file__).resolve().parents[3] / "skill-packs")
    pack = packs["interview"]
    return pack, pack.scenarios["behavioral-interview"]


class AssessmentProvider:
    def __init__(self, rows: list[dict]):
        self.rows = rows
        self.calls = 0

    async def complete(self, messages: Sequence[dict], **kwargs) -> str:
        self.calls += 1
        return json.dumps({"competencies": self.rows})


ANSWER = "I tested the new release on three devices."
TRANSCRIPT = [
    {"id": "prompt", "role": "character", "text": "How did you test the release?"},
    {"id": "answer", "role": "learner", "text": ANSWER},
]


def judgment(competency_id: str, score=None, *, evidence=True, quality="strong"):
    has_evidence = score is not None and evidence
    return {
        "id": competency_id,
        "score": score,
        "turn_id": "1" if has_evidence else "",
        "quote": ANSWER if has_evidence else "",
        "evidence_quality": quality if has_evidence else "none",
        "feedback": "Be more specific about your contribution.",
        "example": "I tested the release on three devices.",
    }


@pytest.mark.asyncio
async def test_missing_evidence_abstains_after_one_regeneration(interview):
    pack, scenario = interview
    provider = AssessmentProvider([judgment("communication", 75, evidence=False)])
    report = await assess(
        provider, pack, scenario, TRANSCRIPT, "en-IN", target_id="communication"
    )
    assert provider.calls == 2
    assert report.overall is None
    assert report.retry is None
    assert report.competencies[0].score is None
    assert not report.competencies[0].evidence


@pytest.mark.asyncio
async def test_low_coverage_abstains_and_tamil_coaching_keeps_english_example(
    interview,
):
    pack, scenario = interview
    provider = AssessmentProvider(
        [
            judgment(key, 50 if key == "communication" else None)
            for key in scenario.competency_ids
        ]
    )
    report = await assess(
        provider, pack, scenario, TRANSCRIPT, "ta-IN", practice_language="en-IN"
    )
    assert report.overall is None
    assert report.retry is not None
    assert report.retry.competency_id == "communication"
    item = report.competencies[0]
    assert item.feedback == pack.rubric.criteria["communication"].coaching["ta-IN"]
    assert item.example == "I tested the release on three devices."
    assert item.evidence[0].turn_id == "answer"
    assert item.evidence[0].quote == ANSWER


@pytest.mark.asyncio
async def test_prefers_strong_evidence_and_rejects_replay_with_invalid_provenance(
    interview,
):
    pack, scenario = interview
    provider = AssessmentProvider(
        [
            judgment("communication", 75),
            judgment("answer_structure", 25, quality="partial"),
            judgment("active_listening"),
            judgment("response_relevance", 50),
        ]
    )
    baseline = await assess(provider, pack, scenario, TRANSCRIPT, "en-IN")
    assert baseline.retry is not None
    assert baseline.retry.competency_id == "response_relevance"
    replay = await assess(
        AssessmentProvider([judgment("response_relevance", 75)]),
        pack,
        scenario,
        TRANSCRIPT,
        "en-IN",
        target_id="response_relevance",
    )
    assert compare_retry(baseline, replay)["delta"] == 25

    invalid = replay.model_copy(deep=True)
    invalid.competencies[0].rubric_version = "different-version"
    assert compare_retry(baseline, invalid)["comparable"] is False

    invalid = replay.model_copy(deep=True)
    invalid.competencies[0].evidence = []
    assert compare_retry(baseline, invalid)["delta"] is None


@pytest.mark.asyncio
async def test_rejects_noncanonical_provider_reference(interview):
    pack, scenario = interview
    row = judgment("communication", 75)
    row["turn_id"] = "answer"
    provider = AssessmentProvider([row])
    with pytest.raises(ValueError, match="verbatim"):
        await assess(
            provider, pack, scenario, TRANSCRIPT, "en-IN", target_id="communication"
        )
    assert provider.calls == 2
