"""
Pytest configuration and fixtures for Openclaw Empresa tests.

Provides:
- FastAPI test client
- Test database fixtures
- Authentication fixtures
- Mock data factories
"""

import sys
import os
import pytest
import asyncio
from typing import Generator, Any
from unittest.mock import Mock, MagicMock

# Add backend to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from fastapi.testclient import TestClient
from app.main import app
from app.auth.in_memory_store import USER_STORE
from app.auth.models import User, UserRole, TokenPayload
from app.auth.password import hash_password
from app.auth.jwt import create_access_token


# ============================================================================
# Pytest Configuration
# ============================================================================

@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


# ============================================================================
# Test Client
# ============================================================================

@pytest.fixture(scope="function")
def client() -> Generator:
    """FastAPI test client."""
    return TestClient(app)


# ============================================================================
# Test Users & Authentication
# ============================================================================

@pytest.fixture(scope="session")
def setup_test_users():
    """Setup test users in the in-memory store."""
    # Admin user
    admin_user = User(
        user_id="admin-001",
        username="admin",
        email="admin@openclaw.com",
        hashed_password=hash_password("admin123"),
        roles=[UserRole.ADMIN, UserRole.AUDITOR],
        is_active=True,
    )
    USER_STORE.add(admin_user)

    # Auditor user
    auditor_user = User(
        user_id="auditor-001",
        username="auditor",
        email="auditor@openclaw.com",
        hashed_password=hash_password("auditor123"),
        roles=[UserRole.AUDITOR],
        is_active=True,
    )
    USER_STORE.add(auditor_user)

    # Viewer user
    viewer_user = User(
        user_id="viewer-001",
        username="viewer",
        email="viewer@openclaw.com",
        hashed_password=hash_password("viewer123"),
        roles=[UserRole.VIEWER],
        is_active=True,
    )
    USER_STORE.add(viewer_user)

    # Inactive user
    inactive_user = User(
        user_id="inactive-001",
        username="inactive",
        email="inactive@openclaw.com",
        hashed_password=hash_password("inactive123"),
        roles=[UserRole.VIEWER],
        is_active=False,
    )
    USER_STORE.add(inactive_user)

    return {
        "admin": admin_user,
        "auditor": auditor_user,
        "viewer": viewer_user,
        "inactive": inactive_user,
    }


@pytest.fixture(scope="function")
def admin_token(setup_test_users) -> str:
    """JWT access token for admin user."""
    payload = TokenPayload(
        sub="admin-001",
        username="admin",
        roles=["admin", "auditor"],
    )
    return create_access_token(payload)


@pytest.fixture(scope="function")
def auditor_token(setup_test_users) -> str:
    """JWT access token for auditor user."""
    payload = TokenPayload(
        sub="auditor-001",
        username="auditor",
        roles=["auditor"],
    )
    return create_access_token(payload)


@pytest.fixture(scope="function")
def viewer_token(setup_test_users) -> str:
    """JWT access token for viewer user."""
    payload = TokenPayload(
        sub="viewer-001",
        username="viewer",
        roles=["viewer"],
    )
    return create_access_token(payload)


@pytest.fixture(scope="function")
def client_token(setup_test_users) -> str:
    """JWT access token for client user."""
    payload = TokenPayload(
        sub="client-001",
        username="client",
        roles=["client"],
    )
    return create_access_token(payload)


# ============================================================================
# Request Headers
# ============================================================================

@pytest.fixture(scope="function")
def admin_headers(admin_token) -> dict:
    """Headers with admin JWT token."""
    return {
        "Authorization": f"Bearer {admin_token}",
        "Content-Type": "application/json",
    }


@pytest.fixture(scope="function")
def auditor_headers(auditor_token) -> dict:
    """Headers with auditor JWT token."""
    return {
        "Authorization": f"Bearer {auditor_token}",
        "Content-Type": "application/json",
    }


@pytest.fixture(scope="function")
def viewer_headers(viewer_token) -> dict:
    """Headers with viewer JWT token."""
    return {
        "Authorization": f"Bearer {viewer_token}",
        "Content-Type": "application/json",
    }


# ============================================================================
# Mock Data Factories
# ============================================================================

@pytest.fixture(scope="function")
def sample_facility_data() -> dict:
    """Sample facility data for testing."""
    return {
        "facility_id": "fac-001",
        "facility_name": "Test Facility",
        "location": "São Paulo, SP",
        "cnpj": "12.345.678/0001-90",
        "sector": "Manufacturing",
        "employees": 150,
    }


@pytest.fixture(scope="function")
def sample_audit_request(sample_facility_data) -> dict:
    """Sample audit workflow request."""
    return {
        "facility_id": sample_facility_data["facility_id"],
        "facility_name": sample_facility_data["facility_name"],
        "auditor_name": "John Auditor",
        "findings_data": [
            {
                "id": "finding-001",
                "category": "Safety Equipment",
                "severity": "HIGH",
                "description": "Missing PPE",
            },
        ],
        "compliance_percentage": 75.5,
        "generate_report": True,
    }


@pytest.fixture(scope="function")
def sample_coordination_request(sample_facility_data) -> dict:
    """Sample coordination workflow request."""
    return {
        "workflow_name": "schedule_audit",
        "facility_id": sample_facility_data["facility_id"],
        "task_data": {
            "preferred_date": "2026-03-01",
            "preferred_time": "10:00",
        },
        "user_id": "auditor-001",
        "username": "auditor",
        "roles": ["auditor"],
    }


# ============================================================================
# Mock Objects
# ============================================================================

@pytest.fixture(scope="function")
def mock_audit_system() -> Mock:
    """Mock audit system."""
    return MagicMock()


@pytest.fixture(scope="function")
def mock_coordination_system() -> Mock:
    """Mock coordination system."""
    return MagicMock()


# ============================================================================
# Cleanup
# ============================================================================

@pytest.fixture(autouse=True)
def cleanup_user_store():
    """Clear user store before and after each test."""
    # Setup: clear before test (except the ones we just added)
    yield
    # Teardown: optionally clear after test if needed
    # USER_STORE.users.clear()  # Uncomment if isolation is needed


# ============================================================================
# Test Markers
# ============================================================================

def pytest_configure(config):
    """Register custom markers."""
    config.addinivalue_line("markers", "unit: mark test as a unit test")
    config.addinivalue_line("markers", "integration: mark test as an integration test")
    config.addinivalue_line("markers", "slow: mark test as slow running")
    config.addinivalue_line("markers", "audit: mark test as audit system test")
    config.addinivalue_line("markers", "coordination: mark test as coordination system test")
    config.addinivalue_line("markers", "auth: mark test as authentication test")
    config.addinivalue_line("markers", "api: mark test as API endpoint test")
