"""Check the Task 1 acceptance criteria against the running services.

Run it with ``uv run python scripts/check_setup.py`` after
``docker compose up -d``. It validates the settings, then opens a real
connection to PostgreSQL (including pgvector) and to Redis.
"""

from __future__ import annotations

import psycopg
import redis
from pydantic import ValidationError

from sila_rag.config import get_settings
from sila_rag.db import check_postgres, check_redis


def main() -> int:
    """Run every check and report each result.

    Returns:
        ``0`` when all checks pass, ``1`` otherwise.
    """
    print("1. Settings")
    try:
        settings = get_settings()
    except ValidationError as exc:
        print("   FAIL  configuration is invalid")
        print(exc)
        return 1
    for key, value in settings.safe_summary().items():
        print(f"   {key}: {value}")
    print("   PASS  environment variables loaded and validated")

    print("2. PostgreSQL + pgvector")
    try:
        info = check_postgres(settings)
    except (psycopg.Error, RuntimeError) as exc:
        print(f"   FAIL  {exc}")
        return 1
    print(f"   server: {info['server']}")
    print(f"   pgvector: {info['pgvector']}")
    print("   PASS  connection open and vector extension installed")

    print("3. Redis")
    try:
        reply = check_redis(settings)
    except redis.RedisError as exc:
        print(f"   FAIL  {exc}")
        return 1
    print(f"   reply: {reply}")
    print("   PASS  Redis answered PING")

    print("\nAll Task 1 service checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
