# Testing Patterns in FastAPI

## Basic TestClient Usage

```python
# tests/test_main.py
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello World"}

def test_create_user():
    response = client.post(
        "/users/",
        json={"email": "test@example.com", "password": "secret123"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert "id" in data
```

## Async Testing with httpx

```python
# tests/conftest.py
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.database import get_db, Base
from app.config import settings

ASYNC_TEST_URL = settings.DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://")

async_engine = create_async_engine(ASYNC_TEST_URL, echo=False)
async_session = sessionmaker(async_engine, class_=AsyncSession, expire_on_commit=False)

@pytest.fixture
async def db_session():
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with async_session() as session:
        yield session
        await session.rollback()

@pytest.fixture
async def client(db_session: AsyncSession):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as ac:
        yield ac

    app.dependency_overrides.clear()
```

## Test Examples

```python
# tests/test_users.py
import pytest
from app.schemas.user import UserCreate

@pytest.mark.asyncio
async def test_create_user(client: AsyncClient):
    user_data = UserCreate(
        email="test@example.com",
        username="testuser",
        password="testpass123"
    )
    response = client.post("/api/v1/users/", json=user_data.model_dump())
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
    assert "id" in data

@pytest.mark.asyncio
async def test_get_user(client: AsyncClient, test_user: User):
    response = client.get(f"/api/v1/users/{test_user.id}")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == test_user.id
    assert data["email"] == test_user.email

@pytest.mark.asyncio
async def test_get_nonexistent_user(client: AsyncClient):
    response = client.get("/users/99999")
    assert response.status_code == 404

@pytest.mark.asyncio
async def test_create_duplicate_email(client: AsyncClient, test_user: User):
    user_data = UserCreate(
        email=test_user.email,  # Duplicate
        username="another",
        password="password123"
    )
    response = client.post("/users/", json=user_data.model_dump())
    assert response.status_code == 400
    assert "already registered" in response.json()["detail"]
```

## Authentication in Tests

```python
# tests/conftest.py - Add fixtures
@pytest.fixture
async def auth_token(client: AsyncClient, test_user: User):
    response = client.post(
        "/api/v1/auth/login",
        data={"username": test_user.email, "password": "testpass123"}
    )
    return response.json()["access_token"]

@pytest.fixture
async def auth_headers(auth_token: str) -> dict:
    return {"Authorization": f"Bearer {auth_token}"}

# Usage in tests
@pytest.mark.asyncio
async def test_protected_endpoint(client: AsyncClient, auth_headers: dict):
    response = client.get("/api/v1/protected", headers=auth_headers)
    assert response.status_code == 200
```

## Fixtures with pytest-asyncio

```python
# tests/conftest.py
import pytest_asyncio
from app.services.user_service import UserService

@pytest_asyncio.fixture
async def test_user(db_session: AsyncSession) -> User:
    user_service = UserService()
    user = await user_service.create(
        db_session,
        UserCreate(email="fixture@test.com", username="fixture", password="pass123")
    )
    return user

@pytest_asyncio.fixture
async def admin_user(db_session: AsyncSession) -> User:
    user_service = UserService()
    user = await user_service.create(
        db_session,
        UserCreate(email="admin@test.com", username="admin", password="pass123", role="admin")
    )
    return user
```

## Mocking Dependencies

```python
from unittest.mock import AsyncMock, patch

@pytest.mark.asyncio
async def test_service_method(client: AsyncClient):
    with patch("app.services.user_service.UserService.get_by_id", new_callable=AsyncMock) as mock_get:
        mock_get.return_value = User(id=1, email="mock@test.com")
        response = client.get("/users/1")
        assert response.status_code == 200
        assert response.json()["email"] == "mock@test.com"
```

## Running Tests

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest -v                    # Verbose output
pytest -v --cov=app         # With coverage
pytest tests/ -k "test_create"  # Run matching tests
pytest tests/ -v --tb=short  # Short traceback
```

## Pytest Configuration

```python
# pytest.ini or pyproject.toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "function"
testpaths = ["tests"]
python_files = ["test_*.py"]
python_functions = ["test_*"]
addopts = "-v --tb=short"
filterwarnings = [
    "ignore::DeprecationWarning",
]
```
