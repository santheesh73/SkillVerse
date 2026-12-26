# Implementation plan

| ID | Work | Owner | Priority | Depends on | Acceptance |
|---|---|---|---|---|---|
| SV-01 | Provider validation and adapters | Sarvam | P0 | Official docs | Contract tests and live round trip with credentials |
| SV-02 | Skill packs, simulation, scoring and replay | Engines | P0 | Shared contract | Evidence validated and replay comparable |
| SV-03 | API, secure demo identity, persistence, migration | Integration | P0 | Shared contract | Owned sessions survive restarts and reject duplicate turns |
| SV-04 | Responsive Interview Arena | Frontend | P0 | Shared contract | Voice and text journey through report and replay |
| SV-05 | Journey verification and release | Integration | P0 | SV-01 through SV-04 | Five runs and deploy smoke check |
| SV-06 | Competency and recommendations | Engines and Frontend | P1 | SV-02 | Progress updates from valid assessments |

## Backend intelligence follow-up

| Workstream | Implementation and acceptance |
|---|---|
| Session recovery | Persist learner transcripts and evaluation leases in session revisions. Restart tests confirm retry reuses speech transcription and expired evaluation work can be reclaimed. |
| Provider and evaluation | Use typed provider failures and metadata. Accept only grounded scores, localize fallback coaching, and verify English and Tamil through live REST. |
| Progression | Expose owner-scoped profiles, mastery history and graph data. Verify profile isolation and evidence provenance. |
| Streaming | Validate cancellation, reconnect, security and latency for both languages before enabling application WebSockets. |
| Persistence expansion | Define migration and rollback for separate normalized records if the aggregate model is replaced. Verify existing session compatibility before applying any production migration. |
| Release | Verify this revision against production PostgreSQL and run the public bilingual browser journeys after deployment. |
