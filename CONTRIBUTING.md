# Contributing

Read AGENTS.md and use the root README to start the app. Regenerate the OpenAPI snapshot and TypeScript types when changing route contracts. Run the backend tests and frontend checks before publishing changes. Keep provider credentials and learner recordings out of commits.

## Regenerate contracts

From backend, run `uv run python -m app.export_contracts`. From frontend, run `pnpm dlx openapi-typescript@7.13.0 ../shared/contracts/openapi.json -o src/lib/api/schema.generated.ts`.
