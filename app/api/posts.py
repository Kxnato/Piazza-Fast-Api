"""Post, reaction, and comment routes."""

from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.posts import (
    add_comment,
    build_post_response,
    create_post,
    get_post_by_id,
    get_posts,
    set_reaction,
    VALID_TOPICS,
)
from app.models.user import User
from app.schemas.comment import CommentCreate, CommentResponse
from app.schemas.post import PostCreate, PostResponse
from app.schemas.reaction import ReactionRequest, ReactionResponse

router = APIRouter(prefix="/posts", tags=["posts"])


@router.post("", response_model=PostResponse, status_code=status.HTTP_201_CREATED)
def create_post_endpoint(
    post_data: PostCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PostResponse:
    post = create_post(db, post_data, current_user)
    return build_post_response(post, db)


@router.get("", response_model=List[PostResponse])
def browse_posts(
    topic: Optional[str] = Query(None, description="Filter by topic"),
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status: Live or Expired"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[PostResponse]:
    if topic is not None and topic not in VALID_TOPICS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid topic. Must be one of: {', '.join(sorted(VALID_TOPICS))}",
        )
    if status_filter is not None and status_filter not in {"Live", "Expired"}:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid status. Must be 'Live' or 'Expired'",
        )

    posts = get_posts(db, topic_filter=topic, status_filter=status_filter)
    return [build_post_response(p, db) for p in posts]


@router.get("/{post_id}", response_model=PostResponse)
def get_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PostResponse:
    post = get_post_by_id(db, post_id)
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    return build_post_response(post, db)


@router.put("/{post_id}/reaction", response_model=ReactionResponse)
def react_to_post(
    post_id: int,
    reaction_data: ReactionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReactionResponse:
    result = set_reaction(db, post_id, current_user.id, reaction_data)
    return ReactionResponse(**result)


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
    comment = add_comment(db, post_id, current_user.id, comment_data)
    return CommentResponse(
        id=comment.id,
        author_id=comment.author_id,
        author_email=comment.author.email if comment.author else "",
        body=comment.body,
        created_at=comment.created_at.isoformat() if hasattr(comment.created_at, "isoformat") else str(comment.created_at),
    )
