"""Synthetic HTTP contract tests for the Sarvam adapter."""

import base64
import io
import json
import wave

import httpx
import pytest

from app.integrations.sarvam import SarvamClient, SarvamError


def wav_fixture() -> str:
    stream = io.BytesIO()
    with wave.open(stream, "wb") as audio:
        audio.setparams((1, 2, 16000, 0, "NONE", "not compressed"))
        audio.writeframes(b"\0\0")
    return base64.b64encode(stream.getvalue()).decode("ascii")


async def test_voice_round_trip_contract():
    audio_fixture = wav_fixture()
    paths = []

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["api-subscription-key"] == "fixture-key"
        paths.append(request.url.path)
        if request.url.path == "/speech-to-text":
            request_body = request.read()
            assert b"recording.webm" in request_body
            assert b"audio/webm" in request_body
            assert b"saaras:v4" in request_body
            assert b"codemix" in request_body
            assert b"ta-IN" in request_body
            return httpx.Response(200, json={"transcript": "Interview தயார்"})
        assert json.loads(request.content) == {
            "text": "Interview தயார்",
            "language_code": "ta-IN",
            "model": "bulbul:v3",
            "speaker": "ratan",
            "output_audio_codec": "wav",
        }
        return httpx.Response(200, json={"audios": [audio_fixture]})

    client = SarvamClient("fixture-key", transport=httpx.MockTransport(handler))
    try:
        transcript = await client.transcribe(
            b"synthetic", "audio/webm;codecs=opus", "ta-IN"
        )
        assert transcript == "Interview தயார்"
        assert await client.speak(transcript, "ta-IN") == audio_fixture
        assert paths == ["/speech-to-text", "/text-to-speech"]
    finally:
        await client.close()


async def test_structured_chat_and_translation_contracts():
    schema = {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
        "additionalProperties": False,
    }

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content)
        if request.url.path == "/v2/chat/completions":
            assert body["model"] == "sarvam-105b"
            assert body["reasoning_effort"] == "none"
            assert body["response_format"]["json_schema"]["schema"] == schema
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {
                            "finish_reason": "stop",
                            "message": {"content": '{"text":"OK"}'},
                        }
                    ]
                },
            )
        assert request.url.path == "/translate"
        assert body == {
            "input": "Hello",
            "source_language_code": "en-IN",
            "target_language_code": "ta-IN",
            "model": "mayura:v1",
        }
        return httpx.Response(200, json={"translated_text": "வணக்கம்"})

    client = SarvamClient("fixture-key", transport=httpx.MockTransport(handler))
    try:
        assert json.loads(
            await client.complete([{"role": "user", "content": "Hi"}], schema=schema)
        ) == {"text": "OK"}
        assert await client.translate("Hello", "en-IN", "ta-IN") == "வணக்கம்"
    finally:
        await client.close()


async def test_retries_gateway_failure_but_keeps_quota_failure_sanitized():
    statuses = iter([503, 402])

    def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(next(statuses), json={"error": "provider request body"})

    client = SarvamClient("fixture-key", transport=httpx.MockTransport(handler))
    try:
        with pytest.raises(SarvamError, match="Sarvam rejected the request") as error:
            await client.speak("Good morning", "en-IN")
        assert error.value.status_code == 402
    finally:
        await client.close()


async def test_truncated_structured_chat_retries_in_json_mode():
    schema = {"type": "object", "properties": {"feedback": {"type": "string"}}}
    modes = []

    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        mode = payload["response_format"]["type"]
        modes.append(mode)
        if mode == "json_schema":
            return httpx.Response(
                200,
                json={
                    "choices": [
                        {"finish_reason": "length", "message": {"content": "{    "}}
                    ],
                },
            )
        assert json.dumps(schema) in payload["messages"][0]["content"]
        return httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "finish_reason": "stop",
                        "message": {"content": '{"feedback":"தொடருங்கள்"}'},
                    }
                ],
            },
        )

    client = SarvamClient("fixture-key", transport=httpx.MockTransport(handler))
    try:
        response = await client.complete(
            [{"role": "user", "content": "Evaluate"}], schema=schema
        )
        assert json.loads(response) == {"feedback": "தொடருங்கள்"}
        assert modes == ["json_schema", "json_object"]
    finally:
        await client.close()


@pytest.mark.parametrize("speaker", [None, "sanchita_en_companion"])
async def test_flash_uses_a_compatible_default_or_explicit_voice(speaker):
    def handler(request: httpx.Request) -> httpx.Response:
        payload = json.loads(request.content)
        assert payload["model"] == "bulbul:v4-flash"
        assert payload["speaker"] == (speaker or "shubh_enhi_companion")
        assert payload["language_code"] == "ta-IN"
        return httpx.Response(200, json={"audios": [wav_fixture()]})

    client = SarvamClient(
        "fixture-key",
        tts_model="bulbul:v4-flash",
        speaker=speaker,
        transport=httpx.MockTransport(handler),
    )
    try:
        assert await client.speak("வணக்கம்", "ta-IN") == wav_fixture()
    finally:
        await client.close()
