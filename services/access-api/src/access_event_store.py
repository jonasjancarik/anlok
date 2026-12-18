import datetime
import json
import unicodedata

from sqlalchemy import or_
from sqlalchemy.orm import joinedload

from src.db import (
    AccessEvent,
    NotificationDelivery,
    NotificationDevice,
    User,
    get_db,
)
from src.logger import logger


def _metadata_to_json(metadata):
    if metadata is None:
        return None
    return json.dumps(metadata, sort_keys=True)


def _metadata_from_json(metadata_json):
    if not metadata_json:
        return {}
    try:
        return json.loads(metadata_json)
    except json.JSONDecodeError:
        return {}


def _access_event_query(session):
    return session.query(AccessEvent).options(
        joinedload(AccessEvent.user).joinedload(User.apartment),
        joinedload(AccessEvent.actor_user),
        joinedload(AccessEvent.apartment),
    )


def _access_event_to_dict(event):
    user = event.user
    actor_user = event.actor_user
    apartment = event.apartment or (user.apartment if user and user.apartment else None)

    return {
        "id": event.id,
        "created_at": str(event.created_at),
        "method": event.method,
        "outcome": event.outcome,
        "user_id": event.user_id,
        "user_name": user.name if user else None,
        "user_email": user.email if user else None,
        "actor_user_id": event.actor_user_id,
        "actor_user_name": actor_user.name if actor_user else None,
        "credential_id": event.credential_id,
        "credential_label": event.credential_label,
        "apartment_id": event.apartment_id,
        "apartment_number": apartment.number if apartment else None,
        "reason": event.reason,
        "source": event.source,
        "metadata": _metadata_from_json(event.metadata_json),
        "is_anonymized": bool(event.is_anonymized),
    }


def save_access_event(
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
    is_anonymized=False,
):
    with get_db() as db:
        event = AccessEvent(
            method=method,
            outcome=outcome,
            user_id=user_id,
            actor_user_id=actor_user_id,
            credential_id=credential_id,
            credential_label=credential_label,
            apartment_id=apartment_id,
            reason=reason,
            source=source,
            metadata_json=_metadata_to_json(metadata),
            is_anonymized=is_anonymized,
        )
        db.add(event)
        db.commit()
        event = _access_event_query(db).filter(AccessEvent.id == event.id).first()
        if is_anonymized:
            logger.info(
                "Access event recorded: method=%s outcome=%s", method, outcome
            )
        else:
            logger.info(
                "Access event recorded: method=%s outcome=%s user_id=%s actor_user_id=%s",
                method,
                outcome,
                user_id,
                actor_user_id,
            )
        return _access_event_to_dict(event)


# Words people may type for each way of opening the door, as the apps show it.
_METHOD_SEARCH_WORDS = {
    "pin": "pin code",
    "rfid": "rfid card tag chip",
    "remote_unlock": "app remote phone",
}
_OUTCOME_SEARCH_WORDS = {
    "granted": "granted allowed opened",
    "denied": "denied refused rejected",
}
# Searching reads events newest first and stops after this many.
SEARCH_SCAN_LIMIT = 20000


def normalize_search_text(value):
    """Lower-case text and drop accents, so "jancarik" finds "Jančařík"."""
    decomposed = unicodedata.normalize("NFKD", str(value or ""))
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch)).casefold()


def _event_search_text(event):
    parts = [
        event.get("user_name"),
        event.get("user_email"),
        event.get("actor_user_name"),
        event.get("credential_label"),
        event.get("apartment_number"),
        event.get("reason"),
        (event.get("reason") or "").replace("_", " "),
        event.get("source"),
        event.get("method"),
        _METHOD_SEARCH_WORDS.get(event.get("method"), ""),
        event.get("outcome"),
        _OUTCOME_SEARCH_WORDS.get(event.get("outcome"), ""),
    ]
    return normalize_search_text(" ".join(str(part) for part in parts if part))


