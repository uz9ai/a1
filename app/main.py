from contextlib import asynccontextmanager
from typing import Annotated
from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlmodel import select
import logging

from app.config import get_settings
from app.database import get_session, init_db
from app.models import Task
from app.schemas import TaskCreate, TaskUpdate, TaskResponse

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown events."""
    # Startup: Initialize database tables
    logger.info("Initializing database...")
    await init_db()
    logger.info("Database initialized successfully!")
    yield
    # Shutdown
    logger.info("Shutting down...")


app = FastAPI(
    title=settings.PROJECT_NAME,
    description=settings.PROJECT_DESCRIPTION,
    version=settings.PROJECT_VERSION,
    lifespan=lifespan,
)


# CRUD Operations


@app.get("/tasks/", response_model=list[TaskResponse])
async def read_tasks(
    session: Annotated[AsyncSession, Depends(get_session)],
    skip: int = 0,
    limit: int = 100,
) -> list[Task]:
    """
    Retrieve all tasks with pagination.

    Args:
        skip: Number of tasks to skip (for pagination)
        limit: Maximum number of tasks to return
        session: Database session dependency

    Returns:
        List of tasks
    """
    result = await session.execute(select(Task).offset(skip).limit(limit))
    tasks = result.scalars().all()
    return tasks


@app.get("/tasks/{task_id}", response_model=TaskResponse)
async def read_task(
    task_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Task:
    """
    Retrieve a single task by ID.

    Args:
        task_id: ID of the task to retrieve
        session: Database session dependency

    Returns:
        The task with the given ID

    Raises:
        HTTPException: If task not found
    """
    task = await session.get(Task, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID {task_id} not found"
        )
    return task


@app.post("/tasks/", response_model=TaskResponse, status_code=status.HTTP_201_CREATED)
async def create_task(
    task_in: TaskCreate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Task:
    """
    Create a new task.

    Args:
        task_in: Task data to create
        session: Database session dependency

    Returns:
        The created task
    """
    db_task = Task(**task_in.model_dump())
    session.add(db_task)
    await session.flush()
    await session.refresh(db_task)
    return db_task


@app.put("/tasks/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: int,
    task_in: TaskUpdate,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Task:
    """
    Update an existing task.

    Args:
        task_id: ID of the task to update
        task_in: Updated task data (partial updates allowed)
        session: Database session dependency

    Returns:
        The updated task

    Raises:
        HTTPException: If task not found
    """
    task = await session.get(Task, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID {task_id} not found"
        )

    # Update only provided fields
    task_data = task_in.model_dump(exclude_unset=True)
    for field, value in task_data.items():
        setattr(task, field, value)

    await session.flush()
    await session.refresh(task)
    return task


@app.delete("/tasks/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(
    task_id: int,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> None:
    """
    Delete a task by ID.

    Args:
        task_id: ID of the task to delete
        session: Database session dependency

    Raises:
        HTTPException: If task not found
    """
    task = await session.get(Task, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with ID {task_id} not found"
        )

    await session.delete(task)
    await session.commit()


@app.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    return {"status": "healthy"}
