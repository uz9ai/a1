---
name: pytest-fastapi
description: |
  Generate pytest tests for FastAPI applications with SQLModel async support.
  Use when writing unit tests, integration tests, or test-driven development for
  FastAPI apps with async database operations.
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
---

## Before Implementation

Gather context to ensure successful test generation:

| Source | Gather |
|--------|--------|
| **Codebase** | App structure, models, database config, existing test patterns |
| **Conversation** | User's specific requirements (database type, async/sync needs) |
| **Skill References** | Domain patterns from `references/` (fixtures, async patterns, SQLModel) |
| **User Guidelines** | Project-specific conventions, test file locations |

## Testing Patterns

### Sync Tests (TestClient)

Use regular `def` functions with `TestClient`:

```python
from fastapi.testclient import TestClient
from .main import app

client = TestClient(app)

def test_read_items():
    response = client.get("/items/")
    assert response.status_code == 200
    assert response.json() == [{"id": 1, "name": "item1"}]
```

### Async Tests (AsyncClient)

Use `async def` with `@pytest.mark.anyio` and `AsyncClient`:

```python
import pytest
from httpx import ASGITransport, AsyncClient
from .main import app

@pytest.mark.anyio
async def test_create_item():
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.post("/items/", json={"name": "item"})
    assert response.status_code == 200
```

## SQLModel Async Fixtures

### Database Session Fixture

```python
import pytest
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.pool import StaticPool
from .database import get_session
from .models import Base

TEST_DATABASE_URL = "sqlite+aiosqlite:///./test.db"

engine = create_async_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

async def override_get_session():
    async with TestingSessionLocal() as session:
        yield session

@pytest.fixture(scope="session")
async def db_engine():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()

@pytest.fixture
async def session(db_engine):
    async with TestingSessionLocal() as session:
        yield session
        await session.rollback()
```

### Test App with Overrides

```python
@pytest.fixture
def app(db_engine):
    from fastapi import FastAPI
    from .database import get_session
    from .main import app as main_app

    app = FastAPI()
    app.include_router(main_app.router)

    app.dependency_overrides[get_session] = override_get_session
    yield app
    app.dependency_overrides.clear()
```

## Unit Test Patterns

### Testing Endpoints with Mocked Dependencies

```python
from unittest.mock import AsyncMock, patch
from .services import ItemService

@pytest.fixture
def mock_service():
    return AsyncMock(spec=ItemService)

@pytest.mark.anyio
async def test_get_item_with_mock(mock_service):
    mock_service.get_item.return_value = {"id": 1, "name": "test"}

    with patch("routers.items.get_item_service", return_value=mock_service):
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/items/1")

    assert response.status_code == 200
    assert response.json()["name"] == "test"
```

### Testing Validation Errors

```python
def test_create_item_validation_error():
    response = client.post(
        "/items/",
        json={"name": ""}  # Invalid: empty name
    )
    assert response.status_code == 422
    assert "detail" in response.json()
```

## Integration Test Patterns

### Test with Real Database

```python
@pytest.mark.anyio
async def test_create_and_read_item(session, app):
    # Create
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        create_response = await client.post(
            "/items/",
            json={"name": "integration_test"}
        )
    assert create_response.status_code == 200
    item_id = create_response.json()["id"]

    # Read
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        read_response = await client.get(f"/items/{item_id}")
    assert read_response.status_code == 200
    assert read_response.json()["name"] == "integration_test"
```

### Testing Error Scenarios

```python
def test_item_not_found():
    response = client.get("/items/99999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Item not found"

def test_unauthorized():
    response = client.get("/items/", headers={"Authorization": "Bearer invalid"})
    assert response.status_code == 401
```

## Best Practices

1. Use `@pytest.mark.anyio` for async test functions
2. Use `AsyncClient` with `ASGITransport` for async endpoints
3. Test both success (2xx) and error (4xx, 5xx) responses
4. Isolate tests with fresh database sessions
5. Use `dependency_overrides` for testing with real/fake dependencies
6. Keep test files in `tests/` directory with `test_` prefix
7. Use `pytest.ini` or `pyproject.toml` for configuration

## Common Assertions

```python
# Status codes
assert response.status_code == 200
assert response.status_code == 201
assert response.status_code == 404
assert response.status_code == 422
assert response.status_code == 500

# JSON response
assert response.json() == {"id": 1, "name": "item"}
assert response.json()["id"] == 1

# Headers
assert response.headers["content-type"] == "application/json"

# Cookies
assert "session_id" in response.cookies
```

## Test Organization

```
tests/
├── conftest.py           # Shared fixtures
├── unit/
│   └── test_models.py    # Model validation tests
├── integration/
│   └── test_api.py       # API endpoint tests
└── conftest.py           # App fixtures
```

## Dependencies

Install required packages:
```bash
pip install httpx pytest pytest-asyncio aiosqlite
```

Run tests:
```bash
pytest -v --cov=app
```
