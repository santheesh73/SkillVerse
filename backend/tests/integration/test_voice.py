import wave
from io import BytesIO

from fastapi.testclient import TestClient

from app.integrations.sarvam import SarvamError
from app.main import create_app
from app.settings import Settings


class VoiceContractProvider:
    def __init__(self):
        self.calls = []
        self.fail_speech = True
        self.fail_roleplay = False

    async def transcribe(self, audio, content_type, language):
        self.calls.append(("transcribe", content_type, language))
        assert audio[:4] == b"RIFF"
        return "I led a project to improve our delivery process."

    async def complete(self, messages, **kwargs):
        self.calls.append(("roleplay",))
        if self.fail_roleplay:
            raise SarvamError("Temporary reasoning error")
        return "What did you do to measure the outcome?"

    async def speak(self, text, language):
        self.calls.append(("speech", language))
        if self.fail_speech:
            raise SarvamError("Test provider unavailable")
        return "c3ludGhldGlj"

    async def close(self):
        pass


def test_voice_checkpoint_survives_synthesis_failure(tmp_path):
    app = create_app(
        Settings(database_url=f"sqlite:///{tmp_path / 'voice.db'}", sarvam_api_key="")
    )
    with TestClient(app) as client:
        provider = VoiceContractProvider()
        app.state.learning.provider = provider
        token = client.post("/api/v1/demo").json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        scenario = client.get("/api/v1/scenarios").json()[0]
        session = client.post(
            "/api/v1/sessions",
            headers=headers,
            json={
                "scenario_id": scenario["id"],
                "practice_language": "ta-IN",
                "coaching_language": "en-IN",
            },
        ).json()
        route = f"/api/v1/sessions/{session['id']}"
        data = {"request_id": "first"}
        bad = client.post(
            f"{route}/voice-turn",
            headers=headers,
            data=data,
            files={"audio": ("voice.wav", b"invalid", "audio/wav")},
        )
        assert bad.status_code == 415
        assert provider.calls == []

        recording = BytesIO()
        with wave.open(recording, "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            wav.writeframes(b"\x00\x00" * 32)
        files = {"audio": ("voice.wav", recording.getvalue(), "audio/wav")}
        turn = client.post(
            f"{route}/voice-turn", headers=headers, data=data, files=files
        ).json()
        assert turn["warning"]
        assert turn["audio"] is None
        assert len(turn["session"]["turns"]) == 3
        assert provider.calls == [
            ("transcribe", "audio/wav", "ta-IN"),
            ("roleplay",),
            ("speech", "ta-IN"),
        ]
        duplicate = client.post(
            f"{route}/voice-turn", headers=headers, data=data, files=files
        ).json()
        assert duplicate["session"]["turns"] == turn["session"]["turns"]
        assert len(provider.calls) == 3
        provider.fail_speech = False
        speech = client.post(
            f"{route}/speech",
            headers=headers,
            json={"turn_id": turn["session"]["turns"][-1]["id"]},
        )
        assert speech.json()["audio"] == "data:audio/wav;base64,c3ludGhldGlj"


def test_voice_retry_reuses_transcript_after_restart(tmp_path):
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'retry.db'}", sarvam_api_key=""
    )
    app = create_app(settings)
    provider = VoiceContractProvider()
    provider.fail_roleplay = True
    recording = BytesIO()
    with wave.open(recording, "wb") as wav:
        wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        wav.writeframes(b"\x00\x00" * 32)
    files = {"audio": ("voice.wav", recording.getvalue(), "audio/wav")}
    data = {"request_id": "retryable"}

    with TestClient(app) as client:
        app.state.learning.provider = provider
        token = client.post("/api/v1/demo").json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        session = client.post(
            "/api/v1/sessions",
            headers=headers,
            json={"scenario_id": "behavioral-interview"},
        ).json()
        route = f"/api/v1/sessions/{session['id']}"
        result = client.post(
            f"{route}/voice-turn", headers=headers, data=data, files=files
        )
        assert result.status_code == 503
        assert len(client.get(route, headers=headers).json()["turns"]) == 1

    restarted = create_app(settings)
    provider.fail_roleplay = False
    with TestClient(restarted) as client:
        restarted.state.learning.provider = provider
        result = client.post(
            f"{route}/voice-turn", headers=headers, data=data, files=files
        )
        assert result.status_code == 200, result.text
        assert len(result.json()["session"]["turns"]) == 3
        assert sum(call[0] == "transcribe" for call in provider.calls) == 1


def test_voice_stream_sends_saved_session_before_audio(tmp_path):
    import json

    app = create_app(
        Settings(database_url=f"sqlite:///{tmp_path / 'stream.db'}", sarvam_api_key="")
    )

    class StreamingProvider(VoiceContractProvider):
        async def stream_speech(self, text, language):
            assert text == "What did you do to measure the outcome?"
            assert language == "en-IN"
            yield b"synthetic-mp3"

    with TestClient(app) as client:
        provider = StreamingProvider()
        app.state.learning.provider = provider
        token = client.post("/api/v1/demo").json()["token"]
        headers = {"Authorization": f"Bearer {token}"}
        session = client.post(
            "/api/v1/sessions",
            headers=headers,
            json={
                "scenario_id": "behavioral-interview",
            },
        ).json()
        recording = BytesIO()
        with wave.open(recording, "wb") as wav:
            wav.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
            wav.writeframes(b"\x00\x00" * 32)
        path = f"/api/v1/sessions/{session['id']}"
        payload = {"request_id": "streamed"}
        files = {"audio": ("voice.wav", recording.getvalue(), "audio/wav")}
        result = client.post(
            f"{path}/voice-turn?stream=true", headers=headers, data=payload, files=files
        )
        assert result.headers["content-type"].startswith("application/x-ndjson")
        session_event, audio_event, terminal = map(json.loads, result.text.splitlines())
        assert len(session_event["session"]["turns"]) == 3
        assert audio_event["mp3"]
        assert terminal == {"done": True}
        assert client.get(path, headers=headers).json() == session_event["session"]
        duplicate = client.post(
            f"{path}/voice-turn?stream=true", headers=headers, data=payload, files=files
        )
        assert duplicate.json()["session"] == session_event["session"]
        assert provider.calls == [("transcribe", "audio/wav", "en-IN"), ("roleplay",)]
