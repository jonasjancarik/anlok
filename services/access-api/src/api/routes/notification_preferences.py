from fastapi import APIRouter, Depends, status

from ..dependencies import get_current_user
from ..exceptions import APIException
from ..models import (
    NotificationPreferencesResponse,
    NotificationPreferencesUpdate,
    User,
)
from ..permissions import Permission, require_permission
import src.access_event_store as access_event_store

router = APIRouter(prefix="/notification-preferences", tags=["notification-devices"])


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=NotificationPreferencesResponse,
)
@require_permission(Permission.NOTIFICATION_DEVICES_MANAGE_OWN)
def get_notification_preferences(current_user: User = Depends(get_current_user)):
    preferences = access_event_store.get_notification_preferences(current_user.id)
    if preferences is None:
        raise APIException(status_code=404, detail="User not found")
    return preferences


@router.put(
    "",
    status_code=status.HTTP_200_OK,
    response_model=NotificationPreferencesResponse,
)
@require_permission(Permission.NOTIFICATION_DEVICES_MANAGE_OWN)
def update_notification_preferences(
    update: NotificationPreferencesUpdate,
    current_user: User = Depends(get_current_user),
):
    if update.unmanaged_guest_access and current_user.role != "admin":
        raise APIException(
            status_code=403,
            detail="Only building admins can follow guests of apartments without an admin",
        )
    preferences = access_event_store.set_notification_preferences(
        current_user.id,
        guest_access=update.guest_access,
        unmanaged_guest_access=update.unmanaged_guest_access,
        own_access=update.own_access,
    )
    if preferences is None:
        raise APIException(status_code=404, detail="User not found")
    return preferences
