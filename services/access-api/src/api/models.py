from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from typing import Optional, List, Any, Dict, Literal
from datetime import date, time

# Include all the Pydantic models here
# (LoginRequest, LoginCodeAttempt, AuthResponse, RFIDCreate, RFIDResponse, etc.)


class LoginRequest(BaseModel):
    email: EmailStr
    return_to: Optional[str] = None


class LoginCodeAttempt(BaseModel):
    email: EmailStr
    login_code: str


class AuthResponse(BaseModel):
    access_token: str
    token_type: str
    user: dict


class RFIDCreate(BaseModel):
    uuid: str
    label: Optional[str] = None
    user_id: Optional[int] = None


class RFIDResponse(BaseModel):
    id: int
    label: Optional[str] = None
    created_at: str
    user_id: int
    user_email: Optional[EmailStr] = None
    last_four_digits: str


class PINCreate(BaseModel):
    pin: Optional[str] = None
    label: Optional[str] = None
    user_id: Optional[int] = None


class PINResponse(BaseModel):
    id: int
    label: Optional[str] = None
    created_at: str
    user_id: int
    user_email: Optional[EmailStr] = None
    pin: Optional[str] = None  # Only included for guest users when creating new PINs


class PINUpdate(BaseModel):
    pin: Optional[str] = None
    label: Optional[str] = None


class ApartmentCreate(BaseModel):
    number: str
    description: Optional[str] = None


class ApartmentResponse(BaseModel):
    id: int
    number: str
    description: Optional[str]
    full_activity_log: bool = False


class ApartmentUpdate(BaseModel):
    number: Optional[str] = None
    description: Optional[str] = None
    full_activity_log: Optional[bool] = None


class User(BaseModel):
    id: int
    name: str
    email: Optional[EmailStr] = None
    role: str
    apartment_id: int
    apartment: ApartmentResponse

    class Config:
        from_attributes = True  # This tells Pydantic to work with ORM models


class UserCreate(BaseModel):
    name: str
    email: Optional[EmailStr] = None
    role: str
    apartment: ApartmentCreate

    @field_validator("email", mode="before")
    @classmethod
    def empty_str_to_none(cls, v):
        if v == "":
            return None
        return v


class UserResponse(BaseModel):
    id: int
    name: str
    # Email is optional to support users without email access (e.g., PIN-only users)
    email: Optional[EmailStr] = None
    role: str
    apartment: Optional[ApartmentResponse] = None
    is_active: bool


class ApartmentNumberUpdate(BaseModel):
    number: str


class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    role: Optional[str] = None
    apartment: Optional[ApartmentNumberUpdate] = None
    is_active: Optional[bool] = None

    @field_validator("email", mode="before")
    @classmethod
    def empty_str_to_none(cls, v):
        if v == "":
            return None
        return v


class RecurringScheduleCreate(BaseModel):
    day_of_week: int = Field(ge=0, le=6)
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def end_time_must_be_after_start_time(self):
        if self.end_time <= self.start_time:
            raise ValueError("End time must be after start time")
        return self


class OneTimeAccessCreate(BaseModel):
    start_date: date
    end_date: date
    start_time: time
    end_time: time

    @model_validator(mode="after")
    def end_time_must_be_after_start_time(self):
        if self.end_time <= self.start_time:
            raise ValueError("End time must be after start time")
        return self


class RecurringScheduleResponse(BaseModel):
    id: int
    day_of_week: int
    start_time: str
    end_time: str


class OneTimeAccessResponse(BaseModel):
    id: int
    start_date: str
    end_date: str
    start_time: str
    end_time: str


class GuestSchedulesResponse(BaseModel):
    recurring_schedules: List[RecurringScheduleResponse]
    one_time_access: List[OneTimeAccessResponse]


APIKeyScope = Literal["full", "unlock"]


class APIKeyCreate(BaseModel):
    description: str
    user_id: Optional[int] = None
    # "unlock" keys can only call POST /doors/unlock. Use them for phone
    # shortcuts, widgets and home automation.
    scope: APIKeyScope = "full"


class APIKeyResponse(BaseModel):
    key_suffix: str
    description: str
    created_at: str
    is_active: bool
    user_id: int
    scope: APIKeyScope = "full"

    class Config:
        from_attributes = True


class APIKeyWithSecret(APIKeyResponse):
    api_key: str


class AccessEventResponse(BaseModel):
    id: int
    created_at: str
    method: str
    outcome: str
    user_id: Optional[int] = None
    user_name: Optional[str] = None
    user_email: Optional[EmailStr] = None
    actor_user_id: Optional[int] = None
    actor_user_name: Optional[str] = None
    credential_id: Optional[int] = None
    credential_label: Optional[str] = None
    apartment_id: Optional[int] = None
    apartment_number: Optional[str] = None
    reason: Optional[str] = None
    source: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)
    is_anonymized: bool = False


class ActivityLogSettingsResponse(BaseModel):
    full_log_enabled: bool
    updated_at: Optional[str] = None


class ActivityLogSettingsUpdate(BaseModel):
    full_log_enabled: bool


class NotificationPreferencesResponse(BaseModel):
    own_access: bool = False
    guest_access: bool
    guest_access_available: bool
    unmanaged_guest_access: bool = False
    unmanaged_guest_access_available: bool = False


class NotificationPreferencesUpdate(BaseModel):
    own_access: Optional[bool] = None
    guest_access: Optional[bool] = None
    unmanaged_guest_access: Optional[bool] = None


class NotificationDeviceRegister(BaseModel):
    push_token: str
    provider: str
    platform: Optional[str] = None
    environment: Optional[str] = None

    @field_validator("push_token")
    @classmethod
    def token_must_not_be_empty(cls, value):
        normalized = value.strip()
        if not normalized:
            raise ValueError("Push token is required")
        return normalized

    @field_validator("provider")
    @classmethod
    def provider_must_be_supported(cls, value):
        normalized = value.strip().lower()
        if normalized not in {"apns", "fcm"}:
            raise ValueError("Provider must be apns or fcm")
        return normalized

    @field_validator("platform")
    @classmethod
    def platform_must_be_supported(cls, value):
        if value is None:
            return value
        normalized = value.strip().lower()
        if normalized not in {"ios", "android"}:
            raise ValueError("Platform must be ios or android")
        return normalized

    @field_validator("environment")
    @classmethod
    def environment_must_be_supported(cls, value):
        if value is None:
            return value
        normalized = value.strip().lower()
        if normalized not in {"sandbox", "production"}:
            raise ValueError("Environment must be sandbox or production")
        return normalized


class NotificationDeviceResponse(BaseModel):
    id: int
    user_id: int
    push_token: str
    provider: str
    platform: Optional[str] = None
    environment: Optional[str] = None
    created_at: str
    updated_at: str
    last_registered_at: str
    is_active: bool


class NotificationTestResult(BaseModel):
    notification_device_id: int
    provider: str
    platform: Optional[str] = None
    environment: Optional[str] = None
    status: str
    provider_message_id: Optional[str] = None
    error: Optional[str] = None


class NotificationTestResponse(BaseModel):
    sent: bool
    results: List[NotificationTestResult]


class VerifyAuthResponse(BaseModel):
    status: str
    user: dict
