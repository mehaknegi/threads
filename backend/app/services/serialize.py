from datetime import timezone

from ..models import Comment, Status
from ..schemas import CommentOut

DELETED_LABEL = "[deleted]"


def to_out(comment: Comment, reply_count: int, viewer_id: str) -> CommentOut:
    """Blank removed content HERE on the server, never rely on the frontend."""
    removed = comment.status == Status.REMOVED
    return CommentOut(
        id=comment.id,
        parent_id=comment.parent_id,
        author_name=DELETED_LABEL if removed else comment.author_name,
        text=DELETED_LABEL if removed else comment.text,
        status=comment.status,
        # SQLite drops the timezone; say it is UTC so browsers show the right time
        created_at=comment.created_at.replace(tzinfo=timezone.utc),
        reply_count=reply_count,
        is_own=comment.author_id == viewer_id,
    )
