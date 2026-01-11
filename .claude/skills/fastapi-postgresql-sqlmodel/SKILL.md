---
name: fastapi-postgresql-sqlmodel
description: |
  Build FastAPI applications with PostgreSQL using SQLModel for unified ORM and Pydantic models.
  Creates database layers, connection utilities, dependency injection, and migration setup.
allowed-tools: Read, Write, Edit, Glob, Grep, Bash
---

## Before Implementation

Gather context to ensure successful implementation:

| Source | Gather |
|--------|--------|
| **Codebase** | Existing project structure, naming conventions, app configuration |
| **Conversation** | User's specific models needed, any existing database setup |
| **Skill References** | Domain patterns from `references/` (SQLModel docs, async patterns, Alembic setup) |
| **User Guidelines** | Project-specific conventions, team standards |

## Quick Start

Create a complete PostgreSQL database layer with SQLModel:

```
1. Create config.yaml with DATABASE_URL
2. Create database.py with async engine and session
3. Create models.py with SQLModel classes
4. Create schemas.py with Pydantic models
5. Create dependencies.py with session injection
6. Initialize Alembic for migrations
7. Add to main.py app
```

## Project Structure

```
app/
├── config.yaml           # Database configuration
├── database.py           # Engine and session setup
├── models.py            # SQLModel database tables
├── schemas.py           # Pydantic schemas
├── dependencies.py      # FastAPI dependencies
├── main.py             # Application entry point
├── alembic.ini         # Alembic configuration
└── alembic/
    └── versions/       # Migration files
```

## Core Components

### 1. Database Connection (database.py)

```python
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel
import os

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://user:pass@localhost/db")

# Async engine with connection pooling
engine = create_async_engine(
    DATABASE_URL,
    echo=True,                    # Log SQL (disable in production)
    pool_size=10,                 # Base pool size
    max_overflow=20,              # Additional connections
    pool_recycle=3600,            # Recycle connections after 1 hour
    pool_pre_ping=True,           # Verify connection before use
)

# Session factory
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

async def init_db():
    """Initialize database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

async def get_session() -> AsyncSession:
    """Dependency for FastAPI session injection."""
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

### 2. SQLModel Models (models.py)

```python
from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional, List

class UserBase(SQLModel):
    email: str
    username: str

