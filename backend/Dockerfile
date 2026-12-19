FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv

FROM python:3.13-slim@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534 AS base
ENV PATH=/app/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

FROM base AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src src
RUN uv sync --frozen --no-dev --no-editable

FROM build AS test
RUN uv sync --frozen
COPY tests tests
USER 10001
CMD ["pytest", "-m", "integration", "-p", "no:cacheprovider"]

FROM base AS runtime
COPY --from=build /app/.venv .venv
USER 10001
CMD ["uvicorn", "--factory", "fact_checker.api.main:build_app", "--host", "0.0.0.0", "--port", "8000"]
