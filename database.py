import sqlite3
from pathlib import Path

DATABASE_PATH = Path(__file__).parent / "data" / "priority_mirror.db"


def get_connection() -> sqlite3.Connection:
    DATABASE_PATH.parent.mkdir(exist_ok=True)

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    return connection


def initialize_database() -> None:
    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS snapshots (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                snapshot_type TEXT NOT NULL
                    CHECK (snapshot_type IN ('intention', 'reflection')),
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                reference_snapshot_id INTEGER,
                FOREIGN KEY (reference_snapshot_id) REFERENCES snapshots (id)
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS priorities (
                id INTEGER PRIMARY KEY,
                snapshot_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                urgency INTEGER NOT NULL CHECK (urgency BETWEEN 0 AND 100),
                importance INTEGER NOT NULL CHECK (importance BETWEEN 0 AND 100),
                FOREIGN KEY (snapshot_id) REFERENCES snapshots (id)
            )
        """)

        connection.commit()
    finally:
        connection.close()


def save_snapshot(
    title: str,
    snapshot_type: str,
    notes: str,
    priorities: list[dict],
    reference_snapshot_id: int | None = None,
) -> int:
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO snapshots (title, snapshot_type, notes, reference_snapshot_id)
            VALUES (?, ?, ?, ?)
            """,
            (title, snapshot_type, notes, reference_snapshot_id),
        )

        snapshot_id = cursor.lastrowid

        for priority in priorities:
            connection.execute(
                """
                INSERT INTO priorities (snapshot_id, name, urgency, importance)
                VALUES (?, ?, ?, ?)
                """,
                (
                    snapshot_id,
                    priority["name"],
                    priority["urgency"],
                    priority["importance"],
                ),
            )

        connection.commit()

        return snapshot_id
    except sqlite3.Error:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_snapshots() -> list[dict]:
    connection = get_connection()

    try:
        cursor = connection.execute("""
            SELECT id, title, snapshot_type, created_at
            FROM snapshots
            ORDER BY created_at DESC, id DESC
        """)

        snapshots = []

        for row in cursor.fetchall():
            snapshots.append(dict(row))

        return snapshots
    finally:
        connection.close()


def get_snapshot(snapshot_id: int) -> dict | None:
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            SELECT id, title, snapshot_type, notes, created_at, reference_snapshot_id
            FROM snapshots
            WHERE id = ?
            """,
            (snapshot_id,),
        )

        row = cursor.fetchone()

        if row is None:
            return None

        snapshot = dict(row)

        cursor = connection.execute(
            """
            SELECT name, urgency, importance
            FROM priorities
            WHERE snapshot_id = ?
            ORDER BY id
            """,
            (snapshot_id,),
        )

        priorities = []

        for row in cursor.fetchall():
            priorities.append(dict(row))

        snapshot["priorities"] = priorities

        return snapshot
    finally:
        connection.close()


if __name__ == "__main__":
    initialize_database()
    print("Database initialized.")
