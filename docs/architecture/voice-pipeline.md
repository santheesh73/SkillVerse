# Voice pipeline

The browser records a consented push-to-talk clip as compressed Opus when available, with a PCM WAV fallback. Bulbul v4 Flash synthesizes the interviewer's concise follow-up. The API validates size and file signature, and checks WAV duration before STT. Committed turns are saved after roleplay and before TTS. If synthesis fails, the client receives the saved reply with an audio warning. The speech endpoint can synthesize a committed character turn again. The text entry point remains available during recording problems.

### Progressive interviewer playback

Browsers with MediaSource MP3 support can opt into NDJSON via a stream=true query on the voice turn endpoint. The first event carries the committed session. Audio events carry base64-encoded MP3 chunks from Bulbul's HTTP streaming endpoint. The terminal event signals completion or a warning. The browser appends chunks as they arrive. Other browsers, manual playback, and coaching use the existing WAV path.
