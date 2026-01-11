# Async Patterns and Common Operations

## Async/Await Basics

### Why Async with PostgreSQL?

- **Non-blocking I/O**: PostgreSQL queries don't block the event loop
- **Higher concurrency**: Handle more requests with fewer threads
- **Better resource utilization**: CPU can work while waiting for I/O

### Connection String Comparison

```python
# Synchronous (blocks thread)
DATABASE_URL = "postgresql://user:pass@localhost/db"

# Async (non-blocking)
DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/db"

# Connection pool matters!
# Sync: Uses threading (one thread per connection)
# Async: Uses single thread with async/await (more efficient)
```

## Session Lifecycle

### Correct Pattern: Context Manager

```python
async def get_session():
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

# Usage in FastAPI
@app.post("/users/")
async def create_user(
    user: UserCreate,
    session: AsyncSession = Depends(get_session)
):
    db_user = User(**user.model_dump())
    session.add(db_user)
    await session.flush()
    return db_user
```

### Why This Pattern Works

1. **Context manager** ensures session is created and closed properly
2. **Try/except/finally** handles all error cases
3. **Yield** passes session to the route handler
4. **Commit** happens after successful handler execution
5. **Rollback** happens on any exception
6. **Close** always happens in finally block

### Common Mistakes

```python
# WRONG: No context manager
async def get_session():
    session = async_session()
    yield session
    # Session never closed! Memory leak!

# WRONG: Commit inside route (breaks if exception occurs)
@app.post("/users/")
async def create_user(session: AsyncSession = Depends(get_session)):
    user = User(...)
    session.add(user)
    await session.commit()  # Commits even if later code fails
    return user

# WRONG: No rollback on exception
async def get_session():
    async with async_session() as session:
        yield session
        # If exception occurs after yield, no rollback!
```

## Transaction Patterns

### Explicit Transaction

```python
@app.post("/transfer/")
async def transfer_funds(
    transfer: TransferRequest,
    session: AsyncSession = Depends(get_session)
):
    async with session.begin():
        # Both operations in same transaction
        from_account = await session.get(Account, transfer.from_id)
        to_account = await session.get(Account, transfer.to_id)

        from_account.balance -= transfer.amount
        to_account.balance += transfer.amount

    # Committed automatically on context manager exit
    # Rolled back on any exception
    return {"status": "success"}
```

### Nested Transactions (Savepoints)

```python
async def create_order_with_validation(
    order_data: OrderCreate,
    session: AsyncSession
):
    async with session.begin_nested() as nested:
        # This is a savepoint within main transaction
        order = Order(**order_data.model_dump())
        session.add(order)

        try:
            # Validate order
            if not order.is_valid:
                raise ValueError("Invalid order")
        except ValueError:
            # Rollback to savepoint, not entire transaction
            await nested.rollback()
            raise

# Outer transaction still active
# Can commit/rollback outer transaction later
```

## Error Handling

### Comprehensive Error Handler

```python
from sqlalchemy.exc import (
    IntegrityError,
    DataError,
    OperationalError,
    TimeoutError,
)
from fastapi import HTTPException, status
import logging

logger = logging.getLogger(__name__)

async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except IntegrityError as e:
            await session.rollback()
            logger.error(f"Integrity error: {e}")
            if "duplicate key" in str(e):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Record already exists"
                )
            if "foreign key" in str(e):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Referenced record does not exist"
                )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Database constraint violated"
            )
        except DataError as e:
            await session.rollback()
            logger.error(f"Data error: {e}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid data format"
            )
        except OperationalError as e:
            await session.rollback()
            logger.error(f"Operational error: {e}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database temporarily unavailable"
            )
        except TimeoutError as e:
            await session.rollback()
            logger.error(f"Timeout error: {e}")
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail="Database query timed out"
            )
        except Exception as e:
            await session.rollback()
            logger.error(f"Unexpected error: {e}")
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="An unexpected error occurred"
            )
        finally:
            await session.close()
```

## Concurrency Patterns

### Concurrent Inserts

```python
import asyncio
from sqlalchemy import insert

async def bulk_insert_concurrently(users: List[UserCreate]):
    async with async_session() as session:
        # Use chunked inserts for better performance
        chunk_size = 100
        tasks = []

        for i in range(0, len(users), chunk_size):
            chunk = users[i:i + chunk_size]
            task = insert_chunk(chunk, session)
            tasks.append(task)

        results = await asyncio.gather(*tasks, return_exceptions=True)
        return results

async def insert_chunk(users: List[UserCreate], session: AsyncSession):
    try:
        db_users = [User(**u.model_dump()) for u in users]
        session.add_all(db_users)
        await session.flush()
        return [u.id for u in db_users]
    except Exception as e:
        await session.rollback()
        return e
```

