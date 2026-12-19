FROM ghcr.io/astral-sh/uv:0.14.0@sha256:63f073253f2826c7776cfd6072c08003422c4ada0ed87c7edc734ad2358f2c7f AS uv

FROM python:3.13-slim@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534 AS base
ENV PATH=/app/.venv/bin:$PATH PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

FROM base AS build
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_PYTHON_DOWNLOADS=never UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-default-groups --no-install-project
COPY src src
RUN uv sync --frozen --no-default-groups --no-editable

# El modelo de vectores (ADR-005): revisión fija y huella comprobada. No se descarga al ejecutar
FROM scratch AS model
ADD --chmod=444 --checksum=sha256:ca456c06b3a9505ddfd9131408916dd79290368331e7d76bb621f1cba6bc8665 \
    https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx/model.onnx /
ADD --chmod=444 --checksum=sha256:0b44a9d7b51c3c62626640cda0e2c2f70fdacdc25bbbd68038369d14ebdf4c39 \
    https://huggingface.co/intfloat/multilingual-e5-small/resolve/614241f622f53c4eeff9890bdc4f31cfecc418b3/onnx/tokenizer.json /

FROM build AS test
RUN uv sync --frozen
COPY --from=model / /models/embedder/
COPY tests tests
USER 10001
CMD ["pytest", "-m", "integration", "-p", "no:cacheprovider"]

FROM build AS search-build
RUN uv sync --frozen --no-default-groups --group search --no-editable

FROM base AS indexer
COPY --from=search-build /app/.venv .venv
COPY --from=model / /models/embedder/
COPY corpus corpus
USER 10001
ENTRYPOINT ["python", "-m", "fact_checker.indexer"]

FROM base AS runtime
COPY --from=build /app/.venv .venv
USER 10001
CMD ["uvicorn", "--factory", "fact_checker.api.main:build_app", "--host", "0.0.0.0", "--port", "8000"]
