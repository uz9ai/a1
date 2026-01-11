#!/usr/bin/env python3
"""
FastAPI Project Scaffolder

Usage:
    python scripts/scaffold.py --name myapi --db postgres --auth jwt
"""
import argparse
import os
from pathlib import Path

TEMPLATE_DIR = Path(__file__).parent / "templates"

def create_structure(name: str, db: str = "sqlite", auth: str = "jwt"):
    """Create FastAPI project structure."""
    base = Path(name)
    dirs = [
        "app/{models,schemas,routers,database,deps,services}",
        "tests",
    ]

    for d in dirs:
        path = base / d.format(models="models", schemas="schemas",
                               routers="routers", database="database",
                               deps="deps", services="services")
        path.mkdir(parents=True, exist_ok=True)

    # Create __init__.py files
    for py_path in base.rglob("*.py"):
        if py_path.name == "__init__.py":
            py_path.touch()
        elif py_path.name.endswith("__init__"):
            py_path.touch()

    # Create files
    create_file(base / "app/__init__.py", "")
    create_file(base / "app/main.py", MAIN_TEMPLATE.format(name=name))
    create_file(base / "app/config.py", CONFIG_TEMPLATE)
    create_file(base / "app/database/__init__.py", "")
    create_file(base / "app/database/connection.py", DB_TEMPLATE.format(db=db))
    create_file(base / "app/models/__init__.py", "")
    create_file(base / "app/models/user.py", MODEL_TEMPLATE)
    create_file(base / "app/schemas/__init__.py", "")
    create_file(base / "app/schemas/user.py", SCHEMA_TEMPLATE)
    create_file(base / "app/routers/__init__.py", "")
    create_file(base / "app/routers/users.py", ROUTER_TEMPLATE)
    create_file(base / "app/deps/__init__.py", "")
    create_file(base / "app/deps/auth.py", AUTH_DEP_TEMPLATE)
    create_file(base / "app/services/__init__.py", "")
    create_file(base / "app/services/user_service.py", SERVICE_TEMPLATE)
    create_file(base / "tests/__init__.py", "")
    create_file(base / "tests/conftest.py", TEST_CONF_TEMPLATE)
    create_file(base / "tests/test_users.py", TEST_TEMPLATE)
    create_file(base / "requirements.txt", REQUIREMENTS)
    create_file(base / ".env.example", ENV_TEMPLATE)
    create_file(base / ".gitignore", GITIGNORE)

    print(f"Created FastAPI project: {name}/")

def create_file(path: Path, content: str):
    path.write_text(content)

# Templates (simplified - in real usage, these would be complete)
MAIN_TEMPLATE = '''from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.config import settings
from app.database import engine
from app.models import Base
from app.routers import users

@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield

app = FastAPI(title="{name}", lifespan=lifespan)
app.include_router(users.router, prefix="/api/v1", tags=["users"])

@app.get("/health")
def health():
    return {{"status": "healthy"}}
'''

CONFIG_TEMPLATE = '''from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "FastAPI App"
    DATABASE_URL: str = "sqlite:///./database.db"
    SECRET_KEY: str = "change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    class Config:
        env_file = ".env"

settings = Settings()
'''

DB_TEMPLATE = '''from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

DATABASE_URL = "{db}:///./database.db"

engine = create_engine(DATABASE_URL, connect_args={{"check_same_thread": False}})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
'''

MODEL_TEMPLATE = '''from sqlalchemy import Column, Integer, String, Boolean
from app.database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    username = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    is_active = Column(Boolean, default=True)
'''

SCHEMA_TEMPLATE = '''from pydantic import BaseModel
from typing import Optional

class UserBase(BaseModel):
    email: str
    username: str

class UserCreate(UserBase):
    password: str

class UserResponse(UserBase):
    id: int
    is_active: bool

    class Config:
        from_attributes = True
'''

ROUTER_TEMPLATE = '''from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.schemas.user import UserCreate, UserResponse
from app.services.user_service import UserService

router = APIRouter()

@router.get("/", response_model=list[UserResponse])
def list_users(
    db: Annotated[Session, Depends(get_db)],
    skip: int = 0,
    limit: int = 100
):
    service = UserService(db)
    return service.get_all(skip=skip, limit=limit)

@router.get("/{{user_id}}", response_model=UserResponse)
def get_user(user_id: int, db: Annotated[Session, Depends(get_db)]):
    service = UserService(db)
    user = service.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

@router.post("/", response_model=UserResponse, status_code=201)
def create_user(user_in: UserCreate, db: Annotated[Session, Depends(get_db)]):
    service = UserService(db)
    return service.create(user_in)
'''

AUTH_DEP_TEMPLATE = '''from datetime import datetime, timedelta
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import jwt
from passlib.context import CryptContext
from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login")

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(data: dict) -> str:
    expire = datetime.utcnow() + timedelta(minutes=15)
    data.update({{"exp": expire}})
    return jwt.encode(data, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
'''

SERVICE_TEMPLATE = '''from sqlalchemy.orm import Session
from app.schemas.user import UserCreate
from app.models.user import User
from app.deps.auth import hash_password

class UserService:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int):
        return self.db.query(User).filter(User.id == user_id).first()

    def get_all(self, skip: int = 0, limit: int = 100):
        return self.db.query(User).offset(skip).limit(limit).all()

    def create(self, user_in: UserCreate):
        user = User(
            email=user_in.email,
            username=user_in.username,
            hashed_password=hash_password(user_in.password)
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user
'''

TEST_CONF_TEMPLATE = '''import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import get_db, Base, engine

@pytest.fixture(scope="function")
def db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture(scope="function")
def client(db):
    def override_get_db():
        try:
            yield
        finally:
            pass
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
'''

TEST_TEMPLATE = '''import pytest
from app.schemas.user import UserCreate

def test_create_user(client):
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

def test_get_users(client):
    response = client.get("/api/v1/users/")
    assert response.status_code == 200
    assert isinstance(response.json(), list)
'''

REQUIREMENTS = '''fastapi>=0.109.0
uvicorn[standard]>=0.27.0
sqlalchemy>=2.0.0
pydantic>=2.5.0
pydantic-settings>=2.1.0
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.4
pytest>=7.4.0
pytest-asyncio>=0.23.0
httpx>=0.26.0
'''

ENV_TEMPLATE = '''DATABASE_URL=sqlite:///./database.db
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30
'''

GITIGNORE = '''__pycache__/
*.py[cod]
venv/
.env
*.db
.pytest_cache/
.coverage
'''

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scaffold FastAPI project")
    parser.add_argument("--name", required=True, help="Project name")
    parser.add_argument("--db", default="sqlite", help="Database (sqlite/postgres)")
    parser.add_argument("--auth", default="jwt", help="Auth type (jwt)")
    args = parser.parse_args()
    create_structure(args.name, args.db, args.auth)
