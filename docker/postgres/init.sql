-- Runs once, on the first start of an empty postgres_data volume.
-- pgvector is the vector extension used by later Sila_Rag tasks.
CREATE EXTENSION IF NOT EXISTS vector;
