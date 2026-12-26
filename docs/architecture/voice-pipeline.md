# Voice pipeline

The browser records a consented push-to-talk clip as compressed Opus when available, with a PCM WAV fallback. Bulbul v4 Flash synthesizes the interviewer's concise follow-up. The API validates size and file signature, and checks WAV duration before STT. Committed turns are saved after roleplay and before TTS. If synthesis fails, the client receives the saved reply with an audio warning. The speech endpoint can synthesize a committed character turn again. The text entry point remains available during recording problems.
