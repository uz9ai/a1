# SQLModel + FastAPI + PostgreSQL Reference

## SQLModel Overview

SQLModel is a Python library by the same author as FastAPI (Sebastián Ramírez) that combines SQLAlchemy and Pydantic into a unified API. It provides:

- **Unified models**: Single class for both database table and Pydantic validation
- **Type safety**: Full type hints for IDE support and mypy
- **Best of both**: SQLAlchemy's ORM capabilities with Pydantic's validation
- **Async support**: Native async SQLAlchemy integration

### Key Differences from Pure SQLAlchemy

| Feature | SQLModel | SQLAlchemy |
|---------|----------|------------|
| Model definition | Single `SQLModel` class | Separate `declarative_base` + Pydantic models |
| Relationships | `Relationship()` decorator | `relationship()` in model class |
| Field types | `Field()` with type annotation | `Column()` with type + additional args |
| Validation | Built-in Pydantic | Manual validation needed |

## Async Configuration

### Connection String Format

```python
# Async PostgreSQL
DATABASE_URL = "postgresql+asyncpg://user:password@host:port/database"

# With SSL
DATABASE_URL = "postgresql+asyncpg://user:password@host:port/database?sslmode=require"

# With connection timeout
DATABASE_URL = "postgresql+asyncpg://user:password@host:port/database?timeout=30"
```

### Engine Configuration Options

```python
from sqlalchemy.ext.asyncio import create_async_engine

engine = create_async_engine(
    DATABASE_URL,
    # Connection pool settings
    pool_size=10,              # Base number of connections
    max_overflow=20,           # Max additional connections beyond pool_size
    pool_recycle=3600,         # Recycle connections after N seconds (prevents timeouts)
    pool_pre_ping=True,        # Test connection before using (catches stale connections)
    pool_timeout=30,           # Timeout for getting connection from pool

    # Execution options
    echo=False,                # Log SQL (True for debugging)
    echo_pool=False,           # Log pool operations
    future=True,               # Use SQLAlchemy 2.0 API
)
```

### Pool Sizing Guidelines

| Server Size | pool_size | max_overflow | Use Case |
|-------------|-----------|--------------|----------|
| Development | 5 | 10 | Single developer, light load |
| Small | 10 | 20 | 1-2 API servers, moderate load |
| Medium | 20 | 40 | 4-8 API servers, high load |
| Large | 50 | 100 | 10+ API servers, very high load |

## Session Management

### Session Factory Configuration

```python
from sqlalchemy.ext.asyncio import async_sessionmaker

async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,    # IMPORTANT: Prevents extra SELECT on access
    autocommit=False,          # Manual transaction control
    autoflush=False,           # Manual flush control
)
```

### Why `expire_on_commit=False`?

When `expire_on_commit=True` (default), after `commit()` all objects become "expired":
```python
# With expire_on_commit=True (default)
await session.commit()
# user.name now triggers: SELECT * FROM user WHERE id = ? (EXTRA QUERY!)

# With expire_on_commit=False
await session.commit()
# user.name uses cached values (NO EXTRA QUERY)
```

### Complete Session Dependency

```python
from typing import AsyncGenerator
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

async def get_session() -> AsyncGenerator[AsyncSession, None]:
    """Provides a database session with automatic commit/rollback."""
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
```

### Alternative: Manual Session with Router Pattern

```python
from contextlib import asynccontextmanager
from fastapi import FastAPI

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown
    await engine.dispose()

app = FastAPI(lifespan=lifespan)

# In routes - create session inline
@app.post("/users/")
async def create_user(request: UserCreate):
    async with async_session() as session:
        user = User(**request.model_dump())
        session.add(user)
        await session.flush()
        await session.refresh(user)
        return user
```

## SQLModel Models

### Basic Model

```python
from sqlmodel import SQLModel, Field

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    username: str = Field(min_length=3, max_length=50)
    hashed_password: str
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

### Field Options

```python
from sqlmodel import Field
from typing import Optional

