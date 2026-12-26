# Production deployment

Build the API container from the repository root using backend/Dockerfile. Configure a PostgreSQL URL, APP_ENV=production, a Sarvam key, the Supabase project URL and publishable key, and ALLOWED_ORIGINS with the exact HTTPS frontend origin. The container applies Alembic migrations at startup. Set an upstream upload body limit to match the API and run a single API instance while its rate limits are process-local.

Deploy frontend as a Next.js project with frontend as its root. Set NEXT_PUBLIC_API_URL to the HTTPS API base ending in /api/v1. Keep server secrets in the API service. Verify /api/v1/ready, complete a Tamil and English run, and test microphone permission on the public origin.

The app uses an explicitly supported browser demo identity. Keep ENABLE_DEMO=true for the current learner entry point. Enable a public live demo only with an approved credit budget and upstream request controls. The API also accepts Supabase user access tokens. Browser sign-in for Supabase still requires a frontend authentication flow.
