# SkillVerse frontend

Next.js hosts the landing page, scenario setup, simulation studio, report, replay, competency graph, roadmap and practice history. TanStack Query handles API caching and the generated OpenAPI types describe the server payloads.

## Run locally

1. Start FastAPI on port 8000.
2. Run `pnpm install --frozen-lockfile` from this directory.
3. Run `pnpm dev` and open [localhost:3000](http://localhost:3000).

The app uses a same-origin rewrite to FastAPI. Set `BACKEND_URL` before building or running Next if FastAPI is on another origin. Set `NEXT_PUBLIC_API_URL` to the full API base ending in `/api/v1` only when using direct browser-to-API communication. The API must allow the frontend origin in that configuration.

## Verify

- `pnpm check` runs the strict TypeScript check.
- `pnpm build` builds the production frontend.
- `pnpm exec playwright install chromium` installs the Playwright browser.
- `pnpm test:e2e --grep "learner completes" --repeat-each=5` verifies the labeled demo journey against an independently running FastAPI instance with demo mode enabled and no Sarvam key. Use a fresh test database. Run `pnpm test:e2e --grep "mobile navigation"` once to verify the mobile layout. The backend limits new demo identities to eight per minute.
- Set `SKILLVERSE_BROWSER=msedge` to use Microsoft Edge if installed. Set `SKILLVERSE_E2E_URL` to test an existing frontend server.

The browser needs a secure context or localhost for microphone access. The user must actively consent before each voice input component can record. Recording stops after 25 seconds. Browsers that support Opus send compressed audio directly. Other browsers convert the recording to 16 kHz mono PCM WAV. Demo mode provides text input and explicitly labels simulated character responses and assessment.

## Design

The theme uses neutral panels, indigo primary actions and teal for microphone and language states. Design tokens live in `src/app/globals.css`. Typography uses the system UI stack, with a tighter heading rhythm and a more spacious reading line height. Navigation, recording and playback controls include keyboard-accessible alternatives. The input meter reflects measured microphone activity and short CSS transitions respect reduced-motion preferences.

## Live voice regression checks

From backend, run the credentialed API smoke test after configuring SARVAM_API_KEY.

```powershell
uv run python -c "import runpy; runpy.run_path('../scripts/validation/sarvam_live_journey.py', run_name='__main__')"
uv run python -c "import runpy; runpy.run_path('../scripts/validation/sarvam_live_journey.py', run_name='__main__')" --fixtures ../.local-preview/live-fixtures.json
```

Create the ignored .local-preview directory before exporting browser fixtures. The fixture command writes synthetic English and Tamil audio. Run a local frontend against the keyed API, then run the opt-in browser checks from frontend.

```powershell
$env:SKILLVERSE_E2E_URL = 'http://127.0.0.1:3001'
$env:SKILLVERSE_LIVE_FIXTURES = (Resolve-Path '../.local-preview/live-fixtures.json').Path
pnpm test:e2e tests/e2e/live-voice.spec.ts
```

The browser test supplies a virtual microphone with the synthetic clips. It exercises MediaRecorder, WAV conversion, real Sarvam calls, audio playback, assessment, and voice replay.