class User(SQLModel, table=True):
    # Primary key
    id: Optional[int] = Field(default=None, primary_key=True)

    # Common field options
    email: str = Field(
        unique=True,              # Unique constraint
        index=True,               # Create database index
        sa_column_args=(           # SQLAlchemy column args
            "CHECK (email LIKE '%@%')"
        ),
        json_schema_extra={       # Custom JSON Schema
            "example": "user@example.com"
        }
    )

    # Foreign key
    organization_id: int = Field(
        foreign_key="organization.id",
        index=True               # Foreign keys should be indexed
    )

    # Relationship (see next section)
```

### Relationships

```python
from sqlmodel import SQLModel, Field, Relationship
from typing import List, Optional

class Team(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str

    members: List["Member"] = Relationship(back_populates="team")

class Member(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    team_id: int = Field(foreign_key="team.id")

    team: Optional[Team] = Relationship(back_populates="members")

# Many-to-Many with association table
class Student(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str

    courses: List["Course"] = Relationship(
        back_populates="students",
        link_model="StudentCourse"
    )

class Course(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str

    students: List["Student"] = Relationship(
        back_populates="courses",
        link_model="StudentCourse"
    )

class StudentCourse(SQLModel, table=True):
    student_id: int = Field(foreign_key="student.id", primary_key=True)
    course_id: int = Field(foreign_key="course.id", primary_key=True)
    grade: Optional[str] = None
    enrolled_at: datetime = Field(default_factory=datetime.utcnow)
```

### Inheritance Patterns

```python
from sqlmodel import SQLModel
from datetime import datetime

class UserBase(SQLModel):
    email: str
    username: str

class UserCreate(UserBase):
    password: str

class UserUpdate(SQLModel):
    email: Optional[str] = None
    username: Optional[str] = None

class User(UserBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
```

## Pydantic Schemas

### Schema Best Practices

```python
from pydantic import BaseModel, EmailStr, ConfigDict
from datetime import datetime
from typing import Optional

# Read-only response model
class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# Write request model
class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str = Field(min_length=8)

# Update request model (all optional)
class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = Field(None, min_length=3, max_length=50)

# Response with nested relationships
class PostWithAuthorResponse(BaseModel):
    id: int
    title: str
    content: str
    author: UserResponse
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

# List response with metadata
class PaginatedResponse(BaseModel):
    data: List[UserResponse]
    total: int
    skip: int
    limit: int
```

## CRUD Operations

### Select Operations

```python
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

# Get by ID
user = await session.get(User, user_id)

# Get first match
result = await session.execute(select(User).where(User.email == email))
user = result.scalar_one_or_none()

# Get all with pagination
result = await session.execute(
    select(User)
    .offset(skip)
    .limit(limit)
    .order_by(User.created_at.desc())
)
users = result.scalars().all()

# Get with filters
result = await session.execute(
    select(User)
    .where(User.is_active == True)
    .where(User.created_at >= since)
)
users = result.scalars().all()

# Count
result = await session.execute(select(func.count(User.id)))
count = result.scalar()

# Aggregate with group by
result = await session.execute(
    select(User.is_active, func.count(User.id))
    .group_by(User.is_active)
)
```

### Insert Operations

```python
# Single insert
user = User(email="test@example.com", username="test")
session.add(user)
await session.flush()  # Get ID, validate constraints
await session.refresh(user)  # Refresh to get defaults

# Bulk insert (more efficient)
users = [
    User(email=f"user{i}@example.com", username=f"user{i}")
    for i in range(100)
]
session.add_all(users)
await session.flush()

# Insert with returning (SQLModel 0.0.14+)
from sqlmodel import insert
result = await session.execute(
    insert(User)
    .values(email="new@example.com", username="new")
    .returning(User.id)
)
new_id = result.scalar()
```

### Update Operations

```python
# Update and refresh
user = await session.get(User, user_id)
user.email = "new@example.com"
await session.flush()
await session.refresh(user)

# Bulk update
await session.execute(
    update(User)
    .where(User.is_active == False)
    .values(updated_at=datetime.utcnow())
)
await session.commit()

# Update with returning
result = await session.execute(
    update(User)
    .where(User.id == user_id)
    .values(email="new@example.com")
    .returning(User.id, User.email)
)
```

### Delete Operations

```python
# Delete single
user = await session.get(User, user_id)
if user:
    await session.delete(user)
    await session.commit()

# Bulk delete
await session.execute(
    delete(User)
    .where(User.created_at < cutoff_date)
)
await session.commit()
```

## Relationship Loading

### Lazy Loading (Not Recommended in Async)

```python
# This creates N+1 queries - AVOID in async!
user = await session.get(User, user_id)
posts = user.posts  # Separate query for each user!
```

### Eager Loading (Recommended)

```python
from sqlalchemy.orm import selectinload

# Load user and posts in single query
query = (
    select(User)
    .where(User.id == user_id)
    .options(selectinload(User.posts))
)
result = await session.execute(query)
user = result.scalar_one_or_none()
# user.posts already loaded - NO additional query!

# Load nested relationships
query = (
    select(User)
    .options(
        selectinload(User.posts).selectinload(Post.comments)
    )
)
```

### Join Loading

```python
from sqlalchemy.orm import joinedload

# Use joinload for single-value relationships
query = (
    select(Post)
    .options(joinedload(Post.author))
)
result = await session.execute(query)
posts = result.unique().scalars().all()
```

## Transactions

### Nested Transactions (Savepoints)

```python
async def create_order_with_items(
    order_data: OrderCreate,
    items: List[ItemCreate],
    session: AsyncSession
):
    # Create order
    order = Order(**order_data.model_dump())
    session.add(order)
    await session.flush()  # Get order ID

    # If item creation fails, order creation is rolled back to this point
    try:
        for item_data in items:
            item = Item(**item_data.model_dump(), order_id=order.id)
            session.add(item)
        await session.commit()
    except Exception:
        await session.rollback()
        raise
```

### Two-Phase Commit (Distributed Transactions)

Requires PostgreSQL two-phase commit extension:

```python
# Prepare transaction
await session.prepare()

# If any session fails, all can rollback
# Otherwise, commit all
await session.commit()
```

## Error Handling

### Common Errors

```python
from sqlalchemy.exc import IntegrityError, NoResultFound
from fastapi import HTTPException, status

@app.get("/users/{user_id}")
async def get_user(user_id: int, session: AsyncSession = Depends(get_session)):
    try:
        user = await session.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user
    except NoResultFound:
        raise HTTPException(status_code=404, detail="User not found")

@app.post("/users/")
async def create_user(user: UserCreate, session: AsyncSession = Depends(get_session)):
    try:
        db_user = User(**user.model_dump())
        session.add(db_user)
        await session.commit()
        await session.refresh(db_user)
        return db_user
    except IntegrityError as e:
        await session.rollback()
        if "duplicate key" in str(e):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Email already registered"
            )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Database constraint violated"
        )
```

## Performance Optimization

### Connection Pool Monitoring

```python
# Check pool status
print(f"Pool checkin: {engine.pool.checkedin()}")
print(f"Pool checkout: {engine.pool.checkout()}")
print(f"Pool overflow: {engine.pool.overflow()}")
```

### Query Optimization

```python
# Use specific columns instead of *
query = select(User.id, User.email, User.username)
# Instead of: select(User)

# Add indexes for frequently queried columns
class User(SQLModel, table=True):
    email: str = Field(index=True)
    created_at: datetime = Field(index=True)
    status: str = Field(index=True)

# Use WHERE clauses early to reduce rows
query = (
    select(Post)
    .where(Post.status == "published")  # Filter early
    .options(selectinload(Post.author))  # Then join
    .order_by(Post.created_at.desc())
    .limit(50)
)
```

### Batch Operations

```python
# Use chunked inserts for large datasets
async def bulk_insert_users(users: List[UserCreate], chunk_size: int = 1000):
    for i in range(0, len(users), chunk_size):
        chunk = users[i:i + chunk_size]
        db_users = [User(**u.model_dump()) for u in chunk]
        session.add_all(db_users)
        await session.flush()  # Flush but don't commit
        # Clear session to free memory
        session.expunge_all()
```

## Alembic Migrations

### Initial Migration

```bash
# Initialize Alembic (if not done)
alembic init alembic

# Generate first migration (auto-detect changes)
alembic revision --autogenerate -m "Initial migration"

# Apply migration
alembic upgrade head
```

### Migration Best Practices

```python
# env.py - Complete configuration
from logging.config import fileConfig
from sqlalchemy.engine import Connection
from sqlmodel import SQLModel
from alembic import context

config = context.config
config.set_main_option("sqlalchemy.url", "postgresql+asyncpg://...")

if config.config_file_name:
    fileConfig(config.config_file_name)

target_metadata = SQLModel.metadata

def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()

def run_async_migrations() -> None:
    from sqlalchemy.ext.asyncio import create_async_engine
    engine = create_async_engine(config.get_main_option("sqlalchemy.url"))
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

if context.is_offline_mode():
    run_migrations_offline()
else:
    import asyncio
    asyncio.run(run_async_migrations())
```

### Manual Migration File

```python
"""Add user_status field

Revision ID: abc123
Revises: def456
Create Date: 2024-01-15 10:30:00

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers
revision = 'abc123'
down_revision = 'def456'
branch_labels = None
depends_on = None

def upgrade() -> None:
    op.add_column('user', sa.Column('status', sa.String(), nullable=True))
    op.execute("UPDATE user SET status = 'active' WHERE status IS NULL")
    op.alter_column('user', 'status', nullable=False)

def downgrade() -> None:
    op.drop_column('user', 'status')
```

## Environment Configuration

### Environment Variables

```bash
# .env
DATABASE_URL="postgresql+asyncpg://user:password@localhost:5432/mydb"
DATABASE_POOL_SIZE=10
DATABASE_MAX_OVERFLOW=20
DATABASE_POOL_RECYCLE=3600
```

### Config with Pydantic

```python
# config.py
from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    database_url: str
    database_pool_size: int = 10
    database_max_overflow: int = 20
    database_pool_recycle: int = 3600

    class Config:
        env_file = ".env"

@lru_cache()
def get_settings():
    return Settings()

settings = get_settings()
```

## Testing

### Test Database

```python
# conftest.py
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.pool import StaticPool

@pytest.fixture(scope="session")
def async_engine():
    return create_async_engine(
        "sqlite+aiosqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

@pytest.fixture(scope="function")
async def session(async_engine):
    async with async_engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

    async with async_session(async_engine) as session:
        yield session
        await session.rollback()
```

### FastAPI Test Client

```python
# test_main.py
from fastapi.testclient import TestClient
from httpx import AsyncClient, ASGITransport

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
async def async_client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

async def test_create_user(async_client):
    response = await async_client.post(
        "/users/",
        json={"email": "test@example.com", "username": "test", "password": "password123"}
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "test@example.com"
```

## Production Checklist

- [ ] Use environment variables for all secrets
- [ ] Enable SSL/TLS for database connections
- [ ] Configure appropriate connection pool sizes
- [ ] Set `pool_pre_ping=True` for connection health checks
- [ ] Set `expire_on_commit=False` to reduce queries
- [ ] Use `pool_recycle` to prevent stale connections
- [ ] Implement proper error handling with rollback
- [ ] Use Alembic for all schema migrations
- [ ] Add indexes on frequently queried columns
- [ ] Use eager loading to prevent N+1 queries
- [ ] Implement pagination with reasonable limits
- [ ] Monitor connection pool metrics
- [ ] Set up database backups and disaster recovery
- [ ] Use read replicas for read-heavy workloads
- [ ] Implement connection timeouts
