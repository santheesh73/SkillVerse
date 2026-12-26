# API reference

The [OpenAPI snapshot](../../shared/contracts/openapi.json) is generated from FastAPI. Session reads, updates, completion and deletion are owner-scoped. Use a stable request ID when retrying a turn after a transport interruption. An interrupted evaluation can be resumed with the completion or evaluation retry endpoint. HTTP 409 indicates a conflicting state, while 429 indicates a process-local request limit.

## Recovery and learner projections

The authorized owner can query GET /api/v1/sessions/{session_id}/evaluation/status. Existing completion calls still return the assessment synchronously. The evaluation lease and attempt count survive restarts and the existing retry endpoint can reclaim failed or expired work.

GET /api/v1/mastery/history and GET /api/v1/skill-graph accept an optional skill_id and return typed, owner-scoped projections. PATCH /api/v1/me/profile and POST /api/v1/onboarding save language defaults and a learning goal. Existing session payloads are compatible. No Alembic schema change is needed for this release because additions use the existing aggregate table.
