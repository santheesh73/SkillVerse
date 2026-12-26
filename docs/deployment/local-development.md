# Local development

Follow the root README to run the web app and API. The default backend uses SQLite for a fast local setup. Run docker compose up --build from the root for PostgreSQL and the containerized API, then start the web app separately. Use backend/.env for optional live Sarvam configuration.

After configuring a Sarvam key, run the credentialed English and Tamil audio check from backend with `uv run python -c "import runpy; runpy.run_path('../scripts/validation/sarvam_roundtrip.py', run_name='__main__')"`. It synthesizes and transcribes sample speech in memory.
