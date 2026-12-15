"""Remove personal data from access events already in the activity log.

Clears the person, credential and apartment from every event that is not yet
anonymized, keeps only diagnostic metadata, and deletes notification delivery
rows, which would otherwise link events back to people. This cannot be undone:
take a database snapshot first.

The script uses only the standard library and does not import the
application, so it never touches the door relay's GPIO pin and is safe to run
while the API is running. Run the API once on the new version first, so the
is_anonymized column exists.

Usage, from services/access-api (DATABASE_URL is read from the environment
or .env, default sqlite:///./data.db):
    python3 scripts/anonymize_activity_log.py --dry-run
    python3 scripts/anonymize_activity_log.py
"""

import argparse
import json
import os
import sqlite3


def _database_path():
    url = os.environ.get("DATABASE_URL")
    if not url and os.path.exists(".env"):
        with open(".env", encoding="utf-8") as env_file:
            for line in env_file:
                key, _, value = line.strip().partition("=")
                if key == "DATABASE_URL":
                    url = value.strip().strip("'\"")
    url = url or "sqlite:///./data.db"
    if not url.startswith("sqlite:///"):
        raise SystemExit("Only SQLite databases are supported.")
    return url[len("sqlite:///"):]


def anonymize_metadata(metadata_json):
    """Mirror src.access_events.anonymize_metadata for stored JSON."""
    try:
        metadata = json.loads(metadata_json) if metadata_json else {}
    except json.JSONDecodeError:
        metadata = {}
    if not isinstance(metadata, dict) or not metadata.get("shared_pin_match"):
        return None
    return json.dumps(
        {
            "matched_credentials_count": len(metadata.get("matched_credentials") or []),
            "shared_pin_match": True,
        },
        sort_keys=True,
    )


def anonymize(dry_run):
    path = _database_path()
    connection = sqlite3.connect(path, timeout=30)
    try:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(access_events)")}
        if "is_anonymized" not in columns:
            raise SystemExit(
                "access_events.is_anonymized is missing: start the API on the new version first."
            )
        rows = connection.execute(
            "SELECT id, metadata_json FROM access_events WHERE is_anonymized = 0"
        ).fetchall()
        deliveries = connection.execute(
            "SELECT COUNT(*) FROM notification_deliveries"
        ).fetchone()[0]
        print(f"Database: {path}")
        print(f"Events to anonymize: {len(rows)}")
        print(f"Notification delivery rows to delete: {deliveries}")
        if dry_run:
            print("Dry run: nothing changed.")
            return

        with connection:
            connection.executemany(
                """
                UPDATE access_events
                SET user_id = NULL, actor_user_id = NULL, credential_id = NULL,
                    credential_label = NULL, apartment_id = NULL,
                    metadata_json = ?, is_anonymized = 1
                WHERE id = ?
                """,
                [(anonymize_metadata(metadata), event_id) for event_id, metadata in rows],
            )
            connection.execute("DELETE FROM notification_deliveries")
        print("Done.")
    finally:
        connection.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true")
    anonymize(parser.parse_args().dry_run)
