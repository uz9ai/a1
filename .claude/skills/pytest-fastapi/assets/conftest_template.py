"""Pytest configuration and fixtures for FastAPI + SQLModel async testing."""

import pytest
import asyncio
from typing import AsyncGenerator
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.pool import StaticPool

# Import your app and models
from app.main import app
from app.database import get_db, Base
from app.models import *  # noqa: F401, F403


# Test database URL
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


# Create test engine
@pytest.fixture(scope="session")
async def engine():
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


# Create test session
@pytest.fixture
async def db_session(engine) -> AsyncGenerator[AsyncSession, None]:
    async_session = async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with async_session() as session:
        yield session
        await session.rollback()


# Override database dependency
async def override_get_db():
    async with async_sessionmaker(
        engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )() as session:
        yield session


# Create test app with overrides
@pytest.fixture
async def test_app(db_session):
    app.dependency_overrides[get_db] = override_get_db
    yield app
    app.dependency_overrides.clear()


# Sync test client fixture
@pytest.fixture
def client(test_app):
    from fastapi.testclient import TestClient
    return TestClient(test_app)


# Async test client fixture
@pytest.fixture
async def async_client(test_app) -> AsyncGenerator[AsyncClient, None]:
    async with AsyncClient(
        transport=ASGITransport(app=test_app),
        base_url="http://test",
    ) as ac:
        yield ac


# Optional: Test user fixture
@pytest.fixture
async def test_user(db_session):
    from app.models import User
    from app.security import get_password_hash

    user = User(
        email="test@example.com",
        hashed_password=get_password_hash("testpassword"),
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    return user


# Optional: Authentication token fixture
@pytest.fixture
async def auth_token(async_client, test_user):
    response = await async_client.post(
        "/auth/login",
        json={"email": "test@example.com", "password": "testpassword"},
    )
    return response.json()["access_token"]
