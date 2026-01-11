"""Async Patterns - Quick Reference

This module provides quick access to common async database patterns.
"""

# Session dependency
SESSION_DEPENDENCY = '''
async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
'''

# Eager loading
EAGER_LOADING = '''
from sqlalchemy.orm import selectinload

query = (
    select(User)
    .options(selectinload(User.posts))
)
result = await session.execute(query)
'''

# Transaction
TRANSACTION = '''
async with session.begin():
    # All operations in this block are atomic
    session.add(obj1)
    session.add(obj2)
'''

# Bulk insert
BULK_INSERT = '''
instances = [Model(field=value) for value in values]
session.add_all(instances)
await session.flush()
'''

# Pagination
PAGINATION = '''
result = await session.execute(
    select(Model)
    .offset(skip)
    .limit(limit)
)
instances = result.scalars().all()
'''


class AsyncPatterns:
    """Quick reference for async database patterns."""

    @staticmethod
    def get_session_dependency():
        return SESSION_DEPENDENCY

    @staticmethod
    def get_eager_loading():
        return EAGER_LOADING

    @staticmethod
    def get_transaction():
        return TRANSACTION

    @staticmethod
    def get_bulk_insert():
        return BULK_INSERT

    @staticmethod
    def get_pagination():
        return PAGINATION
