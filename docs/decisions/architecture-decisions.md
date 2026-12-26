# Architecture decisions

- Use a monorepo with independently deployable frontend and API.
- Start with REST push-to-talk to bound recording size and provider requests.
- Use a revisioned session aggregate to commit turns and assessments together and make deletion straightforward.
- Keep deterministic scoring and mastery rules in Python and validate every provider-proposed transcript quote.
- Use a clearly labeled local demo path when the Sarvam key is missing in development.
