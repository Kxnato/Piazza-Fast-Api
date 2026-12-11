"""Business logic for posts, reactions, comments, and topic ranking.

Only the module surface is defined here. Implement the bodies during
Milestone 2/3; keep HTTP concerns (status codes, responses) in ``app/api``.
"""

from datetime import datetime
from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.comment import Comment
from app.models.post import Post
from app.models.user import User
from app.schemas.comment import CommentCreate
from app.schemas.post import PostCreate
from app.schemas.reaction import ReactionRequest

VALID_TOPICS = {"Politics", "Health", "Sport", "Tech"}


def parse_topics(topics_str: str) -> List[str]:
    """Split the comma-separated ``Post.topics`` column into a list."""
    raise NotImplementedError


def serialize_topics(topics: List[str]) -> str:
    """Join a list of topics into the comma-separated column format."""
    raise NotImplementedError


def get_post_status(post: Post, current_time: Optional[datetime] = None) -> str:
    """Return ``"Live"`` or ``"Expired"`` for the given post."""
    raise NotImplementedError


def create_post(db: Session, post_data: PostCreate, author: User) -> Post:
    """Create a post, rejecting an ``expires_at`` that is not in the future."""
    raise NotImplementedError


def get_post_by_id(db: Session, post_id: int) -> Optional[Post]:
    """Return a post by id, or None when it does not exist."""
    raise NotImplementedError


def get_posts(
    db: Session,
    topic_filter: Optional[str] = None,
    status_filter: Optional[str] = None,
    current_time: Optional[datetime] = None,
) -> List[Post]:
    """List posts, optionally filtered by topic and/or Live/Expired status."""
    raise NotImplementedError


def get_reaction_counts(db: Session, post_id: int) -> dict:
    """Return ``{"likes": int, "dislikes": int}`` for a post."""
    raise NotImplementedError


def get_user_reaction(db: Session, post_id: int, user_id: int) -> Optional[str]:
    """Return the user's reaction value (``like``/``dislike``) or None."""
    raise NotImplementedError


def set_reaction(
    db: Session,
    post_id: int,
    user_id: int,
    reaction_data: ReactionRequest,
) -> dict:
    """Create, switch, or repeat a reaction and return the new counts."""
    raise NotImplementedError


def add_comment(
    db: Session,
    post_id: int,
    user_id: int,
    comment_data: CommentCreate,
) -> Comment:
    """Add a comment to a live post."""
    raise NotImplementedError


def get_comments(db: Session, post_id: int) -> List[Comment]:
    """Return the comments for a post in chronological order."""
    raise NotImplementedError


def get_most_active_post(
    db: Session,
    topic: str,
    current_time: Optional[datetime] = None,
) -> Optional[Post]:
    """Return the live post in ``topic`` with the most reactions.

    Ranking: (likes + dislikes) DESC, then created_at DESC, then id ASC.
    """
    raise NotImplementedError


def build_post_response(
    post: Post,
    db: Session,
    current_time: Optional[datetime] = None,
) -> dict:
    """Assemble the API representation of a post (reactions + comments)."""
    raise NotImplementedError
