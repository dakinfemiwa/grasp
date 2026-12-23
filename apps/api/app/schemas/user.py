from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import UserRole


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: UserRole
    display_name: str | None
    created_at: datetime


class SettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    adaptive_enabled: bool
    adaptive_changed_at: datetime | None


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    adaptive_enabled: bool
