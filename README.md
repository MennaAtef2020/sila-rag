# Sila_Rag - Task 1: Environment & Infrastructure

Task 1 sets up the shared development environment for Sila_Rag: Python 3.12 with
`uv`, PostgreSQL 16 with `pgvector` and Redis running in Docker Compose with
health checks, validated application settings, and automatic code quality checks
on every commit.

No retrieval or agent code is part of this task. Later tasks add the RAG tool and
the agents that call it.

## What is in the repository

```
.
├── docker-compose.yml          # PostgreSQL (pgvector) + Redis, both with health checks
├── docker/postgres/init.sql    # creates the vector extension on the first start
├── pyproject.toml              # dependencies, uv project metadata, Ruff and pytest config
├── .python-version             # pins the interpreter for the whole team (3.12)
├── uv.lock                     # exact, reproducible dependency versions (commit this file)
├── .env.example                # every setting the app needs, with local defaults
├── .gitignore                  # excludes .env, caches and virtualenvs
├── .pre-commit-config.yaml     # Ruff + file hygiene + pytest before each commit
├── src/sila_rag/config.py      # pydantic-settings model, validated at startup
├── src/sila_rag/db.py          # PostgreSQL/pgvector and Redis connectivity checks
├── src/sila_rag/__main__.py    # loads the settings: `uv run python -m sila_rag`
├── scripts/check_setup.py      # runs all Task 1 acceptance checks
└── tests/test_config.py        # settings validation tests
```

## Prerequisites (Windows)

1. **Docker Desktop** with the WSL2 backend, running. Check it in PowerShell:

   ```powershell
   docker --version
   docker compose version
   ```

   The two images need roughly 1.5 GB of disk. If `C:` is low on space, free some
   before pulling them, or move Docker's disk image to another drive in
   Docker Desktop > Settings > Resources > Advanced.

2. **uv** (installs Python 3.12 itself, no separate Python install needed):

   ```powershell
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   uv --version
   ```

3. **Git**:

   ```powershell
   git --version
   ```

## Setup

Run these from the project folder in PowerShell.

```powershell
# 1. create the local environment file (never committed)
Copy-Item .env.example .env

# 2. install the exact dependency set from uv.lock and create .venv
uv sync

# 3. start PostgreSQL and Redis in the background
docker compose up -d

# 4. wait until both containers report "healthy"
docker compose ps

# 5. confirm the configuration loads and both services answer
uv run python scripts/check_setup.py

# 6. install the git hooks (once, after `git init`)
uv run pre-commit install
```

Expected output of step 5:

```
1. Settings
   ...
   PASS  environment variables loaded and validated
2. PostgreSQL + pgvector
   server: PostgreSQL 16...
   pgvector: 0.8...
   PASS  connection open and vector extension installed
3. Redis
   reply: PONG
   PASS  Redis answered PING

All Task 1 service checks passed.
```

## Daily commands

| Task | Command |
| --- | --- |
| Start the services | `docker compose up -d` |
| Stop the services (keeps data) | `docker compose down` |
| Stop and delete the data volumes (deletes all local data) | `docker compose down -v` |
| Service status and health | `docker compose ps` |
| Container logs | `docker compose logs -f postgres` |
| Add or update a dependency | `uv add <package>` (commit `uv.lock` too) |
| Add a dev dependency | `uv add --dev <package>` |
| Lint and format | `uv run ruff check --fix .` and `uv run ruff format .` |
| Run the tests | `uv run pytest` |
| Run all hooks by hand | `uv run pre-commit run --all-files` |
| Validate the configuration only | `uv run python -m sila_rag` |

## Acceptance criteria

| Criterion from the brief | How it is met | How to check |
| --- | --- | --- |
| `uv sync` installs all dependencies | `pyproject.toml` + `uv.lock` | `uv sync` |
| `uv.lock` generated and maintained | committed lock file, updated by `uv add`/`uv lock` | `uv lock --check` |
| `docker compose up -d` starts both services healthy | `docker-compose.yml` with `pg_isready` and `redis-cli ping` health checks | `docker compose ps` shows `healthy` twice |
| Environment variables loaded and validated at startup | pydantic-settings model in `src/sila_rag/config.py` | `uv run python -m sila_rag` |
| Sensitive credentials excluded from Git | `.env` in `.gitignore`, `.env.example` holds placeholders only | `git status` never lists `.env` |
| Pre-commit hooks check, fix and block commits | `.pre-commit-config.yaml` | `uv run pre-commit run --all-files` |
| Ruff linting and formatting | `[tool.ruff]` in `pyproject.toml` | `uv run ruff check .` / `uv run ruff format --check .` |
| Google-style docstrings on public code | `pydocstyle` convention `google`, rule `D` enabled | `uv run ruff check .` |

## Notes and decisions

- **Ports** are configurable through `.env` (`POSTGRES_PORT`, `REDIS_PORT`). If
  something already uses 5432 on the machine, set `POSTGRES_PORT=5433` and
  `POSTGRES_HOST=localhost` in `.env`; the app follows the same file.
- **`pgvector`** is installed by `docker/postgres/init.sql`, which runs only when
  the data volume is empty. If an older volume is reused and the extension is
  missing, create it in place without touching the data:

  ```powershell
  docker compose exec postgres psql -U sila -d sila_rag -c "CREATE EXTENSION IF NOT EXISTS vector;"
  ```

- **`docker compose down -v` deletes the volumes**, so the local database and
  cache are lost. Nothing in this task needs it; use plain `docker compose down`
  to stop the services and keep the data.
- **Ports are published on `127.0.0.1` only**, so PostgreSQL and Redis are not
  reachable from other machines on the network.
- **`.env` is required**: `docker compose` stops with an error if
  `POSTGRES_PASSWORD` is not set, instead of falling back to a known default.
- **Passwords** in `.env` are for local development only. The settings model
  requires at least 8 characters and never prints the value.
- **Tests** are wired into pre-commit, so a failing test blocks the commit.
- **Interpreter** is pinned to Python 3.12 in `.python-version`, so every machine
  runs the same version. `uv` downloads it on the first `uv sync`; nothing needs
  to be installed system-wide.

## Troubleshooting

| Symptom | Cause and fix |
| --- | --- |
| `docker compose up -d` stops with "POSTGRES_PASSWORD is required" | There is no `.env`. Run `Copy-Item .env.example .env` first. |
| `docker compose up -d` fails with "port is already allocated" | Something already listens on 5432 or 6379. Set `POSTGRES_PORT=5433` (and/or `REDIS_PORT=6380`) in `.env`, then `docker compose up -d` again. |
| `docker compose ps` shows `starting` for a long time | First start initialises the database. Wait ~30 s, then `docker compose logs postgres`. |
| "cannot connect to the Docker daemon" | Docker Desktop is not running. Start it and wait for the whale icon to stop animating. |
| `check_setup.py` says the `vector` extension is missing | The data volume predates `init.sql`. Create it in place: `docker compose exec postgres psql -U sila -d sila_rag -c "CREATE EXTENSION IF NOT EXISTS vector;"`. Do not use `down -v` unless you mean to delete the local data. |
| `pre-commit install` says it refuses because `core.hooksPath` is set | A global git config sets hooks elsewhere: `git config --unset-all core.hooksPath`, then install again. |
| `uv sync` downloads Python on the first run | Expected: `.python-version` pins 3.12 and `uv` fetches it once into its cache. |