class User(UserBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    posts: List["Post"] = Relationship(back_populates="author")

class PostBase(SQLModel):
    title: str
    content: str

class Post(PostBase, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    author_id: int = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    author: Optional[User] = Relationship(back_populates="posts")
```

### 3. Pydantic Schemas (schemas.py)

```python
from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List

# Request/Response schemas
class UserCreate(BaseModel):
    email: EmailStr
    username: str
    password: str

class UserResponse(BaseModel):
    id: int
    email: str
    username: str
    created_at: datetime

    class Config:
        from_attributes = True

class PostCreate(BaseModel):
    title: str
    content: str
    author_id: int

class PostResponse(BaseModel):
    id: int
    title: str
    content: str
    author_id: int
    created_at: datetime
    author: Optional[UserResponse] = None

    class Config:
        from_attributes = True
```

### 4. API Endpoints (main.py)

```python
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlmodel import select
from typing import List

from database import get_session, init_db
from models import User, Post
from schemas import UserCreate, UserResponse, PostCreate, PostResponse

app = FastAPI(title="FastAPI + PostgreSQL + SQLModel")

@app.on_event("startup")
async def startup():
    await init_db()

@app.post("/users/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user: UserCreate,
    session: AsyncSession = Depends(get_session)
):
    db_user = User(
        email=user.email,
        username=user.username,
        hashed_password=user.password  # Hash in production!
    )
    session.add(db_user)
    await session.flush()
    await session.refresh(db_user)
    return db_user

@app.get("/users/", response_model=List[UserResponse])
async def get_users(
    skip: int = 0,
    limit: int = 100,
    session: AsyncSession = Depends(get_session)
):
    result = await session.execute(select(User).offset(skip).limit(limit))
    return result.scalars().all()

@app.get("/users/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: int,
    session: AsyncSession = Depends(get_session)
):
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@app.post("/posts/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    post: PostCreate,
    session: AsyncSession = Depends(get_session)
):
    db_post = Post(**post.model_dump())
    session.add(db_post)
    await session.flush()
    await session.refresh(db_post)
    return db_post
```

### 5. Alembic Configuration (alembic.ini)

```ini
[alembic]
script_location = alembic
sqlalchemy.url = postgresql+asyncpg://user:pass@localhost/db
file_template = %%(year)d_%%(month).2d_%%(day).2d_%%(hour).2d%%(minute).2d%%(second).2d_%%(slug)s
timezone = UTC

[post_write_hooks]
hooks = black
black.type = console_scripts
black.entrypoint = black
black.options = -S line-length 88
```

### 6. Alembic env.py

```python
from logging.config import fileConfig
from sqlalchemy.engine import Connection
from sqlmodel import SQLModel
from alembic import context

config = context.config
config.set_main_option("sqlalchemy.url", "postgresql+asyncpg://user:pass@localhost/db")

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = SQLModel.metadata

def run_migrations_offline() -> None:
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()

async def run_async_migrations() -> None:
    from sqlalchemy.ext.asyncio import create_async_engine
    engine = create_async_engine("postgresql+asyncpg://user:pass@localhost/db")
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_async_migrations()
```

## Configuration (config.yaml)

```yaml
database:
  host: "localhost"
  port: 5432
  name: "mydb"
  user: "postgres"
  password: "secret"
  pool_size: 10
  max_overflow: 20

app:
  host: "0.0.0.0"
  port: 8000
  debug: true
```

## Common Patterns

### Transaction Management

```python
from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

async def create_user_with_posts(
    user_data: UserCreate,
    posts_data: List[PostCreate],
    session: AsyncSession = Depends(get_session)
):
    # Create user
    user = User(**user_data.model_dump())
    session.add(user)

    # Create posts in same transaction
    for post_data in posts_data:
        post = Post(**post_data.model_dump(), author_id=user.id)
        session.add(post)

    await session.flush()  # Validate before commit
    return user
```

### Eager Loading Relationships

```python
from sqlalchemy import select
from sqlalchemy.orm import selectinload

@app.get("/users/{user_id}", response_model=UserResponse)
async def get_user_with_posts(
    user_id: int,
    session: AsyncSession = Depends(get_session)
):
    query = (
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.posts))
    )
    result = await session.execute(query)
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user
```

### Pagination

```python
class PaginationParams:
    def __init__(self, skip: int = 0, limit: int = 100):
        self.skip = skip
        self.limit = min(limit, 1000)  # Cap at 1000

@app.get("/posts/", response_model=List[PostResponse])
async def get_posts(
    pagination: PaginationParams = Depends(),
    session: AsyncSession = Depends(get_session)
):
    query = select(Post).offset(pagination.skip).limit(pagination.limit)
    result = await session.execute(query)
    return result.scalars().all()
```

## Dependencies (requirements.txt)

```
fastapi>=0.100.0
sqlmodel>=0.0.14
sqlalchemy>=2.0.0
asyncpg>=0.28.0
alembic>=1.12.0
pydantic>=2.0.0
pydantic[email]>=2.0.0
uvicorn[standard]>=0.23.0
pyyaml>=6.0
```

## Best Practices Summary

| Practice | Description |
|----------|-------------|
| **Use async throughout** | `create_async_engine`, `AsyncSession`, `asyncpg` driver |
| **Connection pooling** | Configure `pool_size`, `max_overflow`, `pool_recycle` |
| **Pool pre-ping** | Enable `pool_pre_ping=True` to catch stale connections |
| **Session per request** | Use dependency injection with context manager |
| **Proper error handling** | Rollback on exception, close session in finally block |
| **Expire on commit** | `expire_on_commit=False` to avoid extra queries |
| **Index foreign keys** | Add `index=True` to ForeignKey fields |
| **Capped pagination** | Limit max results to prevent OOM |
| **Eager loading** | Use `selectinload` to prevent N+1 queries |
| **Auto-refresh on create** | Call `session.refresh()` after inserts |
| **Alembic migrations** | Use for schema changes, auto-generate first |
| **Environment config** | Store credentials in env vars, never in code |
| **SSL in production** | Add `?sslmode=require` to DATABASE_URL |
