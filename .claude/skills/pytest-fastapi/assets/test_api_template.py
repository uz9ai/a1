"""Template for FastAPI API endpoint tests."""

import pytest
from httpx import AsyncClient


class TestItemsAPI:
    """Test suite for Items API endpoints."""

    @pytest.mark.anyio
    async def test_create_item(self, async_client):
        """Test creating a new item."""
        payload = {
            "name": "Test Item",
            "description": "A test description",
        }

        response = await async_client.post("/items/", json=payload)

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == payload["name"]
        assert "id" in data
        assert data["description"] == payload["description"]

    @pytest.mark.anyio
    async def test_create_item_validation_error(self, async_client):
        """Test creating item with invalid data."""
        payload = {"name": ""}  # Invalid: name is required

        response = await async_client.post("/items/", json=payload)

        assert response.status_code == 422

    @pytest.mark.anyio
    async def test_read_items(self, async_client):
        """Test reading all items."""
        response = await async_client.get("/items/")

        assert response.status_code == 200
        assert isinstance(response.json(), list)

    @pytest.mark.anyio
    async def test_read_item(self, async_client):
        """Test reading a single item."""
        # Create an item first
        create = await async_client.post(
            "/items/", json={"name": "Test Item"}
        )
        item_id = create.json()["id"]

        # Read the item
        response = await async_client.get(f"/items/{item_id}")

        assert response.status_code == 200
        assert response.json()["id"] == item_id

    @pytest.mark.anyio
    async def test_read_item_not_found(self, async_client):
        """Test reading a non-existent item."""
        response = await async_client.get("/items/99999")

        assert response.status_code == 404
        assert response.json()["detail"] == "Item not found"

    @pytest.mark.anyio
    async def test_update_item(self, async_client):
        """Test updating an item."""
        # Create an item first
        create = await async_client.post(
            "/items/", json={"name": "Original Name"}
        )
        item_id = create.json()["id"]

        # Update the item
        payload = {"name": "Updated Name", "description": "Updated desc"}
        response = await async_client.put(f"/items/{item_id}", json=payload)

        assert response.status_code == 200
        assert response.json()["name"] == "Updated Name"

    @pytest.mark.anyio
    async def test_delete_item(self, async_client):
        """Test deleting an item."""
        # Create an item first
        create = await async_client.post(
            "/items/", json={"name": "To Delete"}
        )
        item_id = create.json()["id"]

        # Delete the item
        response = await async_client.delete(f"/items/{item_id}")

        assert response.status_code == 204

        # Verify deletion
        get_response = await async_client.get(f"/items/{item_id}")
        assert get_response.status_code == 404


class TestItemsAPIWithAuth:
    """Test suite for Items API with authentication."""

    @pytest.mark.anyio
    async def test_create_item_unauthorized(self, async_client):
        """Test creating item without authentication."""
        response = await async_client.post(
            "/items/", json={"name": "Secret Item"}
        )
        assert response.status_code == 401

    @pytest.mark.anyio
    async def test_create_item_authorized(self, async_client, auth_token):
        """Test creating item with valid authentication."""
        response = await async_client.post(
            "/items/",
            json={"name": "Authorized Item"},
            headers={"Authorization": f"Bearer {auth_token}"},
        )
        assert response.status_code == 201
