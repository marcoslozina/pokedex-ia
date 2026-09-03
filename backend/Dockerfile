FROM python:3.11-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.7 /uv /uvx /usr/local/bin/

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY app ./app

EXPOSE 8000
# --no-sync: sin esto, "uv run" reconcilia el venv contra uv.lock en cada
# arranque del contenedor — incluyendo el grupo [dev] (ruff, pytest), pese a
# que el build ya hizo "uv sync --no-dev". Eso vuelve a bajar paquetes de
# internet al arrancar, justo lo que la imagen ya buildeada debería evitar.
CMD ["uv", "run", "--no-sync", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
