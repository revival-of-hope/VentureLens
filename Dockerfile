# syntax=docker/dockerfile:1

FROM ghcr.io/astral-sh/uv:0.9.28@sha256:59240a65d6b57e6c507429b45f01b8f2c7c0bbeee0fb697c41a39c6a8e3a4cfb AS uv

FROM python:3.13.7-slim-bookworm@sha256:adafcc17694d715c905b4c7bebd96907a1fd5cf183395f0ebc4d3428bd22d92d AS dependencies
WORKDIR /app
COPY --from=uv /uv /uvx /usr/local/bin/
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1
COPY pyproject.toml uv.lock .python-version ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-dev --no-install-project

FROM dependencies AS test
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked --no-install-project
COPY code ./code
COPY data ./data
COPY artifacts ./artifacts
COPY .streamlit ./.streamlit
COPY pytest.ini ./
RUN uv run --frozen --no-sync pytest code/tests -q

FROM python:3.13.7-slim-bookworm@sha256:adafcc17694d715c905b4c7bebd96907a1fd5cf183395f0ebc4d3428bd22d92d AS runtime
WORKDIR /app
RUN groupadd --gid 10001 venturelens \
    && useradd --uid 10001 --gid 10001 --create-home venturelens
COPY --from=uv /uv /usr/local/bin/uv
COPY --from=dependencies /opt/venv /opt/venv
COPY pyproject.toml uv.lock .python-version ./
COPY LICENSE ./
COPY code/app.py code/venturelens_cli.py code/rolling_validation.py ./code/
COPY code/venturelens ./code/venturelens
COPY data ./data
COPY artifacts ./artifacts
COPY .streamlit ./.streamlit
ENV PATH="/opt/venv/bin:$PATH" \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_PYTHON_DOWNLOADS=never \
    UV_CACHE_DIR=/tmp/uv \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    HOME=/tmp/venturelens
LABEL org.opencontainers.image.title="VentureLens" \
      org.opencontainers.image.description="SEC crowdfunding operating research dashboard"
USER 10001:10001
EXPOSE 8501
HEALTHCHECK --interval=10s --timeout=3s --start-period=25s --retries=5 \
    CMD ["python", "-c", "import urllib.request; o=urllib.request.build_opener(urllib.request.ProxyHandler({})); assert o.open('http://127.0.0.1:8501/_stcore/health', timeout=2).status == 200"]
CMD ["uv", "run", "--offline", "--frozen", "--no-sync", "--no-dev", "streamlit", "run", "code/app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true", "--server.fileWatcherType=none", "--browser.gatherUsageStats=false"]
