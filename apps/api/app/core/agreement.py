"""Agreement to the Terms, acknowledgement of the privacy notice, and the minimum age.

The age is self-declared: it stops an honest under-13, not a determined one. The date of birth is checked and
thrown away; only the fact and time of the check are kept.
"""

from datetime import date

# Bump when the Terms or privacy notice change in substance (apps/web/app/terms, apps/web/app/privacy):
# everyone is then asked again.
AGREEMENT_VERSION = "2026-12-draft"
MINIMUM_AGE = 13


def age_on(born: date, today: date) -> int:
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))
