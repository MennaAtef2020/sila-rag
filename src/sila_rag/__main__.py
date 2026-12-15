"""Entry point that loads and validates the configuration at startup.

Run it with ``uv run python -m sila_rag``. A missing or invalid variable makes
the process exit with a validation error, which is the startup check required
by Task 1.
"""

from __future__ import annotations

import sys

from pydantic import ValidationError

from sila_rag.config import get_settings


def main() -> int:
    """Load the settings and print the ones that are safe to show.

    Returns:
        ``0`` when the configuration is valid, ``1`` when it is not.
    """
    try:
        settings = get_settings()
    except ValidationError as exc:
        print("Configuration is invalid:\n", file=sys.stderr)
        print(exc, file=sys.stderr)
        return 1

    print("Configuration loaded and validated.")
    for key, value in settings.safe_summary().items():
        print(f"  {key}: {value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
