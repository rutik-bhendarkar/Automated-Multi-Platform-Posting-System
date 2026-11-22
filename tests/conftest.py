"""Shared fixtures."""

import pytest

from app.main import app
from app.services.posting_service import PostingService, get_posting_service
from tests.fakes import FakePlatform


@pytest.fixture(autouse=True)
def fake_posting_service():
    """Never touch real platforms from API tests, even if a real .env exists."""
    service = PostingService([FakePlatform("Fake A"), FakePlatform("Fake B")])
    app.dependency_overrides[get_posting_service] = lambda: service
    yield
    app.dependency_overrides.clear()
