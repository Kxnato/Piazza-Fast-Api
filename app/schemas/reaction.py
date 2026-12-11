"""Request schemas for reactions."""

from typing import Optional

from pydantic import BaseModel, Field


class ReactionRequest(BaseModel):
    value: str = Field(..., pattern="^(like|dislike)$")


class ReactionResponse(BaseModel):
    likes: int
    dislikes: int
    user_reaction: Optional[str] = None
