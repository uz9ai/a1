#!/usr/bin/env python3
"""
FastAPI + PostgreSQL + SQLModel Project Scaffold Generator

Usage:
    python scripts/init_project.py --name myapp --path ./myproject
"""

import argparse
import os
import shutil
from pathlib import Path

TEMPLATE_FILES = {
    "config.yaml": """# Database Configuration
database:
  host: "localhost"
  port: 5432
  name: "{project_name}"
  user: "postgres"
  password: "secret"
  pool_size: 10
  max_overflow: 20

# Application Configuration
app:
  host: "0.0.0.0"
  port: 8000
  debug: true
""",
    "requirements.txt": """# FastAPI and web framework
fastapi>=0.100.0
uvicorn[standard]>=0.23.0

# Database
sqlmodel>=0.0.14
sqlalchemy>=2.0.0
asyncpg>=0.28.0
alembic>=1.12.0

# Validation and settings
pydantic>=2.0.0
pydantic[email]>=2.0.0
pydantic-settings>=2.0.0

# Configuration
pyyaml>=6.0

# Utilities
python-multipart>=0.0.6
""",
    "app/database.py": '''"""Database connection and session management."""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.pool import NullPool
from sqlmodel import SQLModel
import os
from typing import Generator

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:secret@localhost/{project_name}"
)

# Async engine with connection pooling
engine = create_async_engine(
    DATABASE_URL,
    echo=False,                    # Set True for debugging
    pool_size=10,                  # Base pool size
    max_overflow=20,               # Additional connections
    pool_recycle=3600,             # Recycle after 1 hour
    pool_pre_ping=True,            # Verify connection before use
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


async def get_session() -> Generator[AsyncSession, None, None]:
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


async def close_db():
    """Close database connections on shutdown."""
    await engine.dispose()
''',
    "app/models.py": '''"""SQLModel database models."""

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
''',
    "app/schemas.py": '''"""Pydantic schemas for API request/response."""

from pydantic import BaseModel, EmailStr
from datetime import datetime
from typing import Optional, List
from models import User, Post


# User schemas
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


class UserWithPostsResponse(UserResponse):
    posts: List["PostResponse"] = []

    class Config:
        from_attributes = True


# Post schemas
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

    class Config:
        from_attributes = True


class PostWithAuthorResponse(BaseModel):
    id: int
    title: str
    content: str
    author_id: int
    created_at: datetime
    author: Optional[UserResponse] = None

    class Config:
        from_attributes = True


# Pagination
class PaginationParams:
    def __init__(self, skip: int = 0, limit: int = 100):
        self.skip = skip
        self.limit = min(limit, 1000)


class PaginatedResponse(BaseModel):
    data: List
    total: int
    skip: int
    limit: int
''',
    "app/dependencies.py": '''"""FastAPI dependencies for database session."""

from typing import Generator
from sqlalchemy.ext.asyncio import AsyncSession
from database import async_session, get_session


__all__ = ["get_session"]
''',
    "app/__init__.py": '"""App package."""\n',
    "app/main.py": '''"""FastAPI application entry point."""

from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from database import get_session, init_db
from models import User, Post
from schemas import (
    UserCreate,
    UserResponse,
    UserWithPostsResponse,
    PostCreate,
    PostResponse,
    PostWithAuthorResponse,
)

app = FastAPI(
    title="{project_name}",
    description="FastAPI + PostgreSQL + SQLModel",
    version="1.0.0",
)


@app.on_event("startup")
async def startup():
    await init_db()


@app.get("/")
async def root():
    return {"message": "Welcome to {project_name}"}


# User endpoints
@app.post("/users/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(
    user: UserCreate,
    session: AsyncSession = Depends(get_session)
):
    """Create a new user."""
    db_user = User(**user.model_dump())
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
    """Get all users with pagination."""
    result = await session.execute(select(User).offset(skip).limit(limit))
    return result.scalars().all()


@app.get("/users/{user_id}", response_model=UserWithPostsResponse)
async def get_user(
    user_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Get user by ID with their posts."""
    from sqlalchemy.orm import selectinload
    query = (
        select(User)
        .where(User.id == user_id)
        .options(selectinload(User.posts))
    )
    result = await session.execute(query)
    user = result.unique().scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@app.delete("/users/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Delete a user."""
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    await session.delete(user)
    await session.commit()


# Post endpoints
@app.post("/posts/", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
async def create_post(
    post: PostCreate,
    session: AsyncSession = Depends(get_session)
):
    """Create a new post."""
    db_post = Post(**post.model_dump())
    session.add(db_post)
    await session.flush()
    await session.refresh(db_post)
    return db_post


@app.get("/posts/", response_model=List[PostResponse])
async def get_posts(
    skip: int = 0,
    limit: int = 100,
    session: AsyncSession = Depends(get_session)
):
    """Get all posts with pagination."""
    result = await session.execute(select(Post).offset(skip).limit(limit))
    return result.scalars().all()


@app.get("/posts/{post_id}", response_model=PostWithAuthorResponse)
async def get_post(
    post_id: int,
    session: AsyncSession = Depends(get_session)
):
    """Get post by ID with author info."""
    from sqlalchemy.orm import joinedload
    query = (
        select(Post)
        .where(Post.id == post_id)
        .options(joinedload(Post.author))
    )
    result = await session.execute(query)
    post = result.unique().scalar_one_or_none()
    if not post:
        raise HTTPException(status_code=404, detail="Post not found")
    return post


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
''',
    "alembic.ini": """[alembic]
script_location = alembic
sqlalchemy.url = postgresql+asyncpg://postgres:secret@localhost/{project_name}
file_template = %%(year)d_%%(month).2d_%%(day).2d_%%(hour).2d%%(minute).2d%%(second).2d_%%(slug)s
timezone = UTC

[loggers]
keys = root,sqlalchemy,alembic

[handlers]
keys = console

[formatters]
keys = generic

[logger_root]
level = WARN
handlers = console
qualname =

[logger_sqlalchemy]
level = WARN
handlers = console
qualname = sqlalchemy.engine

[logger_alembic]
level = INFO
handlers = console
qualname = alembic

[handler_console]
class = StreamHandler
args = (sys.stderr,)
level = NOTSET
formatter = generic

[formatter_generic]
format = %(levelname)-5.5s [%(name)s] %(message)s
datefmt = %H:%M:%S
""",
    "alembic/env.py": '''"""Alembic environment configuration."""

from logging.config import fileConfig
from sqlalchemy.engine import Connection
from sqlmodel import SQLModel
from alembic import context
import os
import sys

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

config = context.config
config.set_main_option(
    "sqlalchemy.url",
    os.getenv("DATABASE_URL", "postgresql+asyncpg://postgres:secret@localhost/{project_name}")
)

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = SQLModel.metadata


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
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
    """Run migrations with async engine."""
    from sqlalchemy.ext.asyncio import create_async_engine
    from sqlalchemy import text

    engine = create_async_engine(config.get_main_option("sqlalchemy.url"))

    async def run():
        async with engine.begin() as conn:
            await conn.run_sync(SQLModel.metadata.create_all)

    import asyncio
    asyncio.run(run())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_async_migrations()
''',
    "alembic/script.py.mako": '''"""${message}

Revision ID: ${up_revision}
Revises: ${down_revision}
Create Date: ${create_date}

"""
from typing import Union

from alembic import op
import sqlalchemy as sa
import sqlmodel

${imports if imports else ""}

# revision identifiers, used by Alembic.
revision: Union[str, None] = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, None] = ${repr(branch_labels)}
depends_on: Union[str, None] = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
''',
    ".env": """# Database
DATABASE_URL="postgresql+asyncpg://postgres:secret@localhost/{project_name}"

# App
APP_HOST="0.0.0.0"
APP_PORT=8000
DEBUG=true
""",
    ".gitignore": '''__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg

# Virtual environments
venv/
env/
ENV/

# IDE
.vscode/
.idea/
*.swp
*.swo

# Environment
.env
.env.local

# Logs
*.log
''',
    "README.md": '''# {project_name}

FastAPI + PostgreSQL + SQLModel project.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Configure environment:
   ```bash
   cp .env.example .env
   # Edit .env with your database credentials
   ```

3. Initialize database:
   ```bash
   # Create PostgreSQL database
   createdb {project_name}

   # Run migrations
   alembic upgrade head
   ```

4. Run development server:
   ```bash
   uvicorn app.main:app --reload
   ```

## Project Structure

```
{project_name}/
├── app/
│   ├── __init__.py
│   ├── database.py    # Database connection
│   ├── models.py      # SQLModel models
│   ├── schemas.py     # Pydantic schemas
│   └── main.py        # FastAPI app
├── alembic/           # Database migrations
│   └── versions/
├── config.yaml
├── requirements.txt
└── .env
```

## API Endpoints

- `POST /users/` - Create user
- `GET /users/` - List users
- `GET /users/{{user_id}}` - Get user by ID
- `DELETE /users/{{user_id}}` - Delete user
- `POST /posts/` - Create post
- `GET /posts/` - List posts
- `GET /posts/{{post_id}}` - Get post by ID

## License

MIT
''',
}


