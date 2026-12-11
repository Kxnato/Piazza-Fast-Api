"""Password hashing, JWT helpers, and user persistence.

The functions below are placeholders so the rest of the application can be
wired up. Implement them during Milestone 2 (auth & core logic).
"""

from datetime import timedelta
from typing import Optional

from sqlalchemy.orm import Session

from app.models.user import User


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Return True when ``plain_password`` matches ``hashed_password``."""
    # TODO: use passlib CryptContext to verify the password.
    raise NotImplementedError


def get_password_hash(password: str) -> str:
    """Hash a plaintext password for storage."""
    # TODO: use passlib CryptContext to hash the password.
    raise NotImplementedError


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """Create a signed JWT containing ``data`` and an expiry claim."""
    # TODO: add the exp claim and encode with python-jose.
    # Remember that python-jose >= 3.3 requires the "sub" claim to be a string.
    raise NotImplementedError


def decode_access_token(token: str) -> Optional[dict]:
    """Decode a JWT, returning None when it is invalid or expired."""
    # TODO: decode with python-jose and swallow JWTError.
    raise NotImplementedError


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    """Look up a user by email address."""
    # TODO: query the User table.
    raise NotImplementedError


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    """Look up a user by primary key."""
    # TODO: query the User table.
    raise NotImplementedError


def authenticate_user(db: Session, email: str, password: str) -> Optional[User]:
    """Return the user when the credentials are valid, otherwise None."""
    # TODO: combine get_user_by_email and verify_password.
    raise NotImplementedError


def create_user(db: Session, email: str, password: str) -> User:
    """Persist a new user with a hashed password."""
    # TODO: hash the password, insert the user, commit, and refresh.
    raise NotImplementedError
