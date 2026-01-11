"""SQLModel Guide - Quick Reference

This module provides quick access to common SQLModel patterns.
"""

# SQLModel model definition
MODEL_TEMPLATE = '''
from sqlmodel import SQLModel, Field
from datetime import datetime
from typing import Optional

class ModelName(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)
'''

# Async session setup
SESSION_SETUP = '''
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

engine = create_async_engine("postgresql+asyncpg://user:pass@host/db")
async_session = async_sessionmaker(engine, class_=AsyncSession)
'''

# CRUD operations
CRUD_EXAMPLES = '''
# Create
session.add(instance); await session.flush(); await session.refresh(instance)

# Read
instance = await session.get(Model, id)
result = await session.execute(select(Model).where(Model.field == value))

# Update
instance.field = new_value; await session.flush()

# Delete
await session.delete(instance); await session.commit()
'''

# Relationship definition
RELATIONSHIP_TEMPLATE = '''
from sqlmodel import SQLModel, Field, Relationship
from typing import List, Optional

class Parent(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str

    children: List["Child"] = Relationship(back_populates="parent")

class Child(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str
    parent_id: int = Field(foreign_key="parent.id")

    parent: Optional[Parent] = Relationship(back_populates="children")
'''


class SQLModelGuide:
    """Quick reference for SQLModel patterns."""

    @staticmethod
    def get_model_template():
        return MODEL_TEMPLATE

    @staticmethod
    def get_session_setup():
        return SESSION_SETUP

    @staticmethod
    def get_crud_examples():
        return CRUD_EXAMPLES

    @staticmethod
    def get_relationship_template():
        return RELATIONSHIP_TEMPLATE
