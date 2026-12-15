"""Connectivity checks for the PostgreSQL (pgvector) and Redis services."""

from __future__ import annotations

import psycopg
import redis

from sila_rag.config import Settings

CONNECT_TIMEOUT_SECONDS = 5


def check_postgres(settings: Settings) -> dict[str, str]:
    """Connect to PostgreSQL and read the server and pgvector versions.

    Args:
        settings: Validated application settings.

    Returns:
        A mapping with the ``server`` version string and the ``pgvector``
        extension version.

    Raises:
        psycopg.Error: If the connection or a query fails.
        RuntimeError: If the connection works but the ``vector`` extension is
            missing, which means the init script did not run.
    """
    with (
        psycopg.connect(
            settings.build_database_url(), connect_timeout=CONNECT_TIMEOUT_SECONDS
        ) as conn,
        conn.cursor() as cur,
    ):
        cur.execute("SELECT version()")
        row = cur.fetchone()
        server = row[0] if row else "unknown"
        cur.execute("SELECT extversion FROM pg_extension WHERE extname = 'vector'")
        extension = cur.fetchone()

    if extension is None:
        raise RuntimeError(
            "the vector extension is missing; create it without touching your data: "
            f"docker compose exec postgres psql -U {settings.postgres_user} "
            f'-d {settings.postgres_db} -c "CREATE EXTENSION IF NOT EXISTS vector;"'
        )

    return {"server": server, "pgvector": extension[0]}


def check_redis(settings: Settings) -> str:
    """Ping the Redis instance and return its reply.

    Args:
        settings: Validated application settings.

    Returns:
        The reply of the ``PING`` command, normally ``PONG``.

    Raises:
        redis.RedisError: If Redis cannot be reached.
    """
    client = redis.Redis.from_url(
        settings.redis_url,
        socket_connect_timeout=CONNECT_TIMEOUT_SECONDS,
        socket_timeout=CONNECT_TIMEOUT_SECONDS,
    )
    try:
        reply = client.ping()
    finally:
        client.close()
    return "PONG" if reply else "unexpected reply"
