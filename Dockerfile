# AccessPath for a public cloud host (Render free web service). See deploy/README.md.
# No browser is installed: audits run in Notte-hosted Chromium (ACCESSPATH_BROWSER_PROVIDER=notte).

# ---- the web UI
FROM node:22-slim AS web
WORKDIR /app/web
COPY web/package.json web/package-lock.json ./
# The lock file was written on a Mac, so it names only the Mac builds of rollup's and esbuild's native parts
# (npm/cli#4828): add the Linux builds of the exact same versions.
RUN npm ci --no-audit --no-fund \
 && ARCH=$(node -p "process.arch") \
 && npm install --no-save --no-audit --no-fund \
      "@rollup/rollup-linux-${ARCH}-gnu@$(node -p "require('rollup/package.json').version")" \
      "@esbuild/linux-${ARCH}@$(node -p "require('esbuild/package.json').version")"
COPY web/ ./
RUN npm run build

# ---- the server
FROM python:3.11-slim
COPY --from=ghcr.io/astral-sh/uv:0.11.19 /uv /usr/local/bin/uv
ENV PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 \
    ACCESSPATH_CLOUD=1 \
    ACCESSPATH_NO_DOTENV=1 \
    ACCESSPATH_DATA_DIR=/data \
    ACCESSPATH_BROWSER_PROVIDER=notte \
    ACCESSPATH_ESCALATION_MODEL= \
    ACCESSPATH_LLM_CACHE=0
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --extra cloud --no-install-project
COPY backend/accesspath ./accesspath
RUN uv sync --frozen --no-dev --extra cloud && rm -rf /root/.cache
COPY --from=web /app/web/dist /app/web/dist
RUN useradd --create-home --uid 10001 app && mkdir -p /data && chown app /data
USER app
EXPOSE 10000
CMD ["/app/backend/.venv/bin/python", "-m", "accesspath.cli", "serve"]
