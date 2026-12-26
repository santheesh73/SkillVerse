# Project status

SkillVerse implements the Interview Arena practice loop, with Negotiation Lab as a second configuration-driven pack. The local demo is usable without model credentials. Live model and voice adapters are present and covered by synthetic transport tests.

| Work | Owner | Priority | Status | Verification or blocker |
|---|---|---|---|---|
| Skill packs and learning engines | Engines | P0/P1 | Verified locally | Both packs load, evidence and replay engine tests pass |
| Session API and persistence | Integration | P0 | Verified locally | Five complete API journeys, restart recovery, owner isolation, SQLite and PostgreSQL Alembic checks, and a PostgreSQL persistence smoke test |
| Sarvam speech and chat | Sarvam | P0 | Contract-tested | Synthetic HTTP tests pass. Live credentials and service quota are required |
| Frontend and browser journey | Frontend | P0 | Verified locally | Strict TypeScript, production build, five consecutive browser demo runs and a 375 px mobile smoke test |
| Public release | Integration | P0 | Pending | Hosted PostgreSQL, Supabase project settings, Sarvam key and frontend/API hosting required |

Initial storage uses an aggregate record per session. The browser entry point is an explicit demo identity. The API accepts Supabase access tokens, and browser registration and login remain future work. Git is initialized locally. Public deployment, live voice latency and cross-language scoring agreement are pending.
