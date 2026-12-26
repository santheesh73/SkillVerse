# API reference

The [OpenAPI snapshot](../../shared/contracts/openapi.json) is generated from FastAPI. Session reads, updates, completion and deletion are owner-scoped. Use a stable request ID when retrying a turn after a transport interruption. An interrupted evaluation can be resumed with the completion or evaluation retry endpoint. HTTP 409 indicates a conflicting state, while 429 indicates a process-local request limit.
