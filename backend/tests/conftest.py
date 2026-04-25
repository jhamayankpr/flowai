import os

os.environ.setdefault(
    "DATABASE_URL", "postgresql+asyncpg://flowai:flowai@localhost:5432/flowai"
)
os.environ.setdefault("DATABASE_URL_SYNC", "postgresql://flowai:flowai@localhost:5432/flowai")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/0")
os.environ.setdefault("CELERY_BROKER_URL", "redis://localhost:6379/1")
os.environ.setdefault("CELERY_RESULT_BACKEND", "redis://localhost:6379/2")
os.environ.setdefault("NEXTAUTH_SECRET", "test-secret-for-pytest")
os.environ.setdefault("ANTHROPIC_API_KEY", "test")
