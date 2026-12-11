"""Topic-related routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.posts import VALID_TOPICS, build_post_response, get_most_active_post
from app.models.user import User
from app.schemas.post import MostActivePostResponse

router = APIRouter(prefix="/topics", tags=["topics"])


@router.get("/{topic}/most-active", response_model=MostActivePostResponse)
def get_most_active_post_endpoint(
    topic: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MostActivePostResponse:
    if topic not in VALID_TOPICS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid topic. Must be one of: {', '.join(sorted(VALID_TOPICS))}",
        )

    post = get_most_active_post(db, topic)
    if post is None:
        return MostActivePostResponse(posts=[])
    return MostActivePostResponse(posts=[build_post_response(post, db)])
