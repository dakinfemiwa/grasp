"""The one thing the API asks of the sign-in provider: delete an account (Clerk Backend API)."""

import hashlib
import logging
import urllib.error
import urllib.request
from urllib.parse import quote

from fastapi import Depends

from app.core.config import Settings, get_settings

log = logging.getLogger("grasp.identity")


class IdentityUnavailable(RuntimeError):
    """The sign-in account could not be deleted, so nothing may be treated as deleted."""


def identity_hash(external_id: str) -> str:
    return hashlib.sha256(external_id.encode()).hexdigest()


class ClerkIdentityProvider:
    def __init__(self, secret_key: str | None) -> None:
        self._secret_key = secret_key

    def delete_user(self, external_id: str) -> None:
        if not self._secret_key:
            raise IdentityUnavailable("CLERK_SECRET_KEY is not set for the API.")
        request = urllib.request.Request(
            f"https://api.clerk.com/v1/users/{quote(external_id, safe='')}",
            method="DELETE",
            headers={"Authorization": f"Bearer {self._secret_key}", "User-Agent": "grasp-api"},
        )
        try:
            with urllib.request.urlopen(request, timeout=10):
                return
        except urllib.error.HTTPError as exc:
            if exc.code == 404:  # already gone: a retry after a partial failure
                return
            log.warning("sign-in provider refused a deletion with status %s", exc.code)
            raise IdentityUnavailable("The sign-in provider refused the deletion.") from None
        except OSError:
            raise IdentityUnavailable("The sign-in provider could not be reached.") from None


def get_identity_provider(settings: Settings = Depends(get_settings)) -> ClerkIdentityProvider:
    key = settings.clerk_secret_key
    return ClerkIdentityProvider(key.get_secret_value() if key else None)
