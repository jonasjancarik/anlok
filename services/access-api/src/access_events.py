import asyncio
import threading

import src.access_event_store as access_event_store
from src.activity_log_settings import is_event_fully_logged
from src.logger import logger
from src.notifications import send_access_event_notifications


def _dispatch_notifications(access_event_id, event, record_deliveries):
    kwargs = {"event": event, "record_deliveries": record_deliveries}
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        thread = threading.Thread(
            target=send_access_event_notifications,
            args=(access_event_id,),
            kwargs=kwargs,
            daemon=True,
        )
        thread.start()
        return

    loop.create_task(
        asyncio.to_thread(send_access_event_notifications, access_event_id, **kwargs)
    )


def anonymize_metadata(metadata):
    """Keep only what helps diagnose the reader, never who or which credential."""
    if not metadata:
        return None
    anonymized = {}
    if metadata.get("shared_pin_match"):
        anonymized["shared_pin_match"] = True
        anonymized["matched_credentials_count"] = len(
            metadata.get("matched_credentials") or []
        )
    return anonymized or None


def record_access_event(
    method,
    outcome,
    user_id=None,
    actor_user_id=None,
    credential_id=None,
    credential_label=None,
    apartment_id=None,
    reason=None,
    source=None,
    metadata=None,
    notify=True,
):
    named_user_ids = [user_id, actor_user_id]
    named_user_ids.extend((metadata or {}).get("matched_user_ids") or [])
    full_log = is_event_fully_logged(apartment_id, named_user_ids)
    full_event = {
        "method": method,
        "outcome": outcome,
        "user_id": user_id,
        "actor_user_id": actor_user_id,
        "credential_id": credential_id,
        "credential_label": credential_label,
        "apartment_id": apartment_id,
        "reason": reason,
        "source": source,
        "metadata": metadata or {},
    }

    if full_log:
        stored = dict(full_event, is_anonymized=False)
    else:
        stored = {
            "method": method,
            "outcome": outcome,
            "reason": reason,
            "source": source,
            "metadata": anonymize_metadata(metadata),
            "is_anonymized": True,
        }

    try:
        event = access_event_store.save_access_event(**stored)
    except Exception as error:
        logger.error("Failed to record access event: %s", error)
        return None

    # Notifications go to the credential's owner even when the log is
    # anonymized; they are built from the in-memory event, not the stored one.
    if notify and event and (user_id or (metadata or {}).get("matched_user_ids")):
        _dispatch_notifications(
            event["id"],
            dict(full_event, id=event["id"]),
            record_deliveries=full_log,
        )

    return event
