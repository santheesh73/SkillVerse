# Shared API contract

All routes use /api/v1. POST /demo issues an opaque bearer credential. Protected routes use Authorization: Bearer. GET /health reports live or demo mode.

Sessions accept scenario_id, practice_language and coaching_language. Turns accept text and request_id, or multipart audio and request_id. The updated session, optional audio data URL and optional warning are returned together. Completion returns a report with overall, competencies, evidence and retry. Replay accepts session_id and returns one targeted exercise. Replay completion accepts the same turn inputs and returns comparable scores and coaching. Mastery and recommendations use separate read endpoints.

Persisted learner evidence uses turn IDs and exact transcript excerpts. Demo assessments are labeled in the client and are intended for workflow demonstration.
