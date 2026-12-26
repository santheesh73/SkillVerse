"""Server-only asynchronous adapters for Sarvam REST APIs."""

import asyncio
import base64
import json
from collections.abc import Mapping, Sequence
from time import perf_counter
from typing import Any

import httpx
import structlog

logger = structlog.get_logger(__name__)
AUDIO_EXTENSIONS = {
    "audio/webm": "webm",
    "video/webm": "webm",
    "audio/mp4": "m4a",
    "video/mp4": "mp4",
    "audio/mpeg": "mp3",
    "audio/ogg": "ogg",
    "audio/wav": "wav",
    "audio/x-wav": "wav",
    "audio/aac": "aac",
}
RETRYABLE_STATUS = {502, 503, 504}


class SarvamError(RuntimeError):
    """Provider failure that does not expose response bodies or credentials."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class SarvamClient:
    def __init__(
        self,
        api_key: str,
        *,
        timeout: float = 20.0,
        stt_model: str = "saaras:v4",
        tts_model: str = "bulbul:v3",
        llm_model: str = "sarvam-105b",
        speaker: str | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key.strip():
            raise ValueError("SARVAM_API_KEY is required")
        self._http = httpx.AsyncClient(
            base_url="https://api.sarvam.ai",
            headers={"api-subscription-key": api_key},
            timeout=httpx.Timeout(timeout, connect=min(timeout, 5.0)),
            transport=transport,
        )
        self._timeout = timeout
        self._stt_model = stt_model
        self._tts_model = tts_model
        self._llm_model = llm_model
        self._speaker = speaker or (
            "shubh_enhi_companion" if tts_model == "bulbul:v4-flash" else "ratan"
        )

    async def close(self) -> None:
        await self._http.aclose()

    async def _post(self, path: str, **kwargs: Any) -> dict[str, Any]:
        start = perf_counter()
        status = None
        try:
            async with asyncio.timeout(self._timeout):
                for attempt in range(2):
                    try:
                        response = await self._http.post(path, **kwargs)
                    except (httpx.ConnectError, httpx.ConnectTimeout):
                        if attempt == 1:
                            raise
                    else:
                        status = response.status_code
                        if status not in RETRYABLE_STATUS or attempt == 1:
                            response.raise_for_status()
                            payload = response.json()
                            if isinstance(payload, dict):
                                return payload
                            raise SarvamError("Sarvam returned an invalid response")
                    await asyncio.sleep(0.25)
        except (TimeoutError, httpx.TimeoutException):
            raise SarvamError("Sarvam timed out") from None
        except httpx.HTTPStatusError:
            raise SarvamError(
                "Sarvam rejected the request", status_code=status
            ) from None
        except httpx.RequestError:
            raise SarvamError("Sarvam is temporarily unavailable") from None
        except ValueError:
            raise SarvamError("Sarvam returned an invalid response") from None
        finally:
            logger.info(
                "sarvam_request",
                provider_path=path,
                provider_status=status,
                elapsed_ms=round((perf_counter() - start) * 1000),
            )
        raise SarvamError("Sarvam is temporarily unavailable")

    @staticmethod
    def _text(value: Any, label: str) -> str:
        if not isinstance(value, str) or not value.strip():
            raise SarvamError(f"Sarvam returned no {label}")
        return value.strip()

    async def transcribe(self, audio: bytes, content_type: str, language: str) -> str:
        mime = content_type.split(";", 1)[0].strip().lower()
        extension = AUDIO_EXTENSIONS.get(mime)
        if not audio or extension is None:
            raise SarvamError("Unsupported or empty audio", status_code=422)
        result = await self._post(
            "/speech-to-text",
            files={"file": (f"recording.{extension}", audio, mime)},
            data={
                "model": self._stt_model,
                "mode": "codemix",
                "language_code": language,
            },
        )
        return self._text(result.get("transcript"), "transcript")

    async def speak(self, text: str, language: str) -> str:
        if not 1 <= len(text.strip()) <= 2500:
            raise SarvamError(
                "Speech text must be between 1 and 2500 characters", status_code=422
            )
        result = await self._post(
            "/text-to-speech",
            json={
                "text": text.strip(),
                "language_code": language,
                "model": self._tts_model,
                "speaker": self._speaker,
                "output_audio_codec": "wav",
            },
        )
        clips = result.get("audios")
        if not isinstance(clips, list) or len(clips) != 1:
            raise SarvamError("Sarvam did not return one audio clip")
        audio = self._text(clips[0], "audio")
        try:
            decoded = base64.b64decode(audio, validate=True)
        except ValueError:
            raise SarvamError("Sarvam returned invalid audio") from None
        if decoded[:4] != b"RIFF" or decoded[8:12] != b"WAVE":
            raise SarvamError("Sarvam returned invalid WAV audio")
        return audio

    async def complete(
        self,
        messages: Sequence[Mapping[str, str]],
        *,
        schema: dict[str, Any] | None = None,
        max_tokens: int = 1200,
    ) -> str:
        request: dict[str, Any] = {
            "model": self._llm_model,
            "messages": [dict(message) for message in messages],
            "max_tokens": max_tokens,
            "reasoning_effort": "none",
        }
        if schema is not None:
            request["response_format"] = {
                "type": "json_schema",
                "json_schema": {
                    "name": "skillverse_output",
                    "schema": schema,
                    "strict": True,
                },
            }
        choice = self._chat_choice(
            await self._post("/v2/chat/completions", json=request)
        )
        if choice.get("finish_reason") == "length" and schema is not None:
            logger.info("sarvam_json_mode_retry", reason="structured_output_truncated")
            request["response_format"] = {"type": "json_object"}
            request["messages"].insert(
                0,
                {
                    "role": "system",
                    "content": "Return one compact JSON object matching this schema: "
                    + json.dumps(schema),
                },
            )
            choice = self._chat_choice(
                await self._post("/v2/chat/completions", json=request)
            )
        if choice.get("finish_reason") == "length":
            raise SarvamError("Sarvam stopped before completing the response")
        return self._text(choice["message"].get("content"), "chat content")

    @staticmethod
    def _chat_choice(result: dict[str, Any]) -> dict[str, Any]:
        try:
            choice = result["choices"][0]
            if isinstance(choice, dict) and isinstance(choice["message"], dict):
                return choice
        except (KeyError, IndexError, TypeError):
            pass
        raise SarvamError("Sarvam returned an invalid chat response")

    async def translate(self, text: str, source: str, target: str) -> str:
        if not 1 <= len(text.strip()) <= 1000:
            raise SarvamError(
                "Translation text must be between 1 and 1000 characters",
                status_code=422,
            )
        if source == target:
            return text.strip()
        result = await self._post(
            "/translate",
            json={
                "input": text.strip(),
                "source_language_code": source,
                "target_language_code": target,
                "model": "mayura:v1",
            },
        )
        return self._text(result.get("translated_text"), "translation")
