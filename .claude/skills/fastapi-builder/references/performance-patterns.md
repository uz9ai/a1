# Performance Patterns in FastAPI

## JSON Serialization

### Use orjson for Faster JSON

```python
# app/main.py
from fastapi import FastAPI
from fastapi.responses import ORJSONResponse

app = FastAPI(default_response_class=ORJSONResponse)

@app.get("/users")
async def get_users():
    return {"users": [...]}
```

```bash
pip install orjson
```

### Custom JSON Response

```python
from fastapi import Response
import orjson

class CustomORJSONResponse(Response):
    media_type = "application/json"

    def render(self, content) -> bytes:
        return orjson.dumps(content, option=orjson.OPT_NAIVE_UTC)
```

## Pagination

### Offset-Based Pagination

```python
from typing import Annotated
from fastapi import Query

@app.get("/users/")
async def list_users(
    offset: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
) -> list[UserResponse]:
    users = await user_service.get_all(offset=offset, limit=limit)
    return users
```

### Cursor-Based Pagination (More Efficient)

```python
from typing import Generic, TypeVar, Optional
from pydantic import BaseModel

T = TypeVar("T")

class PaginatedResponse(BaseModel, Generic[T]):
    items: list[T]
    next_cursor: Optional[int] = None
    has_more: bool

@app.get("/users/")
async def list_users_cursor(
    cursor: int | None = Query(None, ge=0),
    limit: int = Query(100, ge=1, le=1000),
) -> PaginatedResponse[UserResponse]:
    users, next_cursor = await user_service.get_cursor_paginated(cursor, limit)
    return PaginatedResponse(
        items=users,
        next_cursor=next_cursor,
        has_more=next_cursor is not None
    )
```

## Caching

### LRU Cache for Functions

```python
from functools import lru_cache

@lru_cache(maxsize=128)
def get_cached_data(key: str) -> dict:
    # Expensive computation
    return database.query(key)

@app.get("/data/{key}")
async def get_data(key: str):
    return get_cached_data(key)
```

### Redis Caching

```python
import redis
from app.config import settings

redis_client = redis.Redis.from_url(settings.REDIS_URL)

async def get_cached_user(user_id: int) -> User | None:
    cached = redis_client.get(f"user:{user_id}")
    if cached:
        return User.parse_raw(cached)
    user = await user_service.get_by_id(user_id)
    if user:
        redis_client.setex(f"user:{user_id}", 3600, user.json())
    return user
```

## Database Connection Pooling

```python
from sqlalchemy.pool import QueuePool

engine = create_engine(
    settings.DATABASE_URL,
    poolclass=QueuePool,
    pool_size=5,
    max_overflow=10,
    pool_pre_ping=True,  # Verify connections
    pool_recycle=3600,   # Recycle connections after 1 hour
)
```

### Async Connection Pool

```python
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.pool import NullPool

async_engine = create_async_engine(
    settings.ASYNC_DATABASE_URL,
    poolclass=NullPool,  # Let asyncpg handle pooling
    echo=False,
)
```

## Bulk Operations

```python
async def bulk_create_users(db: AsyncSession, users: list[UserCreate]) -> list[User]:
    db_users = [User(**user.model_dump()) for user in users]
    db.add_all(db_users)
    await db.commit()
    for user in db_users:
        await db.refresh(user)
    return db_users

async def bulk_update_users(db: AsyncSession, updates: list[UserUpdate]):
    statements = []
    for update in updates:
        stmt = (
            update(User)
            .where(User.id == update.id)
            .values(**update.model_dump(exclude={"id"}))
        )
        statements.append(stmt)
    await db.execute(update(User), [u.model_dump() for u in updates])
    await db.commit()
```

## Middleware for Performance

```python
from fastapi import Request
import time

@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    response.headers["X-Process-Time"] = str(process_time)
    return response

@app.middleware("http")
async def compression_middleware(request: Request, call_next):
    response = await call_next(request)
    # Add compression headers for client-side compression
    response.headers["Accept-Encoding"] = "gzip, deflate"
    return response
```

## Background Tasks for Heavy Operations

```python
from fastapi import BackgroundTasks

def write_to_db(data: dict):
    # Long-running operation
    pass

@app.post("/process")
async def process_data(data: dict, background_tasks: BackgroundTasks):
    background_tasks.add_task(write_to_db, data)
    return {"message": "Processing started"}
```

## Indexes for Query Performance

```python
class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(index=True)  # Add index
    username: str = Field(index=True)  # Add index
    created_at: datetime = Field(index=True)  # Add index for time-based queries

    # Composite index
    __table_args__ = (
        Index("ix_user_email_username", "email", "username"),
    )
```

## Profiling

```python
import cProfile
import pstats

@app.get("/profile")
async def profile_endpoint():
    profiler = cProfile.Profile()
    profiler.enable()
    # Your code here
    result = expensive_operation()
    profiler.disable()
    stats = pstats.Stats(profiler)
    stats.sort_stats("cumulative")
    return stats.get_stats()
```
