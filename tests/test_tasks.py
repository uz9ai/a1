"""Test cases for Task Management API CRUD operations."""
import pytest
from app.schemas import TaskCreate, TaskUpdate


class TestCreateTask:
    """Tests for POST /tasks/ endpoint."""

    @pytest.mark.asyncio
    async def test_create_task_with_time_estimate(self, client):
        """Test creating a task with time_estimate."""
        task_data = {
            "task": "Complete project documentation",
            "time_estimate": 120
        }
        response = await client.post("/tasks/", json=task_data)

        assert response.status_code == 201
        data = response.json()
        assert data["task"] == "Complete project documentation"
        assert data["time_estimate"] == 120
        assert data["id"] is not None

    @pytest.mark.asyncio
    async def test_create_task_without_time_estimate(self, client):
        """Test creating a task without time_estimate (optional field)."""
        task_data = {"task": "Simple task"}
        response = await client.post("/tasks/", json=task_data)

        assert response.status_code == 201
        data = response.json()
        assert data["task"] == "Simple task"
        assert data["time_estimate"] is None
        assert data["id"] is not None

    @pytest.mark.asyncio
    async def test_create_task_empty_task_fails(self, client):
        """Test that creating a task with empty task name fails."""
        task_data = {"task": ""}
        response = await client.post("/tasks/", json=task_data)

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_task_missing_task_fails(self, client):
        """Test that creating a task without task field fails."""
        task_data = {"time_estimate": 60}
        response = await client.post("/tasks/", json=task_data)

        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_task_negative_time_estimate_fails(self, client):
        """Test that negative time_estimate fails validation."""
        task_data = {"task": "Test task", "time_estimate": -10}
        response = await client.post("/tasks/", json=task_data)

        assert response.status_code == 422


class TestReadTasks:
    """Tests for GET /tasks/ and GET /tasks/{id} endpoints."""

    @pytest.mark.asyncio
    async def test_read_empty_tasks(self, client):
        """Test reading tasks when none exist."""
        response = await client.get("/tasks/")

        assert response.status_code == 200
        data = response.json()
        assert data == []

    @pytest.mark.asyncio
    async def test_read_tasks(self, client, sample_task):
        """Test reading all tasks."""
        response = await client.get("/tasks/")

        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 1
        assert any(t["task"] == "Sample test task" for t in data)

    @pytest.mark.asyncio
    async def test_read_task_by_id(self, client, sample_task):
        """Test reading a specific task by ID."""
        task_id = sample_task.id
        response = await client.get(f"/tasks/{task_id}")

        assert response.status_code == 200
        data = response.json()
        assert data["id"] == task_id
        assert data["task"] == "Sample test task"
        assert data["time_estimate"] == 60

    @pytest.mark.asyncio
    async def test_read_task_not_found(self, client):
        """Test reading a non-existent task returns 404."""
        response = await client.get("/tasks/99999")

        assert response.status_code == 404
        data = response.json()
        assert "detail" in data
        assert "not found" in data["detail"].lower()

    @pytest.mark.asyncio
    async def test_read_tasks_with_pagination(self, client, sample_task):
        """Test reading tasks with skip and limit."""
        # Create more tasks
        for i in range(3):
            await client.post("/tasks/", json={"task": f"Task {i}"})

        # Test limit
        response = await client.get("/tasks/?limit=2")
        assert response.status_code == 200
        data = response.json()
        assert len(data) <= 2

        # Test skip
        response = await client.get("/tasks/?skip=1&limit=10")
        assert response.status_code == 200


class TestUpdateTask:
    """Tests for PUT /tasks/{id} endpoint."""

    @pytest.mark.asyncio
    async def test_update_task_full(self, client, sample_task):
        """Test fully updating a task."""
        task_id = sample_task.id
        update_data = {
            "task": "Updated task name",
            "time_estimate": 180
        }
        response = await client.put(f"/tasks/{task_id}", json=update_data)

        assert response.status_code == 200
        data = response.json()
        assert data["task"] == "Updated task name"
        assert data["time_estimate"] == 180
        assert data["id"] == task_id

    @pytest.mark.asyncio
    async def test_update_task_partial(self, client, sample_task):
        """Test partially updating only the task name."""
        task_id = sample_task.id
        update_data = {"task": "Partially updated task"}
        response = await client.put(f"/tasks/{task_id}", json=update_data)

        assert response.status_code == 200
        data = response.json()
        assert data["task"] == "Partially updated task"
        assert data["time_estimate"] == 60  # Unchanged

    @pytest.mark.asyncio
    async def test_update_task_partial_time_estimate(self, client, sample_task):
        """Test partially updating only time_estimate."""
        task_id = sample_task.id
        update_data = {"time_estimate": 90}
        response = await client.put(f"/tasks/{task_id}", json=update_data)

        assert response.status_code == 200
        data = response.json()
        assert data["task"] == "Sample test task"  # Unchanged
        assert data["time_estimate"] == 90

    @pytest.mark.asyncio
    async def test_update_task_to_null_time_estimate(self, client, sample_task):
        """Test updating time_estimate to null."""
        task_id = sample_task.id
        update_data = {"time_estimate": None}
        response = await client.put(f"/tasks/{task_id}", json=update_data)

        assert response.status_code == 200
        data = response.json()
        assert data["time_estimate"] is None

    @pytest.mark.asyncio
    async def test_update_task_not_found(self, client):
        """Test updating a non-existent task returns 404."""
        update_data = {"task": "Updated task"}
        response = await client.put("/tasks/99999", json=update_data)

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_update_task_negative_time_estimate_fails(self, client, sample_task):
        """Test that negative time_estimate fails validation."""
        task_id = sample_task.id
        update_data = {"time_estimate": -5}
        response = await client.put(f"/tasks/{task_id}", json=update_data)

        assert response.status_code == 422


class TestDeleteTask:
    """Tests for DELETE /tasks/{id} endpoint."""

    @pytest.mark.asyncio
    async def test_delete_task(self, client, sample_task):
        """Test deleting a task."""
        task_id = sample_task.id
        response = await client.delete(f"/tasks/{task_id}")

        assert response.status_code == 204

        # Verify task is deleted
        get_response = await client.get(f"/tasks/{task_id}")
        assert get_response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_task_not_found(self, client):
        """Test deleting a non-existent task returns 404."""
        response = await client.delete("/tasks/99999")

        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_multiple_tasks(self, client):
        """Test deleting multiple tasks sequentially."""
        # Create two tasks
        task1 = await client.post("/tasks/", json={"task": "Task 1"})
        task2 = await client.post("/tasks/", json={"task": "Task 2"})
        id1 = task1.json()["id"]
        id2 = task2.json()["id"]

        # Delete first task
        response1 = await client.delete(f"/tasks/{id1}")
        assert response1.status_code == 204

        # Delete second task
        response2 = await client.delete(f"/tasks/{id2}")
        assert response2.status_code == 204

        # Verify both deleted
        list_response = await client.get("/tasks/")
        tasks = list_response.json()
        assert len(tasks) == 0


class TestHealthCheck:
    """Tests for health check endpoint."""

    @pytest.mark.asyncio
    async def test_health_check(self, client):
        """Test health check endpoint returns healthy status."""
        response = await client.get("/health")

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
