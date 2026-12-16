"""Data model. Every comment is one row; replies point at their parent."""
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from .database import Base


class Status:
    """Whether and how a comment is shown."""
    PENDING = "pending"   # saved, AI check not finished yet
    VISIBLE = "visible"
    HIDDEN = "hidden"     # flagged by AI, waiting for a moderator
    REMOVED = "removed"   # moderator removed it -> shown as "[deleted]"


class CheckStatus:
    """What the AI check said (kept separate from Status on purpose)."""
    PENDING = "pending"
    CLEAN = "clean"
    FLAGGED = "flagged"
    UNCHECKED = "unchecked"  # check timed out or failed (fail open)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    # NULL parent = top-level comment. Any depth works with this one column.
    parent_id: Mapped[int | None] = mapped_column(ForeignKey("comments.id"), nullable=True)
    author_id: Mapped[str] = mapped_column(String(64))    # random id from the browser
    author_name: Mapped[str] = mapped_column(String(50))
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(10), default=Status.PENDING)
    check_status: Mapped[str] = mapped_column(String(10), default=CheckStatus.PENDING)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    # Moderation: needs_review=True means "sits in the moderator queue".
    needs_review: Mapped[bool] = mapped_column(Boolean, default=False)
    flag_reason: Mapped[str | None] = mapped_column(String(200), nullable=True)
    # A moderator already approved it, so a late AI retry must not override them.
    reviewed: Mapped[bool] = mapped_column(Boolean, default=False)

    # Paging asks: "children of X with id > cursor, oldest first". This serves it.
    __table_args__ = (Index("ix_comments_parent_id_id", "parent_id", "id"),)


class Report(Base):
    """A user pressed "report" on a comment."""
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(primary_key=True)
    comment_id: Mapped[int] = mapped_column(ForeignKey("comments.id"), index=True)
    reporter_id: Mapped[str] = mapped_column(String(64))
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Event(Base):
    """Append-only log of everything viewers need to see live.

    The id only ever goes up, so "give me everything after 120" always means
    the same thing. That is what lets a reconnecting viewer catch up.
    """
    __tablename__ = "events"
    __table_args__ = {"sqlite_autoincrement": True}  # never reuse an id

    id: Mapped[int] = mapped_column(primary_key=True)
    type: Mapped[str] = mapped_column(String(30))
    payload: Mapped[str] = mapped_column(Text)  # JSON
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
