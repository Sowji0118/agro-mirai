"""Standalone seed script for the e2e run (Playwright's webServer starts
this, then the real Flask server, against the same SQLite file -- see
playwright.config.js). Not used by the shipped app or by the pytest
suite; e2e-only. Deletes any existing e2e DB file first so a run always
starts from a known, empty state.
"""
import os
import sys
import uuid
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "src"))
sys.path.insert(0, SRC)

DB_PATH = os.path.join(HERE, "e2e.db")
ADMIN_EMAIL = "e2e-admin@example.com"
ADMIN_PASSWORD = "e2e-password-123"

if os.path.exists(DB_PATH):
    os.remove(DB_PATH)

from agro_mirai.auth.password import hash_password  # noqa: E402
from agro_mirai.persistence.models import Farmer  # noqa: E402
from agro_mirai.persistence.sqlite_store import SQLiteDataStore  # noqa: E402

store = SQLiteDataStore(DB_PATH)
now = datetime.now(timezone.utc)
store.save_farmer(Farmer(
    id=str(uuid.uuid4()),
    created_at=now,
    updated_at=now,
    name="E2E Admin",
    preferred_language="en",
    email=ADMIN_EMAIL,
    password_hash=hash_password(ADMIN_PASSWORD),
    role="admin",
))
print(f"seeded admin {ADMIN_EMAIL} into {DB_PATH}")
