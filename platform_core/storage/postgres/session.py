"""Async SQLAlchemy engine and session factory."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from functools import lru_cache
from typing import TypeAlias

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from platform_core.shared.settings import settings

AsyncSessionFactory: TypeAlias = async_sessionmaker[AsyncSession]


@lru_cache(maxsize=1)
def _engine():
    """Create the async engine lazily so importing this module is cheap.

    A pool is sized modestly to fit the API and worker on a single Postgres
    without exhausting connections.
    """

    return create_async_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_size=10,
        max_overflow=10,
        future=True,
    )


@lru_cache(maxsize=1)
def get_session_factory() -> AsyncSessionFactory:
    """Return the cached :class:`async_sessionmaker`.

    The factory is safe to share across coroutines; each call yields an
    independent ``AsyncSession``.
    """

    return async_sessionmaker(
        bind=_engine(),
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
        autocommit=False,
    )


@asynccontextmanager
async def session_scope() -> AsyncIterator[AsyncSession]:
    """Context-manage a session with commit/rollback semantics.

    Commits on successful exit, rolls back on exception, always closes.
    Use this from worker code; FastAPI dependencies prefer
    :func:`get_session`.
    """

    factory = get_session_factory()
    session: AsyncSession = factory()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency that yields a transactional session per request."""

    async with session_scope() as session:
        yield session
