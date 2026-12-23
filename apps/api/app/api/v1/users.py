from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.auth import get_current_user
from app.core.ratelimit import limited
from app.db.session import get_db
from app.diagnosis.consent import set_adaptive
from app.models import User
from app.schemas.user import SettingsIn, SettingsOut, UserOut

router = APIRouter(tags=["users"])

_settings_user = limited("settings", lambda s: s.rate_limit_diagnosis_per_minute, 60)


@router.get("/me", response_model=UserOut)
def read_current_user(user: User = Depends(get_current_user)) -> User:
    return user


@router.get("/me/settings", response_model=SettingsOut)
def read_settings(user: User = Depends(get_current_user)) -> User:
    return user


@router.put("/me/settings", response_model=SettingsOut)
def update_settings(body: SettingsIn, db: Session = Depends(get_db), user: User = Depends(_settings_user)) -> User:
    """Turning adaptive tracking off deletes what was inferred. Marked work is kept."""
    return set_adaptive(db, user.id, body.adaptive_enabled)
