"""Topic-related routes."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.posts import VALID_TOPICS
from app.schemas.post import MostActivePostResponse

router = APIRouter(prefix="/topics", tags=["topics"])


@router.get("/{topic}/most-active", response_model=MostActivePostResponse)
def get_most_active_post_endpoint(
    topic: str,
    db: Session = Depends(get_db),
) -> MostActivePostResponse:
    """Return the most active live post in a topic (422 for unknown topics)."""
    # TODO: validate the topic, call core.posts.get_most_active_post, and map
    # the result through build_post_response.
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Most-active ranking is not implemented yet",
    )
