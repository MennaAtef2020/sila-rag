"""Sila_Rag - retrieval service for the Sila knowledge base.

Task 1 covers the development environment only: typed settings, Docker services
(PostgreSQL with pgvector, and Redis), linting, formatting and pre-commit hooks.
Retrieval code arrives in later tasks.
"""

from sila_rag.config import Settings, get_settings

__all__ = ["Settings", "get_settings"]
__version__ = "0.1.0"
