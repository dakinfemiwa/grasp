"""Clerk session-token verification and the current-user dependency.

Identity always comes from a verified token's `sub` claim; endpoints never accept a user id
from the client.
"""

from collections.abc import Callable
from functools import lru_cache
from typing import Any

import logging
from datetime import timedelta

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.agreement import AGREEMENT_VERSION
from app.core.config import get_settings
from app.core.identity import identity_hash
from app.db.base import aware, utcnow
from app.db.session import get_db
from app.models import DeletedIdentity, User

KeyResolver = Callable[[str], Any]
log = logging.getLogger("grasp.auth")


def _log_rejection(token: str, issuer: str, authorized_parties: list[str], reason: str) -> None:
    """Say WHY a token was refused, using only non-secret claims (never the token itself)."""
    try:
        claims = jwt.decode(token, options={"verify_signature": False})
        got = {"iss": claims.get("iss"), "azp": claims.get("azp")}
    except jwt.PyJWTError:
        got = "not a decodable JWT"
    log.warning("token rejected: %s. expected iss=%s azp in %s; token has %s", reason, issuer, authorized_parties, got)


class TokenVerifier:
    def __init__(self, issuer: str, authorized_parties: list[str], resolve_key: KeyResolver) -> None:
        self.issuer = issuer.rstrip("/")
        self.authorized_parties = authorized_parties
        self.resolve_key = resolve_key

    def verify(self, token: str) -> dict[str, Any]:
        try:
            claims = jwt.decode(
                token,
                self.resolve_key(token),
                algorithms=["RS256"],
                issuer=self.issuer,
                leeway=30,
                options={"require": ["exp", "iat", "sub", "iss"]},
            )
        except jwt.PyJWTError as exc:
            _log_rejection(token, self.issuer, self.authorized_parties, type(exc).__name__)
            raise _unauthenticated("Invalid or expired session token.") from exc
        # Clerk sets `azp` to the origin that requested the token; reject tokens minted for other sites.
        azp = claims.get("azp")
        if azp is not None and azp not in self.authorized_parties:
            _log_rejection(token, self.issuer, self.authorized_parties, "unrecognised azp")
            raise _unauthenticated("Token was issued for an unrecognised origin.")
        return claims


def _unauthenticated(message: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=message,
        headers={"WWW-Authenticate": "Bearer"},
    )


@lru_cache
def get_token_verifier() -> TokenVerifier:
    settings = get_settings()
    if not settings.clerk_issuer:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Authentication is not configured.")
    jwks = jwt.PyJWKClient(f"{settings.clerk_issuer.rstrip('/')}/.well-known/jwks.json", cache_keys=True)
    return TokenVerifier(
        issuer=settings.clerk_issuer,
        authorized_parties=settings.cors_origins,
        resolve_key=lambda token: jwks.get_signing_key_from_jwt(token).key,
    )


bearer_scheme = HTTPBearer(auto_error=False)


def get_identity(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    verifier: TokenVerifier = Depends(get_token_verifier),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise _unauthenticated("Missing bearer token.")
    claims = verifier.verify(credentials.credentials)
    external_id: str = claims["sub"]

    user = db.scalar(select(User).where(User.external_auth_id == external_id))
    if user is not None:
        now = utcnow()
        if user.last_active_at is None or now - aware(user.last_active_at) > timedelta(days=1):
            user.last_active_at = now
            db.commit()
        return user
    deleted = db.get(DeletedIdentity, identity_hash(external_id))
    if deleted is not None and utcnow() - aware(deleted.deleted_at) < timedelta(days=1):
        raise _unauthenticated("This account has been deleted.")

    # First request from this identity: create the profile. Concurrent first requests can race,
    # so fall back to re-reading on a unique-constraint violation.
    user = User(external_auth_id=external_id)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        user = db.scalar(select(User).where(User.external_auth_id == external_id))
        if user is None:
            raise
    db.refresh(user)
    return user


class AgreementRequired(HTTPException):
    code = "AGREEMENT_REQUIRED"

    def __init__(self) -> None:
        super().__init__(403, "Agree to the Terms and privacy notice to use Grasp.")


def has_agreed(user: User) -> bool:
    return user.agreement_version == AGREEMENT_VERSION and user.age_confirmed_at is not None


def get_current_user(user: User = Depends(get_identity)) -> User:
    """A signed-in user who may use the service. Only the agreement routes use `get_identity`."""
    if not has_agreed(user):
        raise AgreementRequired()
    return user
