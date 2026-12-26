# Testing plan

Run the backend journey five times across English and Tamil coaching settings. Assert session ownership, turn idempotency, evaluation checkpoint recovery, evidence grounding, replay, recommendations, and restart recovery. Test the provider boundary with synthetic HTTP responses and verify that a synthesis failure preserves the committed transcript.

A keyed live verification should cover microphone consent, normal capture, denial, no-speech handling, English and Tamil STT/TTS, replay comparison, and five successful runs from a deployed URL. Capture observed timings and compare multilingual scores against reviewed transcripts before making claims about latency or assessment accuracy.
