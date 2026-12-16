"""Shapes of data going in and out of the API."""
from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class CommentCreate(BaseModel):
    text: str = Field(max_length=2000)
    parent_id: int | None = None
    author_name: str = Field(default="Anonymous", max_length=50)

    @field_validator("text", "author_name")
    @classmethod
    def strip_and_require(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("must not be empty")
        return v


class CommentOut(BaseModel):
    id: int
    parent_id: int | None
    author_name: str
    text: str
    status: str
    created_at: datetime
    reply_count: int
    is_own: bool


class CommentPage(BaseModel):
    items: list[CommentOut]
    next_cursor: int | None  # pass back as ?after= to get the next page


class QueueItem(BaseModel):
    id: int
    parent_id: int | None
    author_name: str
    text: str                 # moderators see the real text
    status: str
    check_status: str
    created_at: datetime
    reasons: list[str]


class QueueOut(BaseModel):
    items: list[QueueItem]
    unchecked_count: int      # visible comments the AI never managed to check
