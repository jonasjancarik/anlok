"""Whether the activity log keeps who used the door, or only diagnostics.

The full log is off by default. While it is off, access events are stored
without the person, credential and apartment, and the reader's text log does
not name people either. Turning it on makes the building operator responsible
for handling that personal data under the GDPR.

Administrators can also keep a named log for single apartments, for example
the one that holds contractors' and service workers' accounts. An event is
then stored in full only when every person it names belongs to such an
apartment.
"""

import datetime
import threading
import time

from src.db import Apartment, ServerSetting, User, get_db
from src.logger import logger

FULL_ACTIVITY_LOG_KEY = "full_activity_log"
_CACHE_SECONDS = 5

_cache_lock = threading.Lock()
_cached_value = None
_cached_at = 0.0


def _read_setting():
    with get_db() as db:
        setting = (
            db.query(ServerSetting)
            .filter(ServerSetting.key == FULL_ACTIVITY_LOG_KEY)
            .first()
        )
        if not setting:
            return False, None
        return setting.value == "1", setting.updated_at


def is_full_activity_log_enabled():
    """Return True only when an administrator turned the full log on."""
    global _cached_value, _cached_at
    with _cache_lock:
        if _cached_value is not None and time.monotonic() - _cached_at < _CACHE_SECONDS:
            return _cached_value
    try:
        enabled, _ = _read_setting()
    except Exception as error:
        # Fail towards storing less personal data.
        logger.error("Could not read the activity log setting: %s", error)
        return False
    with _cache_lock:
        _cached_value = enabled
        _cached_at = time.monotonic()
    return enabled


def _clear_cache():
    global _cached_value, _cached_at
    with _cache_lock:
        _cached_value = None
        _cached_at = 0.0


def get_activity_log_settings():
    enabled, updated_at = _read_setting()
    return {
        "full_log_enabled": enabled,
        "updated_at": str(updated_at) if updated_at else None,
    }


def set_full_activity_log_enabled(enabled, updated_by_user_id=None):
    now = datetime.datetime.utcnow()
    with get_db() as db:
        setting = (
            db.query(ServerSetting)
            .filter(ServerSetting.key == FULL_ACTIVITY_LOG_KEY)
            .first()
        )
        if not setting:
            setting = ServerSetting(key=FULL_ACTIVITY_LOG_KEY)
            db.add(setting)
        setting.value = "1" if enabled else "0"
        setting.updated_at = now
        setting.updated_by_user_id = updated_by_user_id
        db.commit()
    _clear_cache()
    logger.warning(
        "Full activity log turned %s by user %s",
        "on" if enabled else "off",
        updated_by_user_id,
    )
    return get_activity_log_settings()


def apartments_with_full_log():
    """Return the ids of apartments whose log keeps names."""
    try:
        with get_db() as db:
            rows = (
                db.query(Apartment.id)
                .filter(Apartment.full_activity_log.is_(True))
                .all()
            )
    except Exception as error:
        logger.error("Could not read apartment log settings: %s", error)
        return set()
    return {row[0] for row in rows}


def is_event_fully_logged(apartment_id=None, user_ids=()):
    """Decide whether an access event may be stored with names.

    The building-wide full log covers every event. Otherwise the event's
    apartment and the apartment of every person it names must have the
    apartment log turned on; anything unknown keeps the event anonymous.
    """
    if is_full_activity_log_enabled():
        return True
    logged = apartments_with_full_log()
    if not logged:
        return False
    apartment_ids = set()
    if apartment_id is not None:
        apartment_ids.add(apartment_id)
    ids = {user_id for user_id in user_ids if user_id is not None}
    if ids:
        try:
            with get_db() as db:
                rows = db.query(User.id, User.apartment_id).filter(User.id.in_(ids)).all()
        except Exception as error:
            logger.error("Could not read users for the activity log: %s", error)
            return False
        if len(rows) != len(ids):
            return False
        apartment_ids.update(row[1] for row in rows)
    if not apartment_ids or None in apartment_ids:
        return False
    return apartment_ids <= logged


def set_apartment_full_log(apartment_id, enabled, updated_by_user_id=None):
    with get_db() as db:
        apartment = db.query(Apartment).filter(Apartment.id == apartment_id).first()
        if not apartment:
            return None
        apartment.full_activity_log = bool(enabled)
        db.commit()
        db.refresh(apartment)
    logger.warning(
        "Activity log with names turned %s for apartment %s by user %s",
        "on" if enabled else "off",
        apartment_id,
        updated_by_user_id,
    )
    return apartment


def user_for_log(user):
    """Describe a user in the text log without naming them unless allowed."""
    if user is None:
        return "unknown user"
    if is_full_activity_log_enabled():
        return f"user {user.id} ({user.name})"
    return "user"
