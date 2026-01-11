# FastAPI Pytest Testing Reference

## Core Dependencies

```toml
# pyproject.toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
addopts = "-v --tb=short"

[tool.pytest]
asyncio_mode = "auto"
```

```bash
pip install pytest pytest-asyncio httpx aiosqlite
```

## TestClient vs AsyncClient

| Scenario | Client | Test Style |
|----------|--------|------------|
| Sync endpoints | `TestClient` | `def test_...()` |
| Async endpoints | `AsyncClient` + `@pytest.mark.anyio` | `async def test_...()` |
| Dependency overrides | Either | Both work |

## Async SQLModel Setup

```python
# database.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "sqlite+aiosqlite:///./data.db"

engine = create_async_engine(DATABASE_URL, echo=True)
AsyncSessionLocal = sessionmaker(
    engine, class_=AsyncSession, expire_on_commit=False
)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
```

```python
# conftest.py
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import StaticPool
from .database import get_db, Base

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest.fixture(scope="function")
async def async_engine():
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

@pytest.fixture
async def db_session(async_engine):
    async_session = async_sessionmaker(
        async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with async_session() as session:
        yield session
        await session.rollback()
```

## Dependency Overrides

```python
@pytest.fixture
def app(async_engine, db_session):
    from fastapi import FastAPI
    from .main import app as main_app
    from .database import get_db

    app = FastAPI()
    app.include_router(main_app.router)

    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    yield app
    app.dependency_overrides.clear()
```

## Testing CRUD Operations

```python
# tests/test_items.py
import pytest
from httpx import ASGITransport, AsyncClient

@pytest.mark.anyio
async def test_create_item(app):
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.post(
            "/items/",
            json={"name": "Test Item", "description": "A test item"}
        )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "Test Item"
    assert "id" in data

@pytest.mark.anyio
async def test_read_items(app):
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.get("/items/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@pytest.mark.anyio
async def test_read_item_not_found(app):
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.get("/items/99999")
    assert response.status_code == 404

@pytest.mark.anyio
async def test_update_item(app):
    # Create first
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        create = await client.post(
            "/items/",
            json={"name": "Original"}
        )
    item_id = create.json()["id"]

    # Update
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.put(
            f"/items/{item_id}",
            json={"name": "Updated"}
        )
    assert response.status_code == 200
    assert response.json()["name"] == "Updated"

@pytest.mark.anyio
async def test_delete_item(app):
    # Create first
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        create = await client.post(
            "/items/",
            json={"name": "To Delete"}
        )
    item_id = create.json()["id"]

    # Delete
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.delete(f"/items/{item_id}")
    assert response.status_code == 204

    # Verify deleted
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        get_response = await client.get(f"/items/{item_id}")
    assert get_response.status_code == 404
```

## Authentication Testing

```python
# tests/test_auth.py
import pytest
from httpx import ASGITransport, AsyncClient

@pytest.mark.anyio
async def test_login_success(app):
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.post(
            "/auth/login",
            json={"username": "testuser", "password": "testpass"}
        )
    assert response.status_code == 200
    assert "access_token" in response.json()

@pytest.mark.anyio
async def test_protected_route_without_token(app):
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.get("/users/me")
    assert response.status_code == 401

@pytest.mark.anyio
async def test_protected_route_with_token(app):
    # Get token first
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        login = await client.post(
            "/auth/login",
            json={"username": "testuser", "password": "testpass"}
        )
    token = login.json()["access_token"]

    # Access protected route
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.get(
            "/users/me",
            headers={"Authorization": f"Bearer {token}"}
        )
    assert response.status_code == 200
```

## Validation Error Testing

```python
@pytest.mark.anyio
async def test_create_item_validation_error(app):
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.post(
            "/items/",
            json={"name": ""}  # Missing required field
        )
    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any("name" in str(e.get("loc", [])) for e in errors)

@pytest.mark.anyio
async def test_create_item_missing_body(app):
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        response = await client.post("/items/")
    assert response.status_code == 422
```

## Mocking External Services

```python
# tests/test_external.py
import pytest
from unittest.mock import AsyncMock, patch
from httpx import ASGITransport, AsyncClient

@pytest.mark.anyio
async def test_external_api_call(app):
    mock_response = {"status": "ok", "data": [1, 2, 3]}

    with patch("routers.external.httpx.get", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = mock_response

        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get("/external/data")

    assert response.status_code == 200
    assert response.json() == mock_response
```

## Fixtures for Test Data

```python
# conftest.py
@pytest.fixture
async def test_user(db_session):
    from .models import User
    user = User(email="test@example.com", hashed_password="hashed")
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    yield user

@pytest.fixture
async def test_items(db_session, test_user):
    from .models import Item
    items = [
        Item(name="Item 1", owner_id=test_user.id),
        Item(name="Item 2", owner_id=test_user.id),
    ]
    for item in items:
        db_session.add(item)
    await db_session.commit()
    for item in items:
        await db_session.refresh(item)
    yield items
```

## Pytest Configuration

```toml
# pyproject.toml
[tool.pytest.ini_options]
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
asyncio_mode = "auto"
addopts = """
    -v
    --tb=short
    --strict-markers
    --cov=app
    --cov-report=term-missing
"""
filterwarnings = [
    "ignore::DeprecationWarning",
    "ignore::pytest.PytestUnraisableExceptionWarning",
]
```

## Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=html

# Run specific test file
pytest tests/test_items.py

# Run specific test
pytest tests/test_items.py::test_create_item

# Run with verbose output
pytest -v

# Run in parallel
pytest -n auto
```
