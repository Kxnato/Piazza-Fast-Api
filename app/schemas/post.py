"""Request/response schemas for posts and topic endpoints."""

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from app.schemas.comment import CommentResponse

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
        cleaned = []
        for topic in v:
            if topic not in VALID_TOPICS:
                raise ValueError(f"invalid topic: {topic}")
            if topic not in cleaned:
                cleaned.append(topic)
        return cleaned

    @field_validator("expires_at")
    @classmethod
    def validate_expires_at(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            raise ValueError("expires_at must have timezone information")
        return v


class ReactionCount(BaseModel):
    likes: int = 0
    dislikes: int = 0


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
