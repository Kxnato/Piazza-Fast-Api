"""Authentication routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.auth import Token, UserLogin, UserPublic, UserRegister

router = APIRouter(prefix="/auth", tags=["authentication"])


def _not_implemented() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Authentication is not implemented yet",
    )


@router.post("/register", response_model=UserPublic, status_code=status.HTTP_201_CREATED)
def register(user_data: UserRegister, db: Session = Depends(get_db)) -> UserPublic:
    """Register a new user (409 when the email is already taken)."""
    # TODO: call create_user and return UserPublic.
    raise _not_implemented()


@router.post("/login", response_model=Token)
def login(credentials: UserLogin, db: Session = Depends(get_db)) -> Token:
    """Authenticate a user and return a Bearer access token."""
    # TODO: authenticate, create_access_token({"sub": user.id}), return Token.
    raise _not_implemented()


@router.get("/me", response_model=UserPublic)
def get_current_user_info(
    current_user: User = Depends(get_current_user),
) -> UserPublic:
    """Return the profile of the authenticated user."""
    # TODO: return UserPublic built from current_user.
    raise _not_implemented()
