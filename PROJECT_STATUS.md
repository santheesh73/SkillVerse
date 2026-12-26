# Project status

SkillVerse implements the Interview Arena practice loop, with Negotiation Lab as a second configuration-driven pack. The local demo is usable without model credentials. Live English and Tamil browser journeys passed with Sarvam and synthetic microphone input.

| Work | Owner | Priority | Status | Verification or blocker |
|---|---|---|---|---|
| Skill packs and learning engines | Engines | P0/P1 | Verified locally | Both packs load, evidence and replay engine tests pass |
| Session API and persistence | Integration | P0 | Verified locally | Five complete API journeys, restart recovery, owner isolation, SQLite and PostgreSQL Alembic checks, and a PostgreSQL persistence smoke test |
| Sarvam speech and chat | Sarvam | P0 | Verified live | English and Tamil capture, STT, playback, spoken coaching and replay passed in Edge |
| Frontend and browser journey | Frontend | P0 | Verified locally | Strict TypeScript, production build, five consecutive browser demo runs and a 375 px mobile smoke test |
| Public release | Integration | P0 | Verified on Railway | Public HTTPS, production PostgreSQL readiness, and both full English and Tamil voice journeys |

Initial storage uses an aggregate record per session. The browser entry point is an explicit demo identity. The API accepts Supabase access tokens, and browser registration and login remain future work. Git is initialized locally. [The Railway release is live](https://web-production-5a1bf217.up.railway.app). Cross-language scoring agreement remains to be measured. After moving to Bulbul v4 Flash and compressed Opus uploads, local browser playback began 1.6 to 2.5 seconds after recording stopped across four English and Tamil interview turns.
