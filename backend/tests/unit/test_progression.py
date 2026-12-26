from datetime import UTC, datetime
from pathlib import Path

from app.engines.evaluation import CompetencyResult, Evidence, Report
from app.engines.progression import project_mastery, project_skill_graph
from app.engines.skill_pack import load_skill_packs


def _pack():
    return load_skill_packs(Path(__file__).resolve().parents[3] / "skill-packs")[
        "interview"
    ]


def _record(pack, session_id, score, *, source="sarvam", quality="strong", rubric=None):
    report = Report(
        overall=score,
        competencies=[
            CompetencyResult(
                id="communication",
                title="Communication",
                score=score,
                evidence=[Evidence(turn_id=f"{session_id}-answer", quote="My answer")],
                feedback="Expand your answer.",
                example="",
                evidence_quality=quality,
                exercise="Try again.",
                rubric_version=rubric or pack.rubric.version,
            )
        ],
        retry=None,
        rubric_version=rubric or pack.rubric.version,
        source=source,
    )
    return {
        "session": {
            "id": session_id,
            "scenario_id": "behavioral-interview",
            "status": "completed",
        },
        "report": report.model_dump(mode="json"),
        "pack_version": pack.version,
        "replay": {"retry_score": 100},
    }


def test_history_folds_independent_assessments_once_and_recomputes_on_deletion():
    pack = _pack()
    first = _record(pack, "first", 50)
    second = _record(pack, "second", 100)
    second["evaluated_at"] = "2026-12-26T00:00:00Z"
    unrelated = _record(pack, "unrelated", 100)
    unrelated["session"]["scenario_id"] = "renewal-negotiation"
    incomplete = _record(pack, "incomplete", 100)
    incomplete["session"]["status"] = "evaluating"
    history = project_mastery(
        pack,
        [
            first,
            first,
            _record(pack, "demo", 100, source="demo-rules"),
            _record(pack, "partial", 100, quality="partial"),
            _record(pack, "old", 100, rubric="old"),
            unrelated,
            incomplete,
            second,
        ],
    )
    assert [item.session_id for item in history.events] == ["first", "second"]
    initial, changes = history.events
    assert initial.evaluated_at is None
    assert initial.previous_score is None and initial.effective_weight == 1
    assert changes.evaluated_at == datetime(2026, 12, 26, tzinfo=UTC)
    assert changes.evidence_turn_ids == ["second-answer"]
    assert changes.previous_score == 50
    assert changes.input_score == 100
    assert changes.new_score == 67.5
    assert changes.assessment_count == 2
    assert changes.rubric_version == pack.rubric.version
    assert changes.skill_pack_version == pack.version
    assert changes.policy_version
    mastery = {row.id: row for row in history.mastery}
    assert mastery["communication"].score == 67.5
    assert mastery["answer_structure"].score is None
    recomputed = project_mastery(pack, [second])
    assert recomputed.events[0].new_score == 100
    assert recomputed.events[0].assessment_count == 1


def test_graph_reports_real_edges_readiness_and_null_mastery():
    pack = _pack()
    empty = project_skill_graph(pack, [])
    empty_nodes = {node.id: node for node in empty.nodes}
    assert empty_nodes["communication"].prerequisites_ready
    assert not empty_nodes["answer_structure"].prerequisites_ready
    assert empty_nodes["answer_structure"].mastery is None
    assert empty_nodes["answer_structure"].status == "unassessed"
    assert {(edge.prerequisite_id, edge.competency_id) for edge in empty.edges} == {
        (prerequisite, item.id)
        for item in pack.competencies.values()
        for prerequisite in item.prerequisites
    }

    history = project_mastery(
        pack, [_record(pack, "first", 75), _record(pack, "second", 100)]
    )
    graph = project_skill_graph(pack, history.mastery)
    nodes = {node.id: node for node in graph.nodes}
    assert nodes["communication"].assessment_count == 2
    assert nodes["communication"].status == "demonstrated"
    assert nodes["answer_structure"].prerequisites_ready
    assert "behavioral-interview" in nodes["answer_structure"].scenario_ids
