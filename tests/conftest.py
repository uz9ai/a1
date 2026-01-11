"""Pytest configuration and fixtures for Task Management API tests."""
import pytest
import asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool
from sqlmodel import SQLModel, select, delete

# Import app and database modules
from app.main import app
from app.database import get_session
from app.models import Task


# Test database URL (using SQLite for testing)
TEST_DATABASE_URL = "sqlite+aiosqlite:///./test_tasks.db"

# Create async engine for testing
TESTING_ENGINE = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
    echo=False,
)

# Session factory for testing
TestingSessionLocal = async_sessionmaker(
    TESTING_ENGINE,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


@pytest.fixture(scope="session")
def event_loop():
    """Create event loop for async tests."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="session")
async def engine():
    """Create test engine and initialize tables."""
    async with TESTING_ENGINE.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
    yield TESTING_ENGINE
    async with TESTING_ENGINE.begin() as conn:
        await conn.run_sync(SQLModel.metadata.drop_all)
    await TESTING_ENGINE.dispose()


@pytest.fixture
async def db_session(engine):
    """Get a test database session."""
    async with TestingSessionLocal() as session:
        yield session
        # Rollback any uncommitted changes
        await session.rollback()


@pytest.fixture
async def client(db_session: AsyncSession):
    """Get a test client with database session override."""
    async def override_get_session():
        yield db_session

    app.dependency_overrides[get_session] = override_get_session

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
async def cleanup_tasks(db_session: AsyncSession):
    """Automatically clean up tasks before each test."""
    await db_session.execute(delete(Task))
    await db_session.commit()
    yield
    # Cleanup after test as well
    await db_session.execute(delete(Task))
    await db_session.commit()


@pytest.fixture
async def sample_task(db_session: AsyncSession) -> Task:
    """Create and return a sample task for testing."""
    task = Task(task="Sample test task", time_estimate=60)
    db_session.add(task)
    await db_session.commit()
    await db_session.refresh(task)
    return task