### Concurrent Reads

```python
async def get_users_concurrently(user_ids: List[int]):
    async with async_session() as session:
        tasks = [session.get(User, id) for id in user_ids]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        return results
```

### Read/Write Separation

```python
# Separate engines for read and write
write_engine = create_async_engine(DATABASE_URL, pool_size=10)
read_engine = create_async_engine(
    DATABASE_URL_READ_REPLICA,
    pool_size=20,
    replicas=[read1, read2, read3]
)

# Use write for mutations, read for queries
@app.get("/users/{user_id}")
async def get_user(user_id: int):
    async with async_sessionmaker(read_engine)() as session:
        return await session.get(User, user_id)

@app.post("/users/")
async def create_user(user: UserCreate):
    async with async_sessionmaker(write_engine)() as session:
        db_user = User(**user.model_dump())
        session.add(db_user)
        await session.commit()
        return db_user
```

## Performance Considerations

### Connection Pool Sizing

```python
# Calculate pool size based on expected concurrency
# Formula: pool_size = (max_concurrent_connections * expected_response_time) / average_query_time

# Conservative
engine = create_async_engine(
    DATABASE_URL,
    pool_size=5,
    max_overflow=10,
)

# High concurrency
engine = create_async_engine(
    DATABASE_URL,
    pool_size=50,
    max_overflow=100,
)
```

### Query Optimization

```python
# BAD: N+1 query problem
@app.get("/users/")
async def get_users(session: AsyncSession = Depends(get_session)):
    users = await session.execute(select(User))
    result = []
    for user in users.scalars().all():
        # Separate query for each user's posts!
        posts = await session.execute(
            select(Post).where(Post.author_id == user.id)
        )
        result.append({"user": user, "posts": posts.scalars().all()})
    return result

# GOOD: Eager loading
@app.get("/users/")
async def get_users(session: AsyncSession = Depends(get_session)):
    from sqlalchemy.orm import selectinload
    query = (
        select(User)
        .options(selectinload(User.posts))
    )
    result = await session.execute(query)
    return result.unique().scalars().all()

# BETTER: Pagination + limit what you load
@app.get("/users/")
async def get_users(
    skip: int = 0,
    limit: int = 100,
    session: AsyncSession = Depends(get_session)
):
    query = (
        select(User)
        .options(selectinload(User.posts).limit(5))  # Limit posts per user
        .offset(skip)
        .limit(limit)
    )
    result = await session.execute(query)
    return result.unique().scalars().all()
```

### Caching with Redis

```python
import json
import redis.asyncio as redis

redis_client = redis.Redis(host="localhost", port=6379, db=0)

async def get_user_cached(user_id: int) -> User | None:
    # Try cache first
    cached = await redis_client.get(f"user:{user_id}")
    if cached:
        return User.model_validate(json.loads(cached))

    # Cache miss - fetch from DB
    async with async_session() as session:
        user = await session.get(User, user_id)

    if user:
        # Store in cache for 5 minutes
        await redis_client.setex(
            f"user:{user_id}",
            300,
            json.dumps(user.model_dump())
        )

    return user

@app.post("/users/{user_id}/invalidate")
async def invalidate_user_cache(user_id: int):
    await redis_client.delete(f"user:{user_id}")
    return {"status": "cache invalidated"}
```

## Graceful Shutdown

```python
from contextlib import asynccontextmanager
import asyncio

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    yield
    # Shutdown - close all connections
    await engine.dispose()
    await redis_client.close()

# Or with atexit
import atexit

def shutdown():
    # This runs when the process exits
    loop = asyncio.get_event_loop()
    loop.run_until_complete(engine.dispose())

atexit.register(shutdown)
```

## Health Checks

```python
from sqlalchemy import text

@app.get("/health")
async def health_check():
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        return {"status": "unhealthy", "database": "disconnected", "error": str(e)}

@app.get("/health/detailed")
async def detailed_health_check():
    from sqlalchemy import text
    from datetime import datetime

    try:
        async with async_session() as session:
            # Check database connection
            await session.execute(text("SELECT 1"))

            # Get connection pool stats
            pool_stats = {
                "checked_in": engine.pool.checkedin(),
                "checked_out": engine.pool.checkout(),
                "overflow": engine.pool.overflow(),
            }

            return {
                "status": "healthy",
                "database": "connected",
                "pool": pool_stats,
                "timestamp": datetime.utcnow().isoformat(),
            }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(e),
            "timestamp": datetime.utcnow().isoformat(),
        }
```
