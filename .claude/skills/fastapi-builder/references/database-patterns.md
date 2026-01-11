# Database Patterns in FastAPI

## SQLModel Integration

```python
# app/models/base.py
from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime
from typing import Optional

class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    username: str = Field(unique=True, index=True)
    hashed_password: str
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

    items: list["Item"] = Relationship(back_populates="owner")

class Item(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    title: str
    description: str | None = None
    owner_id: int = Field(foreign_key="user.id")
    created_at: datetime = Field(default_factory=datetime.utcnow)

    owner: User = Relationship(back_populates="items")
```

## Async SQLAlchemy

```python
# app/database/connection.py
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings

ASYNC_DATABASE_URL = settings.DATABASE_URL.replace(
    "postgresql://", "postgresql+asyncpg://"
)

async_engine = create_async_engine(ASYNC_DATABASE_URL, echo=True)

async_session = sessionmaker(
    async_engine, class_=AsyncSession, expire_on_commit=False
)

Base = declarative_base()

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
```

## Repository Pattern

```python
# app/repositories/base.py
from typing import Generic, TypeVar, Type, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import SQLModel

ModelType = TypeVar("ModelType", bound=SQLModel)

class Repository(Generic[ModelType]):
    def __init__(self, model: Type[ModelType], db: AsyncSession):
        self.model = model
        self.db = db

    async def get(self, id: int) -> Optional[ModelType]:
        return await self.db.get(self.model, id)

    async def get_all(
        self, offset: int = 0, limit: int = 100
    ) -> list[ModelType]:
        result = await self.db.execute(
            select(self.model).offset(offset).limit(limit)
        )
        return result.scalars().all()

    async def create(self, obj: ModelType) -> ModelType:
        self.db.add(obj)
        await self.db.commit()
        await self.db.refresh(obj)
        return obj

    async def update(
        self, obj: ModelType, **kwargs
    ) -> ModelType:
        for key, value in kwargs.items():
            if value is not None:
                setattr(obj, key, value)
        await self.db.commit()
        await self.db.refresh(obj)
        return obj

    async def delete(self, obj: ModelType) -> None:
        await self.db.delete(obj)
        await self.db.commit()
```

## Service Layer Pattern

```python
# app/services/user_service.py
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.repositories.user_repository import UserRepository

class UserService:
    def __init__(self, db: AsyncSession):
        self.repository = UserRepository(User, db)

    async def get_by_id(self, user_id: int) -> Optional[User]:
        return await self.repository.get(user_id)

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(
            select(User).where(User.email == email)
        )
        return result.scalar_one_or_none()

    async def create(self, user_in: UserCreate) -> User:
        user = User(
            email=user_in.email,
            username=user_in.username,
            hashed_password=hash_password(user_in.password),
        )
        return await self.repository.create(user)

    async def update(self, user: User, user_in: UserUpdate) -> User:
        update_data = user_in.model_dump(exclude_unset=True)
        return await self.repository.update(user, **update_data)

    async def deactivate(self, user: User) -> User:
        return await self.repository.update(user, is_active=False)
```

## Multiple Model Pattern (Schema Separation)

```python
# app/schemas/user.py
from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional

# Base
class UserBase(BaseModel):
    email: EmailStr
    username: str

# Create
class UserCreate(UserBase):
    password: str
    full_name: Optional[str] = None

# Update
class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    is_active: Optional[bool] = None

# Response (excludes sensitive data)
class UserResponse(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True

# DB Model
class UserDB(UserBase, table=True):
    id: int | None = Field(default=None, primary_key=True)
    hashed_password: str
    is_active: bool = True
    created_at: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        from_attributes = True
```

## Alembic Migrations (Production)

```bash
# Initialize Alembic
alembic init alembic

# Create migration
alembic revision -m "create users table"

# Auto-generate migration
alembic revision --autogenerate -m "add users table"

# Apply migrations
alembic upgrade head
```

```python
# alembic/env.py
from app.config import settings
from app.models.base import Base

target_metadata = Base.metadata

def get_url():
    return settings.DATABASE_URL
```

## Transaction Management

```python
async def transfer_funds(
    db: AsyncSession,
    from_id: int,
    to_id: int,
    amount: float
) -> None:
    async with db.begin():
        from_user = await db.get(User, from_id)
        to_user = await db.get(User, to_id)

        from_user.balance -= amount
        to_user.balance += amount

        db.add(from_user)
        db.add(to_user)
    # Auto-commit on success, auto-rollback on exception
```

## Soft Delete Pattern

```python
class User(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    email: str
    is_active: bool = True
    is_deleted: bool = False
    deleted_at: datetime | None = None

class UserRepository:
    async def get_active(self, id: int) -> Optional[User]:
        result = await self.db.execute(
            select(User).where(
                User.id == id,
                User.is_deleted == False
            )
        )
        return result.scalar_one_or_none()

    async def soft_delete(self, user: User) -> User:
        user.is_deleted = True
        user.deleted_at = datetime.utcnow()
        await self.db.commit()
        return user
```
