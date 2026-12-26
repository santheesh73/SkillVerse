from fastapi.testclient import TestClient
from pytest import mark

from app.main import create_app
from app.settings import Settings

API = "/api/v1"


def authorize(client):
    result = client.post(f"{API}/demo")
    assert result.status_code == 201, result.text
    return {"Authorization": f"Bearer {result.json()['token']}"}


@mark.parametrize("run", range(5))
def test_full_demo_journey_and_ownership(tmp_path, run):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'journey.db'}", sarvam_api_key=""
    )
    app = create_app(settings)
    with TestClient(app) as client:
        headers = authorize(client)
        stranger = authorize(client)
        assert client.get(f"{API}/health").json()["mode"] == "demo"
        scenarios = client.get(f"{API}/scenarios").json()
        created = client.post(
            f"{API}/sessions",
            headers=headers,
            json={
                "scenario_id": scenarios[0]["id"],
                "practice_language": "en-IN",
                "coaching_language": "ta-IN" if run % 2 else "en-IN",
            },
        )
        assert created.status_code == 201, created.text
        session = f"{API}/sessions/{created.json()['id']}"
        assert client.get(session, headers=stranger).status_code == 404
        assert client.delete(session, headers=stranger).status_code == 404
        messages = [
            "I coordinated a team project.",
            "Our deadline moved. I split the work into tasks and reviewed the plan with my team.",
            "As a result we delivered two days early and reduced review time by 20%.",
        ]
        for index, message in enumerate(messages):
            payload = {"text": message, "request_id": f"response-{index}"}
            result = client.post(f"{session}/turns", headers=headers, json=payload)
            assert result.status_code == 200, result.text
            duplicate = client.post(f"{session}/turns", headers=headers, json=payload)
            assert (
                duplicate.json()["session"]["turns"]
                == result.json()["session"]["turns"]
            )
        report = client.post(f"{session}/complete", headers=headers)
        assert report.status_code == 200, report.text
        assert (
            client.post(f"{session}/complete", headers=headers).json() == report.json()
        )
        assert report.json()["competencies"]
        for item in report.json()["competencies"]:
            for evidence in item["evidence"]:
                assert any(evidence["quote"] in message for message in messages)
        replay = client.post(
            f"{API}/replay", headers=headers, json={"session_id": created.json()["id"]}
        )
        assert replay.status_code == 201, replay.text
        retry = client.post(
            f"{API}/replay/{replay.json()['id']}/complete",
            headers=headers,
            json={
                "text": "I owned the delivery plan. I coordinated four teammates and shipped two days early.",
                "request_id": "retry",
            },
        )
        assert retry.status_code == 200, retry.text
        assert "retry_score" in retry.json()
        assert client.get(f"{API}/mastery", headers=headers).json()
        assert client.get(f"{API}/learning-plan", headers=headers).json()["scenario_id"]

    with TestClient(create_app(settings)) as restarted:
        assert restarted.get(session, headers=headers).json()["status"] == "completed"
        assert restarted.delete(session, headers=headers).status_code == 204
        assert restarted.get(session, headers=headers).status_code == 404


def test_evaluation_recovers_an_expired_claim_without_duplicate_report(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'expired.db'}", sarvam_api_key=""
    )
    app = create_app(settings)
    with TestClient(app) as client:
        headers = authorize(client)
        stranger = authorize(client)
        body = {"scenario_id": "behavioral-interview"}
        session = client.post(f"{API}/sessions", headers=headers, json=body).json()
        key = session["id"]
        endpoint = f"{API}/sessions/{key}"
        for index in range(2):
            result = client.post(
                f"{endpoint}/turns",
                headers=headers,
                json={
                    "text": "I led a team project.",
                    "request_id": str(index),
                },
            )
            assert result.is_success
        owner = client.get(f"{API}/me", headers=headers).json()["id"]
        learning = app.state.learning
        revision, record = learning.get(owner, key)
        record["session"]["status"] = "evaluating"
        record["evaluation_job"] = {
            "state": "running",
            "attempts": 1,
            "expires_at": "2100-01-01T00:00:00+00:00",
        }
        learning.save(owner, key, revision, record)
        status_path = f"{endpoint}/evaluation/status"
        assert client.get(status_path, headers=stranger).status_code == 404
        assert client.get(status_path, headers=headers).json()["state"] == "running"
        assert client.post(f"{endpoint}/complete", headers=headers).status_code == 409
        revision, record = learning.get(owner, key)
        record["evaluation_job"]["expires_at"] = "2000-01-01T00:00:00+00:00"
        learning.save(owner, key, revision, record)

    with TestClient(create_app(settings)) as client:
        assert (
            client.get(status_path, headers=headers).json()["state"]
            == "retryable_failure"
        )
        retried = client.post(f"{endpoint}/evaluation/retry", headers=headers)
        assert retried.is_success, retried.text
        assert client.get(status_path, headers=headers).json() == {
            "state": "completed",
            "attempts": 2,
        }
        assert (
            client.post(f"{endpoint}/complete", headers=headers).json()
            == retried.json()
        )


def test_profile_and_pack_projections_are_owner_scoped(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'profiles.db'}", sarvam_api_key=""
    )
    with TestClient(create_app(settings)) as client:
        headers = authorize(client)
        other = authorize(client)
        assert client.post(
            f"{API}/onboarding",
            headers=headers,
            json={
                "goal": "Explain my work clearly",
                "practice_language": "ta-IN",
            },
        ).is_success
        assert (
            client.patch(
                f"{API}/me/profile",
                headers=headers,
                json={
                    "coaching_language": "en-IN",
                },
            ).json()["goal"]
            == "Explain my work clearly"
        )
        assert client.get(f"{API}/me", headers=other).json()["profile"]["goal"] == ""
        session = client.post(
            f"{API}/sessions",
            headers=headers,
            json={
                "scenario_id": "behavioral-interview",
            },
        ).json()
        assert session["practice_language"] == "ta-IN"
        assert session["coaching_language"] == "en-IN"
        graph = client.get(f"{API}/skill-graph?skill_id=negotiation", headers=headers)
        assert graph.is_success
        assert graph.json()["skill_id"] == "negotiation"
        assert graph.json()["nodes"]
        assert (
            client.get(
                f"{API}/mastery/history?skill_id=unknown", headers=headers
            ).status_code
            == 404
        )
        assert (
            client.get(f"{API}/mastery/history", headers=other).json()["events"] == []
        )

    with TestClient(create_app(settings)) as client:
        assert (
            client.get(f"{API}/me", headers=headers).json()["profile"]["goal"]
            == "Explain my work clearly"
        )
