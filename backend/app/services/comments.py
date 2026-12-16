"""Comment logic, kept out of the routes so it is easy to test and explain."""
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from ..models import CheckStatus, Comment, Status
from . import moderation
from .serialize import to_out


class ParentNotFound(Exception):
    pass


class ParentNotOpen(Exception):
    """Parent exists but cannot be replied to (hidden or removed)."""


def create_comment(db: Session, *, author_id: str, author_name: str,
                   text: str, parent_id: int | None) -> tuple[Comment, bool]:
    """Save as PENDING, then let the AI check decide. Returns (comment, needs_retry)."""
    if parent_id is not None:
        parent = db.get(Comment, parent_id)
        if parent is None:
            raise ParentNotFound()
        if parent.status != Status.VISIBLE:
            raise ParentNotOpen()

    comment = Comment(parent_id=parent_id, author_id=author_id, author_name=author_name,
                      text=text, status=Status.PENDING, check_status=CheckStatus.PENDING)
    db.add(comment)
    db.commit()
    db.refresh(comment)
    needs_retry = moderation.screen(db, comment)
    db.refresh(comment)
    return comment, needs_retry


def _visible_to(viewer_id: str, is_moderator: bool):
    """Which rows this viewer may see. One rule, reused by lists and counts."""
    if is_moderator:
        return Comment.status != Status.PENDING
    return or_(
        Comment.status.in_([Status.VISIBLE, Status.REMOVED]),
        # authors still see their own hidden / pending comments ("under review")
        (Comment.author_id == viewer_id)
        & Comment.status.in_([Status.HIDDEN, Status.PENDING]),
    )


def list_comments(db: Session, *, parent_id: int | None, after: int | None,
                  limit: int, viewer_id: str, is_moderator: bool):
    """Cursor paging: children of parent_id with id > after, oldest first.

    We fetch limit + 1 rows; the extra row tells us whether another page exists
    without running a second count query.
    """
    visible = _visible_to(viewer_id, is_moderator)
    query = select(Comment).where(visible)
    query = query.where(Comment.parent_id.is_(None) if parent_id is None
                        else Comment.parent_id == parent_id)
    if after is not None:
        query = query.where(Comment.id > after)
    rows = list(db.scalars(query.order_by(Comment.id).limit(limit + 1)))

    has_more = len(rows) > limit
    rows = rows[:limit]
    counts = _reply_counts(db, [c.id for c in rows], visible)
    items = [to_out(c, counts.get(c.id, 0), viewer_id) for c in rows]
    next_cursor = rows[-1].id if has_more else None
    return items, next_cursor


def _reply_counts(db: Session, ids: list[int], visible) -> dict[int, int]:
    """Replies per comment in ONE grouped query (avoids one query per comment)."""
    if not ids:
        return {}
    stmt = (select(Comment.parent_id, func.count())
            .where(Comment.parent_id.in_(ids), visible)
            .group_by(Comment.parent_id))
    return dict(db.execute(stmt).all())
