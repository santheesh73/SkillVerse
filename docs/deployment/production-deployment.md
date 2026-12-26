# Production deployment

Railway runs three services in one environment. The Next.js web service has the public HTTPS domain. The FastAPI service and PostgreSQL stay on the private project network. Requests under /api/v1 use the same public web origin.

| Service | Configuration |
|---|---|
| PostgreSQL | Provision the Railway PostgreSQL service and keep its database URL private |
| API | Root build context, backend/Dockerfile, API_BIND_HOST=::, PORT=8000, APP_ENV=production, DATABASE_URL referencing PostgreSQL, ENABLE_DEMO=true |
| Web | Root build context, frontend/Dockerfile, PORT=3000, BACKEND_URL pointing to the private API on port 8000 |

Set RAILWAY_DOCKERFILE_PATH on each application service to its Dockerfile path. Set BACKEND_URL before the web build so Next.js embeds the private proxy destination. Store SARVAM_API_KEY only in the API service's secrets. Set ALLOWED_ORIGINS to the public web origin. The API container applies Alembic migrations at startup.

The judging experience uses the documented guest entry point. Supabase is optional with guest entry enabled. If configuring Supabase, supply both SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY. Keep a single API replica while limits are process-local.

Verify /api/v1/ready and /api/v1/health through the public domain. Then run the opt-in browser tests in frontend/README.md with SKILLVERSE_E2E_URL set to the public HTTPS URL. Confirm both languages complete recording, playback, evidence-linked assessment, spoken coaching, and voice replay.

[Dockerfile selection](https://docs.railway.com/builds/dockerfiles) · [Private PostgreSQL](https://docs.railway.com/databases/postgresql) · [CLI deployments](https://docs.railway.com/cli/up)
