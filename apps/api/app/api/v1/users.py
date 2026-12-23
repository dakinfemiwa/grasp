from fastapi import APIRouter, Depends, HTTPException
from fastapi.exceptions import RequestValidationError
from sqlalchemy.orm import Session

from app.core.agreement import AGREEMENT_VERSION, MINIMUM_AGE, age_on
from app.core.auth import get_current_user, get_identity, has_agreed
from app.core.identity import ClerkIdentityProvider, IdentityUnavailable, get_identity_provider
from app.core.ratelimit import limited
from app.db.base import utcnow
from app.db.session import get_db
from app.diagnosis.consent import set_adaptive
from app.models import User
from app.services.accounts import delete_account, export_account
from app.schemas.user import AgreementIn, AgreementOut, DeleteAccountIn, SettingsIn, SettingsOut, UserOut

router = APIRouter(tags=["users"])

_settings_user = limited("settings", lambda s: s.rate_limit_diagnosis_per_minute, 60)


@router.get("/me", response_model=UserOut)
def read_current_user(user: User = Depends(get_identity)) -> User:
    return user


@router.get("/me/settings", response_model=SettingsOut)
def read_settings(user: User = Depends(get_current_user)) -> User:
    return user


@router.put("/me/settings", response_model=SettingsOut)
def update_settings(body: SettingsIn, db: Session = Depends(get_db), user: User = Depends(_settings_user)) -> User:
    """Turning adaptive tracking off deletes what was inferred. Marked work is kept."""
    if body.level_focus is not None:
        user.level_focus = body.level_focus
        db.commit()
    if body.adaptive_enabled is not None:
        return set_adaptive(db, user.id, body.adaptive_enabled)
    return user


class UnderAge(HTTPException):
    code = "UNDER_AGE"

    def __init__(self) -> None:
        super().__init__(403, f"You need to be at least {MINIMUM_AGE} to use Grasp.")


def _agreement(user: User) -> AgreementOut:
    return AgreementOut(required=not has_agreed(user), age_required=user.age_confirmed_at is None, version=AGREEMENT_VERSION)


@router.get("/me/agreement", response_model=AgreementOut)
def read_agreement(user: User = Depends(get_identity)) -> AgreementOut:
    return _agreement(user)


@router.post("/me/agreement", response_model=AgreementOut)
def agree(body: AgreementIn, db: Session = Depends(get_db), user: User = Depends(get_identity)) -> AgreementOut:
    now = utcnow()
    if user.age_confirmed_at is None:
        born = body.date_of_birth
        if born is None or born > now.date() or born.year < 1900:
            raise RequestValidationError(
                [{"loc": ("body", "date_of_birth"), "msg": "Enter your date of birth.", "type": "value_error"}]
            )
        if age_on(born, now.date()) < MINIMUM_AGE:
            raise UnderAge()
        user.age_confirmed_at = now
    user.agreement_version, user.agreed_at = AGREEMENT_VERSION, now
    db.commit()
    return _agreement(user)


# Both use get_identity: someone who will not agree to new terms can still take their data and leave.
_rights_user = limited("rights", lambda s: s.rate_limit_diagnosis_per_minute, 60, user_of=get_identity)


@router.get("/me/export")
def export_my_data(db: Session = Depends(get_db), user: User = Depends(_rights_user)) -> dict:
    return export_account(db, user)


@router.delete("/me", status_code=204)
def delete_my_account(
    body: DeleteAccountIn,
    db: Session = Depends(get_db),
    user: User = Depends(_rights_user),
    identity: ClerkIdentityProvider = Depends(get_identity_provider),
) -> None:
    del body  # validated: the caller typed "delete"
    try:
        delete_account(db, user, identity)
    except IdentityUnavailable:
        db.rollback()
        raise HTTPException(503, "Your account could not be deleted just now. Nothing was removed; please try again.") from None

