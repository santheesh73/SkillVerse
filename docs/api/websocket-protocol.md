# Voice transport status

The application currently exposes REST push-to-talk through the session and replay voice-turn endpoints. There is no application WebSocket route. The verified provider calls use Saaras REST transcription, Sarvam chat completions and Bulbul REST synthesis.

The streaming workstream needs browser-to-API authentication, origin checks, bounded frames, cancellation, reconnect handling and equivalent text fallback verified together before enabling a public route.
