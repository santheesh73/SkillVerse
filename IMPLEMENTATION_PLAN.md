# Implementation plan

| ID | Work | Owner | Priority | Depends on | Acceptance |
|---|---|---|---|---|---|
| SV-01 | Provider validation and adapters | Sarvam | P0 | Official docs | Contract tests and live round trip with credentials |
| SV-02 | Skill packs, simulation, scoring and replay | Engines | P0 | Shared contract | Evidence validated and replay comparable |
| SV-03 | API, secure demo identity, persistence, migration | Integration | P0 | Shared contract | Owned sessions survive restarts and reject duplicate turns |
| SV-04 | Responsive Interview Arena | Frontend | P0 | Shared contract | Voice and text journey through report and replay |
| SV-05 | Journey verification and release | Integration | P0 | SV-01 through SV-04 | Five runs and deploy smoke check |
| SV-06 | Competency and recommendations | Engines and Frontend | P1 | SV-02 | Progress updates from valid assessments |