def list_access_events(current_user, limit=50, user_id=None, search=None):
    bounded_limit = max(1, min(int(limit), 200))

    with get_db() as db:
        query = _access_event_query(db)
        role = getattr(current_user, "role", None)
        current_user_id = getattr(current_user, "id", None)

        if role == "admin":
            pass
        elif role == "apartment_admin":
            query = query.filter(
                AccessEvent.apartment_id == getattr(current_user, "apartment_id", None)
            )
        else:
            query = query.filter(
                or_(
                    AccessEvent.user_id == current_user_id,
                    AccessEvent.actor_user_id == current_user_id,
                )
            )

        if user_id is not None:
            query = query.filter(
                or_(AccessEvent.user_id == user_id, AccessEvent.actor_user_id == user_id)
            )

        query = query.order_by(AccessEvent.created_at.desc(), AccessEvent.id.desc())
        terms = normalize_search_text(search).split()
        if not terms:
            events = query.limit(bounded_limit).all()
            return [_access_event_to_dict(event) for event in events]

        # Names may carry accents, which SQLite can't fold, so the scoped
        # events are matched here, newest first, until the page is full.
        matches = []
        page_size = 500
        for offset in range(0, SEARCH_SCAN_LIMIT, page_size):
            page = query.offset(offset).limit(page_size).all()
            for event in page:
                item = _access_event_to_dict(event)
                text_value = _event_search_text(item)
                if all(term in text_value for term in terms):
                    matches.append(item)
                    if len(matches) >= bounded_limit:
                        return matches
            if len(page) < page_size:
                break
        return matches


def get_access_event_summary(event_id):
    with get_db() as db:
        event = _access_event_query(db).filter(AccessEvent.id == event_id).first()
        if not event:
            return None
        return _access_event_to_dict(event)


def _notification_device_to_dict(device):
    return {
        "id": device.id,
        "user_id": device.user_id,
        "push_token": device.push_token,
        "provider": device.provider,
        "platform": device.platform,
        "environment": device.environment,
        "created_at": str(device.created_at),
        "updated_at": str(device.updated_at),
        "last_registered_at": str(device.last_registered_at),
        "is_active": device.is_active,
    }


def upsert_notification_device(
    user_id, push_token, provider, platform=None, environment=None
):
    now = datetime.datetime.utcnow()
    with get_db() as db:
        device = (
            db.query(NotificationDevice)
            .filter(NotificationDevice.push_token == push_token)
            .first()
        )
        if device:
            device.user_id = user_id
            device.push_token = push_token
            device.legacy_expo_push_token = push_token
            device.provider = provider
            device.platform = platform
            device.environment = environment
            device.updated_at = now
            device.last_registered_at = now
            device.is_active = True
        else:
            device = NotificationDevice(
                user_id=user_id,
                push_token=push_token,
                legacy_expo_push_token=push_token,
                provider=provider,
                platform=platform,
                environment=environment,
                created_at=now,
                updated_at=now,
                last_registered_at=now,
                is_active=True,
            )
            db.add(device)

        db.commit()
        db.refresh(device)
        logger.info("Notification device registered for user %s", user_id)
        return _notification_device_to_dict(device)


def deactivate_notification_device(push_token, user_id=None):
    now = datetime.datetime.utcnow()
    with get_db() as db:
        query = db.query(NotificationDevice).filter(
            NotificationDevice.push_token == push_token
        )
        if user_id is not None:
            query = query.filter(NotificationDevice.user_id == user_id)
        device = query.first()
        if not device:
            return False
        device.is_active = False
        device.updated_at = now
        db.commit()
        logger.info("Notification device deactivated for user %s", device.user_id)
        return True


def get_active_notification_devices(user_id):
    with get_db() as db:
        devices = (
            db.query(NotificationDevice)
            .filter(
                NotificationDevice.user_id == user_id,
                NotificationDevice.is_active.is_(True),
                NotificationDevice.push_token.isnot(None),
                NotificationDevice.provider.in_(("apns", "fcm")),
            )
            .all()
        )
        return [_notification_device_to_dict(device) for device in devices]


