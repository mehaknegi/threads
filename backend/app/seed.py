"""Starter comments for demos.

Runs once at server start, and ONLY if the database has no comments yet.
On hosts where the database is wiped on restart (like Render's free plan) the
demo content therefore comes back by itself; on a database that already has
comments it does nothing. Turn it off with SEED_DEMO=false.
"""
from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import CheckStatus, Comment, Status, utcnow


def seed_demo_data(db: Session) -> bool:
    """Returns True if it added the demo comments."""
    if db.scalar(select(func.count()).select_from(Comment)):
        return False

    now = utcnow()

    def add(minutes_ago: int, author: str, text: str, parent: Comment | None = None, **extra) -> Comment:
        comment = Comment(
            parent_id=parent.id if parent else None,
            author_id=f"demo-{author.lower()}",  # never matches a real browser id
            author_name=author,
            text=text,
            created_at=now - timedelta(minutes=minutes_ago),
            **extra,
        )
        db.add(comment)
        db.flush()  # gives it an id so replies can point at it
        return comment

    ok = dict(status=Status.VISIBLE, check_status=CheckStatus.CLEAN)

    # 1. A normal comment and 2. a reply to it
    welcome = add(50, "Aarav",
                  "Welcome! This is a demo discussion. Post a comment, reply to one, or "
                  "switch to Moderator with the 'Viewing as' menu.", **ok)
    add(45, "Priya",
        "Replies nest under the comment they answer, at any depth. Try replying to this one.",
        welcome, **ok)

    # 3. A removed comment (the name stays, the text is replaced) that still has a reply
    removed = add(40, "Rohan", "(original text, never shown to anyone)",
                  status=Status.REMOVED, check_status=CheckStatus.FLAGGED, reviewed=True)
    add(35, "Meera", "Replies stay in place even when the comment they answer is removed.",
        removed, **ok)

    # 4. A comment the AI flagged: hidden from regular users, waiting in the moderation queue
    add(30, "Visitor", "Click here for free money!!! http://example.com http://example.org",
        status=Status.HIDDEN, check_status=CheckStatus.FLAGGED,
        needs_review=True, flag_reason="looks like spam")

    db.commit()
    return True
