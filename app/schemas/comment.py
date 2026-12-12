from pydantic import BaseModel, Field, field_validator, ConfigDict


class CommentCreate(BaseModel):
    body: str = Field(..., min_length=1)

    @field_validator("body")
    @classmethod
    def non_whitespace(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("comment must contain non-whitespace text")
        return v.strip()


class CommentResponse(BaseModel):
    id: int
    author_id: int
    author_email: str
    body: str
    created_at: str

    model_config = ConfigDict(from_attributes=True)