def create_notification_delivery(access_event_id, user_id, notification_device_id):
    with get_db() as db:
        delivery = NotificationDelivery(
            access_event_id=access_event_id,
            user_id=user_id,
            notification_device_id=notification_device_id,
            status="queued",
        )
        db.add(delivery)
        db.commit()
        db.refresh(delivery)
        return delivery.id


def update_notification_delivery(
    delivery_id, status, provider_message_id=None, error=None
):
    now = datetime.datetime.utcnow()
    with get_db() as db:
        delivery = (
            db.query(NotificationDelivery)
            .filter(NotificationDelivery.id == delivery_id)
            .first()
        )
        if not delivery:
            return False
        delivery.status = status
        delivery.provider_message_id = provider_message_id
        delivery.error = error
        delivery.updated_at = now
        db.commit()
        return True


GUEST_WATCHER_ROLES = ("apartment_admin", "admin")


def _apartment_has_active_admin(db, apartment_id):
    return (
        db.query(User.id)
        .filter(
            User.apartment_id == apartment_id,
            User.role == "apartment_admin",
            User.is_active.is_(True),
        )
        .first()
        is not None
    )


def get_guest_access_watchers(user_ids):
    """For each guest among user_ids, the people to tell about their door use.

    Returns a list of {"guest_id", "guest_name", "watcher_ids"}:
    - the active apartment admins (and building admins living there) of the
      guest's apartment who have not turned these notifications off, and
    - when the apartment has no active apartment admin (such as an apartment
      for delivery and service people), the building admins who opted in.
    """
    if not user_ids:
        return []
    with get_db() as db:
        guests = (
            db.query(User)
            .filter(
                User.id.in_(user_ids),
                User.role == "guest",
                User.apartment_id.isnot(None),
            )
            .all()
        )
        watchers = []
        for guest in guests:
            watcher_ids = [
                user.id
                for user in db.query(User)
                .filter(
                    User.apartment_id == guest.apartment_id,
                    User.role.in_(GUEST_WATCHER_ROLES),
                    User.is_active.is_(True),
                    User.notify_guest_access.is_(True),
                )
                .all()
            ]
            if not _apartment_has_active_admin(db, guest.apartment_id):
                watcher_ids += [
                    user.id
                    for user in db.query(User)
                    .filter(
                        User.role == "admin",
                        User.is_active.is_(True),
                        User.notify_unmanaged_guest_access.is_(True),
                    )
                    .all()
                ]
            watcher_ids = list(dict.fromkeys(watcher_ids))
            if watcher_ids:
                watchers.append(
                    {
                        "guest_id": guest.id,
                        "guest_name": guest.name or "Your guest",
                        "watcher_ids": watcher_ids,
                    }
                )
        return watchers


def get_users_notified_of_own_access(user_ids):
    """Those among user_ids who want a notification when they open the door."""
    if not user_ids:
        return []
    with get_db() as db:
        wanted = {
            user.id
            for user in db.query(User)
            .filter(User.id.in_(user_ids), User.notify_own_access.is_(True))
            .all()
        }
    return [user_id for user_id in user_ids if user_id in wanted]


def get_notification_preferences(user_id):
    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return None
        return {
            "own_access": bool(user.notify_own_access),
            "guest_access": bool(user.notify_guest_access),
            "guest_access_available": user.role in GUEST_WATCHER_ROLES,
            "unmanaged_guest_access": bool(user.notify_unmanaged_guest_access),
            "unmanaged_guest_access_available": user.role == "admin",
        }


def set_notification_preferences(
    user_id, guest_access=None, unmanaged_guest_access=None, own_access=None
):
    with get_db() as db:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return None
        if guest_access is not None:
            user.notify_guest_access = guest_access
        if unmanaged_guest_access is not None:
            user.notify_unmanaged_guest_access = unmanaged_guest_access
        if own_access is not None:
            user.notify_own_access = own_access
        db.commit()
    return get_notification_preferences(user_id)
