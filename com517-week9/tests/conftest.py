"""Test set-up: use a separate test database, and reload the data before every test."""
import os
import sys
from pathlib import Path

os.environ["MONGODB_DB"] = "com517_library_test"  # never touch your real data
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest

from app import app
from seed import seed


@pytest.fixture
def client():
    seed()
    return app.test_client()
