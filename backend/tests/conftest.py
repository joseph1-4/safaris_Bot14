import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.rate_limit import reset_rate_limiter


@pytest.fixture(autouse=True)
def _clean_rate_limiter():
    reset_rate_limiter()
    yield
    reset_rate_limiter()


@pytest.fixture
def client():
    return TestClient(app)