def generate_project(project_name: str, output_path: Path):
    """Generate project structure."""

    project_path = output_path / project_name
    project_path.mkdir(parents=True, exist_ok=True)

    # Create app directory
    app_path = project_path / "app"
    app_path.mkdir(exist_ok=True)

    # Create alembic directory
    alembic_path = project_path / "alembic" / "versions"
    alembic_path.mkdir(parents=True, exist_ok=True)

    # Generate all files
    for file_path, content in TEMPLATE_FILES.items():
        full_path = project_path / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)

        # Replace project name placeholder
        final_content = content.format(project_name=project_name)

        with open(full_path, "w") as f:
            f.write(final_content)

    print(f"Project '{project_name}' created at: {project_path}")
    print("\nNext steps:")
    print(f"  cd {project_path}")
    print("  pip install -r requirements.txt")
    print("  # Edit .env with your database credentials")
    print("  alembic upgrade head")
    print("  uvicorn app.main:app --reload")


def main():
    parser = argparse.ArgumentParser(description="Generate FastAPI + PostgreSQL + SQLModel project")
    parser.add_argument("--name", "-n", default="myapp", help="Project name")
    parser.add_argument("--path", "-p", default=".", help="Output path")

    args = parser.parse_args()

    output_path = Path(args.path).resolve()
    generate_project(args.name, output_path)


if __name__ == "__main__":
    main()
