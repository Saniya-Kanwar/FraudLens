import time
from typing import Generator, Optional, Any
from sqlalchemy import create_engine, text
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.pool import QueuePool, StaticPool
from app.core.config import settings

db_uri = settings.SQLALCHEMY_DATABASE_URI

engine_kwargs = {
    "echo": False,
    "pool_pre_ping": True,
}

if db_uri.startswith("sqlite"):
    engine_kwargs.update({
        "connect_args": {"check_same_thread": False},
        "poolclass": StaticPool if ":memory:" in db_uri else None,
    })
    if engine_kwargs["poolclass"] is None:
        del engine_kwargs["poolclass"]
else:
    # PostgreSQL settings with connection pooling & fast failover timeout
    engine_kwargs.update({
        "pool_size": settings.DB_POOL_SIZE,
        "max_overflow": settings.DB_MAX_OVERFLOW,
        "pool_recycle": settings.DB_POOL_RECYCLE,
        "pool_timeout": 5,
        "connect_args": {"connect_timeout": 5},
    })

engine = create_engine(db_uri, **engine_kwargs)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    FastAPI dependency yielding a scoped database session.
    Automatically closes the session after request processing.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def check_db_connection(target_bind: Optional[Any] = None) -> dict:
    """
    Executes a real SQL query to verify database connectivity and measure latency.
    Accepts an optional session or engine to support dependency injection in tests.
    """
    start_time = time.time()
    try:
        bind = target_bind or engine
        if hasattr(bind, "execute"):
            result = bind.execute(text("SELECT 1;")).scalar()
            dialect_name = bind.bind.dialect.name if hasattr(bind, "bind") and bind.bind else "unknown"
        else:
            with bind.connect() as connection:
                result = connection.execute(text("SELECT 1;")).scalar()
                dialect_name = bind.dialect.name
        
        latency_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "status": "healthy",
            "connected": result == 1,
            "latency_ms": latency_ms,
            "dialect": dialect_name,
        }
    except Exception as exc:
        latency_ms = round((time.time() - start_time) * 1000, 2)
        return {
            "status": "unhealthy",
            "connected": False,
            "latency_ms": latency_ms,
            "dialect": engine.dialect.name if hasattr(engine, "dialect") else "unknown",
            "error": str(exc),
        }
