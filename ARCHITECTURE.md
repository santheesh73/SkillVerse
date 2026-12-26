# SkillVerse architecture

Next.js presents the learner journey. FastAPI owns session transitions, request validation and ownership. Versioned YAML skill packs and provider-independent engines define the learning experience. The Sarvam adapter is the sole outbound model boundary. SQLAlchemy stores session checkpoints and derived reports in PostgreSQL, or SQLite for local development.

The frontend consumes the versioned REST contract. Push-to-talk uses bounded multipart uploads and returns a checkpoint plus optional synthesized audio. Completion is separately retryable. Replay uses the original competency rubric and stays separate from retention evidence.
