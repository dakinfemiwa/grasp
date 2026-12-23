from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from app.models.enums import UserRole


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: UserRole
    display_name: str | None
    created_at: datetime


LevelFocus = Literal["all", "gcse", "a_level"]


class SettingsOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    adaptive_enabled: bool
    adaptive_changed_at: datetime | None
    level_focus: LevelFocus


class SettingsIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Either or both may be sent; what is left out is unchanged.
    adaptive_enabled: bool | None = None
    level_focus: LevelFocus | None = None


class AgreementOut(BaseModel):
    required: bool
    age_required: bool
    version: str


class AgreementIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    date_of_birth: date | None = None  # checked, never stored
    accept_terms: Literal[True]
    privacy_read: Literal[True]


class DeleteAccountIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confirm: Literal["delete"]
