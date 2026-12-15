"""Remove personal data from access events already in the activity log.

Clears the person, credential and apartment from every event that is not yet
anonymized, keeps only diagnostic metadata, and deletes notification delivery
rows, which would otherwise link events back to people. This cannot be undone:
take a database snapshot first.

Usage, from services/access-api:
    uv run python scripts/anonymize_activity_log.py --dry-run
    uv run python scripts/anonymize_activity_log.py
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.access_event_store import _metadata_from_json, _metadata_to_json  # noqa: E402
from src.access_events import anonymize_metadata  # noqa: E402
from src.db import AccessEvent, NotificationDelivery, get_db, init_db  # noqa: E402


def anonymize(dry_run):
    init_db()
    with get_db() as db:
        events = (
            db.query(AccessEvent)
            .filter(AccessEvent.is_anonymized.is_(False))
            .all()
        )
        deliveries = db.query(NotificationDelivery).count()
        print(f"Events to anonymize: {len(events)}")
        print(f"Notification delivery rows to delete: {deliveries}")
        if dry_run:
            print("Dry run: nothing changed.")
            return

        for event in events:
            event.user_id = None
            event.actor_user_id = None
            event.credential_id = None
            event.credential_label = None
            event.apartment_id = None
            event.metadata_json = _metadata_to_json(
                anonymize_metadata(_metadata_from_json(event.metadata_json))
            )
            event.is_anonymized = True
        db.query(NotificationDelivery).delete(synchronize_session=False)
        db.commit()
        print("Done.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--dry-run", action="store_true")
    anonymize(parser.parse_args().dry_run)
