"""
pytest configuration and shared fixtures.
Actual test fixtures will be added in Phase 5.
"""
import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app


@pytest.fixture
async def async_client():
    """Async HTTP client wired to the FastAPI app — no real server needed."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        yield client
