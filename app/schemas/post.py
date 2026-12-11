from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

VALID_TOPICS = {"Politics", "Health", "Sport", "Tech"}


class PostCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    body: str = Field(..., min_length=1)
    topics: List[str] = Field(..., min_length=1)
    expires_at: datetime

    @field_validator("title", "body")
    @classmethod
    def non_whitespace(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("must contain non-whitespace text")
        return v.strip()

    @field_validator("topics")
    @classmethod
    def validate_topics(cls, v: List[str]) -> List[str]:
        if not v:
            raise ValueError("at least one topic required")
        for topic in v:
            if topic not in VALID_TOPICS:
                raise ValueError(f"invalid topic: {topic}")
        return v

    @field_validator("expires_at")
    @classmethod
    def validate_expires_at(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("expires_at must have timezone information")
        return v


class PostTopicFilter(BaseModel):
    topic: Optional[str] = None
    status: Optional[str] = None

    @field_validator("topic")
    @classmethod
    def validate_topic(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_TOPICS:
            raise ValueError(f"invalid topic: {v}")
        return v

    @field_validator("status")
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in {"Live", "Expired"}:
            raise ValueError("status must be 'Live' or 'Expired'")
        return v


class ReactionCount(BaseModel):
    likes: int = 0
    dislikes: int = 0


class CommentResponse(BaseModel):
    id: int
    author_id: int
    author_email: str
    body: str
    created_at: str

    class Config:
        from_attributes = True


class PostResponse(BaseModel):
    id: int
    author_id: int
    author_email: str
    title: str
    body: str
    topics: List[str]
    created_at: str
    expires_at: str
    status: str
    reactions: ReactionCount
    comments: List[CommentResponse]

    class Config:
        from_attributes = True


class MostActivePostResponse(BaseModel):
    posts: List[PostResponse]