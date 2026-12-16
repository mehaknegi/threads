from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import Viewer, get_viewer
from ..schemas import CommentCreate, CommentOut, CommentPage
from ..services import comments as service
from ..services import moderation
from ..services.rate_limit import comment_limiter
from ..services.serialize import to_out

router = APIRouter(prefix="/api/comments", tags=["comments"])


@router.post("", response_model=CommentOut, status_code=201)
def post_comment(body: CommentCreate, background: BackgroundTasks,
                 viewer: Viewer = Depends(get_viewer), db: Session = Depends(get_db)):
    wait = comment_limiter.try_acquire(viewer.user_id)
    if wait:
        raise HTTPException(429, f"You're posting too fast. Try again in {wait}s.",
                            headers={"Retry-After": str(wait)})
    try:
        comment, needs_retry = service.create_comment(
            db, author_id=viewer.user_id, author_name=body.author_name,
            text=body.text, parent_id=body.parent_id)
    except service.ParentNotFound:
        raise HTTPException(404, "Parent comment not found")
    except service.ParentNotOpen:
        raise HTTPException(409, "You can't reply to a hidden or removed comment")
    if needs_retry:
        background.add_task(moderation.retry_check, comment.id)
    return to_out(comment, 0, viewer.user_id)


@router.get("", response_model=CommentPage)
def get_comments(parent_id: int | None = None, after: int | None = None,
                 limit: int = Query(10, ge=1, le=50),
                 viewer: Viewer = Depends(get_viewer), db: Session = Depends(get_db)):
    """No parent_id -> top-level comments. With parent_id -> that comment's replies."""
    items, next_cursor = service.list_comments(
        db, parent_id=parent_id, after=after, limit=limit,
        viewer_id=viewer.user_id, is_moderator=viewer.is_moderator)
    return CommentPage(items=items, next_cursor=next_cursor)


@router.post("/{comment_id}/report", status_code=204)
def report(comment_id: int, viewer: Viewer = Depends(get_viewer),
           db: Session = Depends(get_db)):
    try:
        moderation.report_comment(db, comment_id, viewer.user_id)
    except moderation.NotFound:
        raise HTTPException(404, "Comment not found")
    except moderation.NotAllowed:
        raise HTTPException(409, "This comment can't be reported")
