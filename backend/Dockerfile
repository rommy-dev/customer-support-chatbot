# API FastAPI (Python 3.12).

FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.11.18 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    PATH="/app/backend/.venv/bin:$PATH"

WORKDIR /app/backend

# Dépendances d'abord (couche mise en cache tant que uv.lock ne change pas).
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --frozen --no-dev --no-install-project

COPY . .

EXPOSE 8000

# Au démarrage : migrations, seed au premier lancement seulement (--if-empty), puis l'API.
CMD ["sh", "-c", "alembic upgrade head && python -m scripts.seed --if-empty && exec uvicorn app.main:app --host 0.0.0.0 --port 8000"]
