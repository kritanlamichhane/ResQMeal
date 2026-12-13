"""
Shared Pytest Configuration for ShelfLife / ResQMeal Phased Tests
=================================================================
Configures Python import paths for both ``ai_engine`` (repo root) and
``backend`` (FastAPI app) and isolates test database runs.
"""

import os
import sys
from pathlib import Path
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = REPO_ROOT / "backend"

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("DATABASE_URL", f"sqlite:///{(REPO_ROOT / 'test_resqmeal.db').as_posix()}")
os.environ.setdefault("ENVIRONMENT", "testing")


@pytest.fixture(scope="session", autouse=True)
def cleanup_test_database():
    yield
    test_db = REPO_ROOT / "test_resqmeal.db"
    if test_db.exists():
        try:
            test_db.unlink()
        except Exception:
            pass
