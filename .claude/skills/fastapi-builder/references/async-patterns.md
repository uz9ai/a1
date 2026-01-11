# Async/Await Patterns in FastAPI

## When to Use async vs sync

```python
# Use async for I/O-bound operations (database, APIs, file system)
@app.get('/users/{user_id}')
async def get_user(user_id: int):
    user = await db.get_user(user_id)  # I/O operation
    return user

# Use regular def for CPU-intensive work
@app.get('/analytics')
def generate_analytics():
    # CPU-bound: ML, data processing, heavy computation
    results = heavy_computation()
    return results
```

## Async Database Operations

```python
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import sessionmaker

ASYNC_DATABASE_URL = "postgresql+asyncpg://user:pass@localhost/db"

async_engine = create_async_engine(ASYNC_DATABASE_URL, echo=True)
async_session = sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)

async def get_db():
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()

# Usage in route
@app.get("/users/{user_id}")
async def read_user(
    user_id: int,
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    return user
```

## Async Dependencies

```python
# Async dependency
async def get_current_user(token: str = Depends(oauth2_scheme)):
    user = await verify_token(token)
    return user

# Sync dependency (runs in threadpool)
def get_settings():
    with Session() as session:
        yield session
```

## Mixing Async and Sync

FastAPI handles both correctly:

```python
# Async endpoint
@app.get('/async')
async def async_endpoint():
    result = await async_operation()
    return result

# Sync endpoint (runs in threadpool, doesn't block)
@app.get('/sync')
def sync_endpoint():
    result = blocking_operation()
    return result
```

## Common Mistakes

```python
# BAD: Blocking call in async function
@app.get('/')
async def bad_example():
    results = blocking_db_call()  # Blocks event loop!
    return results

# GOOD: Run in executor
import asyncio
from concurrent.futures import ThreadPoolExecutor

executor = ThreadPoolExecutor()

@app.get('/')
async def good_example():
    loop = asyncio.get_event_loop()
    results = await loop.run_in_executor(executor, blocking_db_call)
    return results
```

## Background Tasks

```python
from fastapi import BackgroundTasks

def write_log(message: str):
    with open("log.txt", "a") as f:
        f.write(message)

@app.post("/send-notification/")
async def send_notification(email: str, background_tasks: BackgroundTasks):
    background_tasks.add_task(write_log, f"Notification sent to {email}")
    return {"message": "Notification queued"}
```
