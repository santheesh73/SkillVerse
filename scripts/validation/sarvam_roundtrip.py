"""Run a credentialed speech round trip without retaining media."""

import asyncio
import base64
from time import perf_counter

from app.integrations.sarvam import SarvamClient
from app.settings import Settings


async def main():
    settings = Settings()
    if not settings.sarvam_api_key:
        raise SystemExit("Set SARVAM_API_KEY in the backend environment.")
    client = SarvamClient(
        settings.sarvam_api_key,
        timeout=settings.provider_timeout_seconds,
        stt_model=settings.sarvam_stt_model,
        tts_model=settings.sarvam_tts_model,
        speaker=settings.sarvam_tts_speaker,
    )
    try:
        for language, sample in (
            ("en-IN", "Tell me about a project you delivered with a team."),
            ("ta-IN", "நீங்கள் குழுவுடன் செய்த ஒரு திட்டத்தைப் பற்றிச் சொல்லுங்கள்."),
        ):
            start = perf_counter()
            audio = base64.b64decode(await client.speak(sample, language))
            transcript = await client.transcribe(audio, "audio/wav", language)
            if not transcript:
                raise RuntimeError(f"No transcript received for {language}")
            print(
                f"{language} speech round trip: {(perf_counter() - start) * 1000:.0f} ms"
            )
    finally:
        await client.close()


if __name__ == "__main__":
    asyncio.run(main())
