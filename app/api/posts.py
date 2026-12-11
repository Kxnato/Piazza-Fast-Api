"""Post, reaction, and comment routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentResponse
from app.schemas.post import PostCreate, PostResponse
from app.schemas.reaction import ReactionRequest, ReactionResponse

router = APIRouter(prefix="/posts", tags=["posts"])


def _not_implemented() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Post logic is not implemented yet",
    )


@router.post("", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
def create_post_endpoint(
    post_data: PostCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PostResponse:
    """Create a post (422 when ``expires_at`` is in the past)."""
    # TODO: call core.posts.create_post and build_post_response.
    raise _not_implemented()


@router.get("", response_model=List[PostResponse])
def browse_posts(
    topic: Optional[str] = Query(None, description="Filter by topic"),
    status: Optional[str] = Query(None, description="Filter by status: Live or Expired"),
    db: Session = Depends(get_db),
) -> List[PostResponse]:
    """List posts, optionally filtered by topic and/or status."""
    # TODO: validate filters (422) and map posts through build_post_response.
    raise _not_implemented()


@router.get("/{post_id}", response_model=PostResponse)
def get_post(post_id: int, db: Session = Depends(get_db)) -> PostResponse:
    """Return a single post (404 when it does not exist)."""
    # TODO: fetch the post and return build_post_response.
    raise _not_implemented()


@router.put("/{post_id}/reaction", response_model=ReactionResponse)
def react_to_post(
    post_id: int,
    reaction_data: ReactionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReactionResponse:
    """Like, dislike, switch, or repeat a reaction.

    403 when reacting to your own post, 409 when the post has expired.
    """
    # TODO: enforce the business rules and call core.posts.set_reaction.
    raise _not_implemented()


@router.post(
    "/{post_id}/comments",
    response_model=CommentResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_comment_endpoint(
    post_id: int,
    comment_data: CommentCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CommentResponse:
    """Comment on a live post (409 once it has expired)."""
    # TODO: call core.posts.add_comment and return CommentResponse.
    raise _not_implemented()
