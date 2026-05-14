import os
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models import User

SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def verify_password(plain_password: str, password_hash: str) -> bool:
    return pwd_context.verify(plain_password, password_hash)


def hash_password(plain_password: str) -> str:
    return pwd_context.hash(plain_password)


def create_access_token(subject: str, *, admin_session: bool = False) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(
        {"sub": subject, "exp": expire, "admin_session": admin_session},
        SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )


@dataclass(frozen=True)
class AuthContext:
    """Kontekst iz JWT-a: admin_session je True samo ako je prijava bila kao administrator."""

    user: User
    admin_session: bool


def get_auth(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> AuthContext:
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Neispravna autentikacija",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[JWT_ALGORITHM])
        sub = payload.get("sub")
        if sub is None:
            raise credentials_error
        admin_session = bool(payload.get("admin_session", False))
    except JWTError:
        raise credentials_error
    user = db.query(User).filter(User.email == sub).first()
    if user is None:
        raise credentials_error
    return AuthContext(user=user, admin_session=admin_session)


def get_current_user(auth: AuthContext = Depends(get_auth)) -> User:
    return auth.user


def require_admin(auth: AuthContext = Depends(get_auth)) -> User:
    if not auth.user.is_admin or not auth.admin_session:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Potrebna su administratorska prava",
        )
    return auth.user
