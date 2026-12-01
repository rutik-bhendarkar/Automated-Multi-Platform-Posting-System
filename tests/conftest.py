"""Shared fixtures.

API tests never touch real platforms (the posting service is replaced with
fakes) and never make real network calls. A temporary API key is injected so
existing tests keep working without sending real credentials; dedicated security
tests temporarily remove the auth override to exercise real 401/403 behaviour.
"""

import os
import tempfile

import pytest

from app import main as main_module
import app.config as config_module
from app.auth import require_api_key
from app.config import Settings
from app.database import Database
from app.idempotency import IdempotencyStore
from app.middleware.rate_limit import RateLimiter
from app.main import app
from app.services.posting_service import PostingService, get_posting_service
from tests.fakes import FakePlatform

# Temporary API key used by the test suite. It is injected into the app's
# settings and is never a real credential.
TEST_API_KEY = "test-secret-key-12345"


@pytest.fixture(autouse=True)
def fake_posting_service(monkeypatch):
    """Never touch real platforms from API tests, even if a real .env exists.

    Injects a temporary API key into the application settings and bypasses the
    authentication dependency by default. Security tests that need to exercise
    real authentication remove the ``require_api_key`` override and send their
    own ``X-API-Key`` header.
    """
    test_settings = Settings(posting_api_key=TEST_API_KEY)
    monkeypatch.setattr(main_module, "settings", test_settings)
    monkeypatch.setattr(config_module, "settings", test_settings)

    # Permissive rate limiter so the test suite is not throttled.
    main_module.app.state.rate_limiter = RateLimiter(limit=10 ** 9, window_seconds=1)

    # Fresh, isolated idempotency store for every test.
    db_fd, db_path = tempfile.mkstemp(suffix=".sqlite")
    os.close(db_fd)
    try:
        test_db = Database(f"sqlite:///{db_path}")
        test_store = IdempotencyStore(test_db)
        monkeypatch.setattr(main_module, "database", test_db)
        monkeypatch.setattr(main_module, "idempotency_store", test_store)
    finally:
        # The database file is removed lazily by the OS; attempt cleanup.
        try:
            os.unlink(db_path)
        except OSError:
            pass

    service = PostingService([FakePlatform("Fake A"), FakePlatform("Fake B")])
    app.dependency_overrides[get_posting_service] = lambda: service
    app.dependency_overrides[require_api_key] = lambda: "test-caller"
    yield
    app.dependency_overrides.clear()
