import os
import sqlite3

import pytest

# Use a dedicated test-only key when importing the corrected application.
# This value is not intended for deployment.
os.environ["FLASK_SECRET_KEY"] = "pytest-only-key-not-for-deployment"

import app as app_module
from app import app as flask_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    """Provide an isolated database and Flask test client."""

    database_path = tmp_path / "test-expenses.sqlite"

    connection = sqlite3.connect(database_path)

    connection.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            username TEXT,
            password TEXT,
            name TEXT,
            role TEXT
        );

        CREATE TABLE claims (
            id INTEGER PRIMARY KEY,
            user_id INTEGER,
            merchant TEXT,
            amount REAL,
            note TEXT,
            status TEXT
        );
    """)

    connection.executemany(
        """
        INSERT INTO users (id, username, password, name, role)
        VALUES (?, ?, ?, ?, ?)
        """,
        [
            (1, "jdoe", "test-only", "Jane Doe", "staff"),
            (2, "rsmith", "test-only", "Rob Smith", "staff"),
        ],
    )

    connection.execute(
        """
        INSERT INTO claims
            (id, user_id, merchant, amount, note, status)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (3, 2, "Tesco", 18.20, "Team lunch", "pending"),
    )

    connection.commit()
    connection.close()

    # Override the application database without touching expenses.db.
    monkeypatch.setattr(app_module, "DB", str(database_path))
    monkeypatch.setitem(flask_app.config, "TESTING", True)

    with flask_app.test_client() as test_client:
        yield test_client


SECURITY_CASES = [
    pytest.param(
        "/claim/3",
        404,
        id="idor-cross-user-claim",
    ),
    pytest.param(
        "/debug/config",
        404,
        id="debug-config-not-exposed",
    ),
]


@pytest.mark.parametrize(
    ("endpoint", "expected_status"),
    SECURITY_CASES,
)
def test_staff_user_cannot_access_protected_resources(
    client,
    endpoint,
    expected_status,
):
    """A staff user must not retrieve another user's claim or debug config."""

    # Establish a session for jdoe (user ID 1).
    with client.session_transaction() as session:
        session["uid"] = 1

    response = client.get(endpoint)

    assert response.status_code == expected_status, (
        f"Expected HTTP {expected_status} for {endpoint}, "
        f"received HTTP {response.status_code}"
    )
