from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import datetime


class TaskBase(BaseModel):
    """Base schema with common fields."""
    task: str = Field(
        min_length=1,
        max_length=255,
        description="Task description"
    )
    time_estimate: Optional[int] = Field(
        default=None,
        ge=1,
        description="Estimated time in minutes"
    )

    @field_validator("task")
    @classmethod
    def task_not_empty(cls, v: str) -> str:
        """Ensure task is not just whitespace."""
        if not v.strip():
            raise ValueError("task cannot be empty or whitespace only")
        return v.strip()


class TaskCreate(TaskBase):
    """Schema for creating a new task."""
    pass


class TaskUpdate(BaseModel):
    """Schema for updating a task. All fields are optional."""
    task: Optional[str] = Field(default=None, min_length=1, max_length=255)
    time_estimate: Optional[int] = Field(default=None, ge=1)

    @field_validator("task")
    @classmethod
    def task_not_empty(cls, v: Optional[str]) -> Optional[str]:
        """Ensure task is not just whitespace if provided."""
        if v is not None and not v.strip():
            raise ValueError("task cannot be empty or whitespace only")
        return v.strip() if v else v


class TaskResponse(TaskBase):
    """Schema for task response."""
    id: int

    class Config:
        from_attributes = True


class TaskListResponse(BaseModel):
    """Schema for list of tasks response."""
    tasks: list[TaskResponse]
    total: int
