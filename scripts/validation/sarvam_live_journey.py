"""Credentialed Interview Arena voice smoke test with synthetic learner speech."""

import argparse
import asyncio
import base64
import json
import re
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from wave import open as open_wave

from fastapi.testclient import TestClient

from app.integrations.sarvam import SarvamClient
from app.main import create_app
from app.settings import Settings

SAMPLES = {
    "en-IN": (
        "I worked on a difficult team project, and eventually we fixed the problem.",
        "I helped my team work through it. We met several times and finished the project.",
        (
            "Our team was behind because the signup form failed on mobile. I reproduced the bug, fixed the layout, "
            "and tested it on three devices. We shipped on time, and mobile signup errors dropped by forty percent."
        ),
    ),
    "ta-IN": (
        "எங்கள் குழுவில் ஒரு கடினமான திட்டத்தில் வேலை செய்தேன். கடைசியில் பிரச்சினையைச் சரி செய்தோம்.",
        "என் குழுவுக்கு உதவி செய்தேன். சில முறை சந்தித்துப் பேசினோம். பிறகு திட்டத்தை முடித்தோம்.",
        (
            "கைபேசியில் பதிவுப் படிவம் வேலை செய்யாததால் திட்டம் தாமதமானது. நான் பிழையைக் கண்டுபிடித்து, "
            "படிவத்தைச் சரி செய்து, மூன்று கைபேசிகளில் சோதித்தேன். நாங்கள் திட்டத்தைக் குறித்த நேரத்தில் முடித்தோம்."
        ),
    ),
}
API = "/api/v1"
TAMIL = re.compile("[\u0b80-\u0bff]")


async def learner_audio(settings: Settings, language: str) -> list[bytes]:
    adapter = SarvamClient(
        settings.sarvam_api_key,
        timeout=settings.provider_timeout_seconds,
        tts_model=settings.sarvam_tts_model,
        speaker=settings.sarvam_tts_speaker,
    )
    try:
        return [
            base64.b64decode(await adapter.speak(line, language))
            for line in SAMPLES[language]
        ]
    finally:
        await adapter.close()


def result(response):
    if not response.is_success:
        raise RuntimeError(
            f"{response.request.method} {response.request.url.path}: {response.status_code} {response.text}"
        )
    return response.json()


def assert_audio(url: str) -> None:
    assert url.startswith("data:audio/wav;base64,")
    with open_wave(
        BytesIO(base64.b64decode(url.split(",", 1)[1], validate=True)), "rb"
    ) as wav:
        assert wav.getnframes() > 0


def live_journey(client: TestClient, language: str, clips: list[bytes]) -> None:
    headers = {"Authorization": f"Bearer {result(client.post(f'{API}/demo'))['token']}"}
    session = result(
        client.post(
            f"{API}/sessions",
            headers=headers,
            json={
                "scenario_id": "behavioral-interview",
                "practice_language": language,
                "coaching_language": language,
            },
        )
    )
    route = f"{API}/sessions/{session['id']}"
    assert_audio(
        result(
            client.post(
                f"{route}/speech",
                headers=headers,
                json={
                    "turn_id": session["turns"][0]["id"],
                },
            )
        )["audio"]
    )

    for index, clip in enumerate(clips[:2]):
        start = perf_counter()
        response = result(
            client.post(
                f"{route}/voice-turn",
                headers=headers,
                data={"request_id": f"turn-{index}"},
                files={"audio": ("response.wav", clip, "audio/wav")},
            )
        )
        turns = response["session"]["turns"]
        assert len(turns) == 3 + index * 2
        assert len(turns[-2]["text"].strip()) >= 15
        assert len(turns[-1]["text"].strip()) >= 10
        if language == "ta-IN":
            assert TAMIL.search(turns[-2]["text"]) and TAMIL.search(turns[-1]["text"])
        assert_audio(response["audio"])
        print(
            f"{language} live voice turn {index + 1}: {perf_counter() - start:.2f}s",
            flush=True,
        )

    report = result(client.post(f"{route}/complete", headers=headers))
    assert report["source"] == "sarvam"
    assert report["overall"] is not None
    transcript = {
        turn["id"]: turn["text"] for turn in turns if turn["role"] == "learner"
    }
    for competency in report["competencies"]:
        for evidence in competency["evidence"]:
            assert evidence["quote"] in transcript[evidence["turn_id"]]
    assert report["retry"]
    if language == "ta-IN":
        assert all(TAMIL.search(item["feedback"]) for item in report["competencies"])
    assert_audio(
        result(client.post(f"{route}/speech", headers=headers, json={}))["audio"]
    )

    replay = result(
        client.post(
            f"{API}/replay", headers=headers, json={"session_id": session["id"]}
        )
    )
    replay = result(
        client.post(
            f"{API}/replay/{replay['id']}/voice-turn",
            headers=headers,
            data={"request_id": "spoken-replay"},
            files={"audio": ("retry.wav", clips[2], "audio/wav")},
        )
    )
    assert replay["response"] and replay["feedback"]
    assert replay["comparison"]["comparable"]
    if language == "ta-IN":
        assert TAMIL.search(replay["response"]) and TAMIL.search(replay["feedback"])
    comparison = replay["comparison"]
    print(
        f"{language} coaching and voice replay: {comparison['before']} to {comparison['after']}",
        flush=True,
    )
    assert result(client.get(f"{API}/learning-plan", headers=headers))["scenario_id"]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--language", choices=SAMPLES, action="append")
    parser.add_argument(
        "--fixtures",
        type=Path,
        help="Write synthetic audio fixtures for the browser smoke test",
    )
    args = parser.parse_args()
    settings = Settings()
    if not settings.sarvam_api_key:
        raise SystemExit("Set SARVAM_API_KEY in backend/.env.")
    languages = args.language or SAMPLES
    if args.fixtures:
        samples = {
            language: [
                base64.b64encode(audio).decode("ascii")
                for audio in asyncio.run(learner_audio(settings, language))
            ]
            for language in languages
        }
        args.fixtures.write_text(json.dumps(samples), encoding="utf-8")
        return
    with TemporaryDirectory(prefix="sarvam-live-", dir=Path.cwd()) as folder:
        config = settings.model_copy(
            update={
                "app_env": "test",
                "enable_demo": True,
                "database_url": f"sqlite:///{Path(folder) / 'live.db'}",
            }
        )
        with TestClient(create_app(config)) as client:
            assert result(client.get(f"{API}/health"))["mode"] == "live"
            for language in languages:
                live_journey(
                    client, language, asyncio.run(learner_audio(settings, language))
                )


if __name__ == "__main__":
    main()
