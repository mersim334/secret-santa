"""
Bootstrap jednog administratora pri startu servera:

- Podrazumijevani nalog se kreira ako ne postoji: email i lozinka su u konstantama ispod
  (za lokalni razvoj; u produkciji postavi ADMIN_EMAIL i ADMIN_PASSWORD u okruženju).
- U bazi tačno jedan korisnik ima is_admin=True (svi ostali False).

Promjeni DEFAULT_* ili koristi varijable okruženja prije produkcije.
"""

import logging
import os
from datetime import date

from sqlalchemy import func
from sqlalchemy.orm import Session

import backend.auth as auth_service
from backend.models import User

logger = logging.getLogger(__name__)

# Podrazumijevani pristup (lokalno) — promijeni u produkciji ili koristi env.
DEFAULT_ADMIN_EMAIL = "admin@secretsanta.local"
DEFAULT_ADMIN_PASSWORD = "S4nta.Admin.2026!"


def ensure_bootstrap_admin(db: Session) -> None:
    if os.getenv("DISABLE_AUTO_ADMIN", "").lower() in ("1", "true", "yes"):
        logger.info("DISABLE_AUTO_ADMIN je uključen — bootstrap admina se preskače.")
        return

    email_display = (os.getenv("ADMIN_EMAIL") or DEFAULT_ADMIN_EMAIL).strip()
    if not email_display:
        email_display = DEFAULT_ADMIN_EMAIL

    admin_user = (
        db.query(User)
        .filter(func.lower(User.email) == email_display.lower())
        .first()
    )

    if not admin_user:
        password = os.getenv("ADMIN_PASSWORD", DEFAULT_ADMIN_PASSWORD)
        admin_user = User(
            first_name="Admin",
            last_name="SecretSanta",
            email=email_display,
            password_hash=auth_service.hash_password(password),
            date_of_birth=date(1990, 1, 1),
            is_admin=False,
        )
        db.add(admin_user)
        db.flush()
        logger.info(
            "Kreiran admin nalog: %s (lozinka: env ADMIN_PASSWORD ili podrazumijevana u kodu).",
            email_display,
        )

    others = 0
    for u in db.query(User).all():
        if u.id == admin_user.id:
            u.is_admin = True
        else:
            if u.is_admin:
                others += 1
            u.is_admin = False

    db.commit()
    logger.info(
        "Jedan admin: id=%s email=%s (uklonjeno admin pravo sa %s drugih naloga).",
        admin_user.id,
        admin_user.email,
        others,
    )
