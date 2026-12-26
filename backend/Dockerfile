FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /bin/uv
WORKDIR /workspace
COPY backend/pyproject.toml backend/uv.lock /workspace/backend/
WORKDIR /workspace/backend
RUN uv sync --frozen --no-dev
COPY backend/app ./app
COPY backend/alembic.ini ./
COPY database /workspace/database
COPY skill-packs /workspace/skill-packs
EXPOSE 8000
USER 10001:10001
CMD ["sh", "-c", ".venv/bin/alembic upgrade head && exec .venv/bin/uvicorn app.main:app --host ${API_BIND_HOST:-0.0.0.0} --port ${PORT:-8000} --timeout-keep-alive 30"]
