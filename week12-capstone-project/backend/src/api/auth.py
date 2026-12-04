"""Authentication, OAuth2, JWT refresh, and user directory endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
import jwt
from sqlalchemy import or_
from sqlalchemy.orm import Session

from api.deps import get_current_user
from models.base import get_db
from models.schemas import (
    AuthTokens,
    OAuthLoginRequest,
    TokenRefreshRequest,
    UserLogin,
    UserOut,
    UserRegister,
)
from models.user import User
from utils.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication"])


def _issue_tokens(user: User) -> AuthTokens:
    return AuthTokens(
        access_token=create_access_token(str(user.id), role=user.role),
        refresh_token=create_refresh_token(str(user.id), role=user.role),
        user=UserOut.model_validate(user),
    )


@router.post("/register", response_model=AuthTokens, status_code=status.HTTP_201_CREATED)
def register(payload: UserRegister, db: Session = Depends(get_db)) -> AuthTokens:
    """Register a new TaskFlow Pro user account."""
    existing = (
        db.query(User)
        .filter(or_(User.email == payload.email.lower(), User.username == payload.username))
        .first()
    )
    if existing is not None:
        raise HTTPException(status_code=409, detail="Email or username is already registered.")

    user = User(
        email=payload.email.lower(),
        username=payload.username,
        full_name=payload.full_name,
        hashed_password=hash_password(payload.password),
        role="member",
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _issue_tokens(user)


@router.post("/login", response_model=AuthTokens)
def login(payload: UserLogin, db: Session = Depends(get_db)) -> AuthTokens:
    """Authenticate with username or email and password."""
    identifier = payload.username_or_email.strip()
    user = (
        db.query(User)
        .filter(or_(User.email == identifier.lower(), User.username == identifier))
        .first()
    )
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )
    if not user.is_active:
        raise HTTPException(status_code=403, detail="User account is inactive.")
    return _issue_tokens(user)


@router.post("/oauth/{provider}", response_model=AuthTokens)
def oauth_login(
    provider: str, payload: OAuthLoginRequest, db: Session = Depends(get_db)
) -> AuthTokens:
    """Authenticate or provision an account via OAuth2 provider (GitHub/Google)."""
    if provider not in {"github", "google"}:
        raise HTTPException(status_code=400, detail="Unsupported OAuth provider.")

    email = payload.email.lower()
    user = db.query(User).filter(User.email == email).first()
    if user is None:
        base_username = email.split("@")[0].replace("+", "_")[:48]
        username = base_username
        suffix = 1
        while db.query(User).filter(User.username == username).first() is not None:
            username = f"{base_username}_{suffix}"
            suffix += 1
        user = User(
            email=email,
            username=username,
            full_name=payload.full_name,
            hashed_password="",
            role="member",
            oauth_provider=provider,
            oauth_subject=payload.oauth_subject or email,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return _issue_tokens(user)


@router.post("/refresh", response_model=AuthTokens)
def refresh_tokens(payload: TokenRefreshRequest, db: Session = Depends(get_db)) -> AuthTokens:
    """Exchange a valid refresh token for a fresh access/refresh token pair."""
    try:
        decoded = decode_token(payload.refresh_token, expected_type="refresh")
        user_id = int(decoded["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token.")

    user = db.query(User).filter(User.id == user_id, User.is_active.is_(True)).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found.")
    return _issue_tokens(user)


@router.get("/me", response_model=UserOut)
def read_me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return profile of the currently authenticated user."""
    return UserOut.model_validate(current_user)


@router.get("/users", response_model=List[UserOut])
def list_users(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> List[UserOut]:
    """Return active users for task assignment and @mention autocomplete."""
    users = db.query(User).filter(User.is_active.is_(True)).order_by(User.full_name.asc()).all()
    return [UserOut.model_validate(u) for u in users]

