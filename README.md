# SkillVerse

Speak. Simulate. Improve. Master.

SkillVerse is a Learn a New Skill hackathon project. Interview Arena lets learners rehearse realistic questions in English or Tamil, read evidence-linked coaching, and retry one answer against the original rubric.

## Try SkillVerse

[Open the live app](https://web-production-5a1bf217.up.railway.app) and choose Interview Arena. The public deployment supports English and Tamil practice, coaching, and voice replay.

[Watch the 1:50 bilingual demo](https://github.com/santheesh73/SkillVerse/releases/download/hackathon-demo/SkillVerse-Hackathon-Demo.mp4) or read the [submission draft](SUBMISSION.md).

## Run locally

Install Node.js, pnpm, Python 3.12 or newer, and uv. Start the API and web app in separate terminals.

```powershell
cd backend
Copy-Item .env.example .env
uv sync --locked
uv run alembic upgrade head
uv run uvicorn app.main:app --reload
```

```powershell
cd frontend
Copy-Item .env.example .env.local
pnpm install --frozen-lockfile
pnpm dev
```

Open [SkillVerse](http://localhost:3000) or [API reference](http://localhost:8000/docs). Local mode uses SQLite. Set a server-side Sarvam API key in backend/.env and restart the API to enable live voice and model assessment. Without a key the app runs a labeled text demo with scripted character turns and limited rules-based feedback.

## Verify

From backend, run `uv run ruff check .` and `uv run pytest --basetemp .pytest-run`. From frontend, run `pnpm build`. See [deployment](docs/deployment/production-deployment.md), [architecture](ARCHITECTURE.md), and [verification status](PROJECT_STATUS.md).
