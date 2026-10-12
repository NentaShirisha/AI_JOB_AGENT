"""Sign in with Google: verify the ID token from Google Identity Services, then find or create the user."""

import logging
import re

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction

from .models import GoogleAccount

logger = logging.getLogger(__name__)
User = get_user_model()


class GoogleSignInError(Exception):
    pass


def verify_credential(credential: str) -> dict:
    """Check the token's signature, expiry, issuer and audience with Google's public keys."""
    if not settings.GOOGLE_CLIENT_ID:
        raise GoogleSignInError("Google sign-in isn't set up yet.")
    try:
        from google.auth.transport import requests as google_requests
        from google.oauth2 import id_token

        claims = id_token.verify_oauth2_token(credential, google_requests.Request(), settings.GOOGLE_CLIENT_ID)
    except Exception as exc:  # invalid, expired or forged token, or Google unreachable
        logger.warning("Google token rejected: %s", exc)
        raise GoogleSignInError("We couldn't sign you in with Google. Please try again.") from exc
    if not claims.get("email") or not claims.get("email_verified"):
        raise GoogleSignInError("Your Google account needs a verified email address.")
    return claims


def verify_access_token(access_token: str) -> dict:
    """Verify an OAuth access token from our own "Sign in with Google" button.

    Google's tokeninfo confirms the token is live and was issued to *our* client ID
    (so a token obtained by another app can't be replayed here); userinfo gives the name.
    """
    if not settings.GOOGLE_CLIENT_ID:
        raise GoogleSignInError("Google sign-in isn't set up yet.")
    failed = GoogleSignInError("We couldn't sign you in with Google. Please try again.")
    try:
        import requests

        info = requests.get("https://oauth2.googleapis.com/tokeninfo", params={"access_token": access_token}, timeout=10)
        if info.status_code != 200:
            logger.warning("Google access token rejected: HTTP %s", info.status_code)
            raise failed
        token = info.json()
        if token.get("aud") != settings.GOOGLE_CLIENT_ID:
            logger.warning("Google access token issued to another client")
            raise failed
        profile = requests.get(
            "https://openidconnect.googleapis.com/v1/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=10,
        ).json()
    except GoogleSignInError:
        raise
    except Exception as exc:  # network or parsing problems
        logger.warning("Google sign-in check failed: %s", exc)
        raise failed from exc

    sub = token.get("sub") or profile.get("sub")
    email = token.get("email") or profile.get("email")
    verified = str(token.get("email_verified", profile.get("email_verified", ""))).lower() == "true"
    if not sub or profile.get("sub", sub) != sub:
        raise failed
    if not email or not verified:
        raise GoogleSignInError("Your Google account needs a verified email address.")
    return {
        "sub": sub,
        "email": email,
        "email_verified": True,
        "given_name": profile.get("given_name", ""),
        "family_name": profile.get("family_name", ""),
    }


def _unique_username(email: str) -> str:
    base = re.sub(r"[^a-zA-Z0-9_.-]", "", email.split("@")[0])[:30] or "user"
    candidate, suffix = base, 1
    while User.objects.filter(username__iexact=candidate).exists():
        suffix += 1
        candidate = f"{base[:26]}{suffix}"
    return candidate


@transaction.atomic
def user_from_google(claims: dict) -> tuple[User, bool]:
    """Return (user, created). Same Google account -> same user; same verified email -> link."""
    sub, email = claims["sub"], claims["email"].lower()

    link = GoogleAccount.objects.select_related("user").filter(sub=sub).first()
    if link:
        if link.email != email:
            link.email = email
            link.save(update_fields=["email"])
        return link.user, False

    user = User.objects.filter(email__iexact=email).order_by("id").first()
    created = user is None
    if created:
        user = User(
            username=_unique_username(email),
            email=email,
            first_name=(claims.get("given_name") or "")[:150],
            last_name=(claims.get("family_name") or "")[:150],
        )
        user.set_unusable_password()  # signs in with Google only (until a password is set)
        user.save()
    GoogleAccount.objects.create(user=user, sub=sub, email=email)
    return user, created
