import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory

import database


def test_database() -> None:
    with TemporaryDirectory() as temporary_directory:
        database.DATABASE_PATH = Path(temporary_directory) / "test.db"

        database.initialize_database()

        assert database.get_snapshots() == []
        assert database.get_snapshot(9999) is None

        print("Empty database test passed.")

        priorities = [
            {"name": "Study", "urgency": 90, "importance": 95},
            {"name": "Exercise", "urgency": 40, "importance": 85},
        ]

        intention_id = database.save_snapshot(
            "December intentions",
            "intention",
            "I want to balance study and exercise.",
            priorities,
        )

        intention = database.get_snapshot(intention_id)

        assert intention is not None
        assert intention["priorities"] == priorities

        print("Saving and retrieving an intention passed.")

        intention["priorities"][0]["urgency"] = 60
        intention["priorities"][1]["importance"] = 70

        reflection_id = database.save_snapshot(
            "December reflection",
            "reflection",
            "My priorities changed during December.",
            intention["priorities"],
        )

        original = database.get_snapshot(intention_id)
        reflection = database.get_snapshot(reflection_id)

        assert original is not None
        assert reflection is not None
        assert intention_id != reflection_id
        assert original["priorities"] == priorities
        assert reflection["priorities"][0]["urgency"] == 60
        assert reflection["priorities"][1]["importance"] == 70

        print("Historical preservation test passed.")

        snapshots = database.get_snapshots()

        assert len(snapshots) == 2
        assert snapshots[0]["id"] == reflection_id
        assert snapshots[1]["id"] == intention_id

        print("Snapshot ordering test passed.")

        try:
            database.save_snapshot("Invalid map", "invalid", "", priorities)
        except sqlite3.IntegrityError:
            print("Invalid snapshot type test passed.")
        else:
            raise AssertionError("Invalid snapshot type was accepted.")

        connection = database.get_connection()

        try:
            connection.execute(
                """
                INSERT INTO priorities (snapshot_id, name, urgency, importance)
                VALUES (?, ?, ?, ?)
                """,
                (9999, "Invalid priority", 50, 50),
            )
        except sqlite3.IntegrityError:
            print("Foreign key test passed.")
        else:
            raise AssertionError("Invalid foreign key was accepted.")
        finally:
            connection.close()

        assert len(database.get_snapshots()) == 2

        print("All database tests passed.")


if __name__ == "__main__":
    test_database()
