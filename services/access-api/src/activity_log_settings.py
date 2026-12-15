"""Whether the activity log keeps who used the door, or only diagnostics.

The full log is off by default. While it is off, access events are stored
without the person, credential and apartment, and the reader's text log does
not name people either. Turning it on makes the building operator responsible
for handling that personal data under the GDPR.
"""

import datetime
import threading
import time

from src.db import ServerSetting, get_db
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


def user_for_log(user):
    """Describe a user in the text log without naming them unless allowed."""
    if user is None:
        return "unknown user"
    if is_full_activity_log_enabled():
        return f"user {user.id} ({user.name})"
    return "user"
