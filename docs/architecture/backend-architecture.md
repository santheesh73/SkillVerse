# Backend architecture

FastAPI routes validate requests and resolve ownership. LearningService coordinates turn checkpoints, evaluation, retry and progression. The repository encapsulates SQLAlchemy transactions and compare-and-swap revision checks. Skill packs supply scenario content and rubrics. The Sarvam client adapts model and speech calls with bounded timeouts.
