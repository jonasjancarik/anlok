from fastapi import APIRouter, Depends, status

from ..dependencies import get_current_user
from ..models import ActivityLogSettingsResponse, ActivityLogSettingsUpdate, User
from ..permissions import Permission, require_any_permission, require_permission
import src.activity_log_settings as activity_log_settings

router = APIRouter(prefix="/settings/activity-log", tags=["activity-log"])


@router.get(
    "",
    status_code=status.HTTP_200_OK,
    response_model=ActivityLogSettingsResponse,
)
@require_any_permission(
    Permission.ACCESS_EVENTS_LIST_ALL,
    Permission.ACCESS_EVENTS_LIST_APARTMENT,
    Permission.ACCESS_EVENTS_VIEW_OWN,
)
def get_activity_log_settings(current_user: User = Depends(get_current_user)):
    return activity_log_settings.get_activity_log_settings()


@router.put(
    "",
    status_code=status.HTTP_200_OK,
    response_model=ActivityLogSettingsResponse,
)
@require_permission(Permission.ACTIVITY_LOG_CONFIGURE)
def update_activity_log_settings(
    update: ActivityLogSettingsUpdate,
    current_user: User = Depends(get_current_user),
):
    return activity_log_settings.set_full_activity_log_enabled(
        update.full_log_enabled, updated_by_user_id=current_user.id
    )
