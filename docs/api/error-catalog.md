# Error catalog

| Status | Meaning |
|---|---|
| 401 | Missing or expired identity |
| 404 | Missing resource or a resource outside the caller's ownership |
| 409 | Invalid session state, concurrent operation, or revision conflict |
| 413 | Audio exceeds the upload limit |
| 415 | Unsupported audio container or invalid signature |
| 422 | Invalid request fields or no usable speech detected |
| 429 | SkillVerse request rate limit |
| 502 | Model output could not be validated |
| 503 | Sarvam is unavailable, rate-limited, or out of credits |

Existing clients continue to receive the detail field. When Sarvam supplies an integer retry interval on a rate limit, the API forwards it in Retry-After. Provider logs include status, elapsed time and a sanitized request ID when present.
