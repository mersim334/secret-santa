from fastapi import APIRouter, Depends, Form, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from backend import auth as auth_service
from backend.auth import AuthContext, get_auth
from backend.database import get_db
from backend.models import User
from backend.schemas import Token, UserCreate, UserRead

router = APIRouter()


@router.get("/me", response_model=UserRead)
def read_me(auth: AuthContext = Depends(get_auth)):
    u = auth.user
    return UserRead(
        id=u.id,
        first_name=u.first_name,
        last_name=u.last_name,
        email=u.email,
        date_of_birth=u.date_of_birth,
        is_admin=u.is_admin and auth.admin_session,
        created_at=u.created_at,
    )


@router.post("/register", response_model=UserRead, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == payload.email).first():
        raise HTTPException(status_code=400, detail="Email je već registrovan")
    password_hash = auth_service.hash_password(payload.password)
    user = User(
        first_name=payload.first_name,
        last_name=payload.last_name,
        email=payload.email,
        password_hash=password_hash,
        date_of_birth=payload.date_of_birth,
        is_admin=False,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/login", response_model=Token)
def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    as_admin: bool = Form(False),
    db: Session = Depends(get_db),
):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not auth_service.verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Pogrešan email ili lozinka",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if as_admin and not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Nemate pravo prijave kao administrator",
        )
    admin_session = bool(as_admin and user.is_admin)
    token = auth_service.create_access_token(subject=user.email, admin_session=admin_session)
    return Token(access_token=token)
