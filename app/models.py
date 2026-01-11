from sqlmodel import SQLModel, Field


class Task(SQLModel, table=True):
    """
    Task database model.

    Attributes:
        id: Unique identifier for the task
        task: The task description (required)
        time_estimate: Optional estimated time in minutes
    """
    id: int | None = Field(default=None, primary_key=True)
    task: str = Field(max_length=255, nullable=False, description="Task description")
    time_estimate: int | None = Field(
        default=None,
        nullable=True,
        description="Estimated time in minutes"
    )
