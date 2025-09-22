
"""Tests for the SRE API service."""

import pytest
from fastapi.testclient import TestClient
from unittest.mock import AsyncMock, patch

from main import app, get_db

# Test client
client = TestClient(app)

# Mock database dependency
async def override_get_db():
    mock_db = AsyncMock()
    yield mock_db

app.dependency_overrides[get_db] = override_get_db


class TestHealthChecks:
    """Test health check endpoints."""

    def test_health_check(self):
        """Test basic health check."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "version" in data

    @patch('main.get_db_pool')
    async def test_readiness_check_success(self, mock_pool):
        """Test successful readiness check."""
        # Mock database connection
        mock_connection = AsyncMock()
        mock_connection.fetchval.return_value = 1
        mock_pool.return_value.acquire.return_value.__aenter__.return_value = mock_connection

        response = client.get("/ready")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ready"
        assert data["checks"]["database"] == "ok"

    def test_metrics_endpoint(self):
        """Test Prometheus metrics endpoint."""
        response = client.get("/metrics")
        assert response.status_code == 200
        assert "text/plain" in response.headers["content-type"]


class TestUserAPI:
    """Test user API endpoints."""

    @patch('main.get_db')
    def test_create_user(self, mock_get_db):
        """Test user creation."""
        # Mock database response
        mock_db = AsyncMock()
        mock_db.fetchrow.return_value = {
            'id': 1,
            'name': 'Test User',
            'email': 'test@example.com',
            'created_at': '2025-09-21T10:00:00'
        }
        mock_get_db.return_value.__aenter__.return_value = mock_db

        response = client.post("/api/v1/users", json={
            "name": "Test User",
            "email": "test@example.com"
        })

        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "Test User"
        assert data["email"] == "test@example.com"
        assert data["id"] == 1

    @patch('main.get_db')
    def test_get_user(self, mock_get_db):
        """Test getting a user."""
        # Mock database response
        mock_db = AsyncMock()
        mock_db.fetchrow.return_value = {
            'id': 1,
            'name': 'Test User',
            'email': 'test@example.com',
            'created_at': '2025-09-21T10:00:00'
        }
        mock_get_db.return_value.__aenter__.return_value = mock_db

        response = client.get("/api/v1/users/1")
        assert response.status_code == 200
        data = response.json()
        assert data["id"] == 1
        assert data["name"] == "Test User"

    @patch('main.get_db')
    def test_get_user_not_found(self, mock_get_db):
        """Test getting non-existent user."""
        mock_db = AsyncMock()
        mock_db.fetchrow.return_value = None
        mock_get_db.return_value.__aenter__.return_value = mock_db

        response = client.get("/api/v1/users/999")
        assert response.status_code == 404
        assert response.json()["detail"] == "User not found"

    @patch('main.get_db')
    def test_list_users(self, mock_get_db):
        """Test listing users."""
        mock_db = AsyncMock()
        mock_db.fetch.return_value = [
            {
                'id': 1,
                'name': 'User 1',
                'email': 'user1@example.com',
                'created_at': '2025-09-21T10:00:00'
            },
            {
                'id': 2,
                'name': 'User 2',
                'email': 'user2@example.com',
                'created_at': '2025-09-21T10:01:00'
            }
        ]
        mock_get_db.return_value.__aenter__.return_value = mock_db

        response = client.get("/api/v1/users")
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert data[0]["name"] == "User 1"
        assert data[1]["name"] == "User 2"


# Pytest configuration
@pytest.fixture(scope="session")
def test_app():
    """Create test application."""
    return app


if __name__ == "__main__":
    pytest.main([__file__])
