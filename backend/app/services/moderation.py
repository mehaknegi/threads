"""Everything after a comment is saved: AI check, reports, the review queue."""
import time
from datetime import timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from .. import database
from ..models import CheckStatus, Comment, Report, Status
from ..schemas import QueueItem, QueueOut
from . import ai_check
from .events import commit_and_notify, publish
from .serialize import to_out

CHECK_TIMEOUT = 3.0               # seconds we are willing to make a poster wait
RETRY_DELAYS = (2, 5, 10)         # background re-checks after a failed check
UNAVAILABLE = "AI check unavailable"


class NotFound(Exception):
    pass


class NotAllowed(Exception):
    pass


def _published(comment: Comment) -> dict:
    """What every viewer may see about a comment (no author id, no is_own)."""
    return to_out(comment, 0, viewer_id="").model_dump(mode="json")


# ---------- AI check -------------------------------------------------------

def screen(db: Session, comment: Comment) -> bool:
    """Check a brand-new (pending) comment. Returns True if a retry is needed."""
    try:
        result = ai_check.checker.check(comment.text, CHECK_TIMEOUT)
    except ai_check.CheckError:
        # FAIL OPEN: the site keeps working, we re-check in the background.
        comment.status, comment.check_status = Status.VISIBLE, CheckStatus.UNCHECKED
        publish(db, "comment_created", _published(comment))
        commit_and_notify(db)
        return True

    if result.flagged:  # never shown to anyone else: straight to the queue
        comment.status, comment.check_status = Status.HIDDEN, CheckStatus.FLAGGED
        comment.needs_review, comment.flag_reason = True, result.reason
        publish(db, "queue_changed", {})
    else:
        comment.status, comment.check_status = Status.VISIBLE, CheckStatus.CLEAN
        publish(db, "comment_created", _published(comment))
    commit_and_notify(db)
    return False


def retry_check(comment_id: int) -> None:
    """Background job for comments that went live without a check."""
    for delay in RETRY_DELAYS:
        time.sleep(delay)
        with database.SessionLocal() as db:
            comment = db.get(Comment, comment_id)
            if (comment is None or comment.reviewed or comment.status == Status.REMOVED
                    or comment.check_status != CheckStatus.UNCHECKED):
                return  # a moderator or an earlier retry already dealt with it
            try:
                result = ai_check.checker.check(comment.text, CHECK_TIMEOUT)
            except ai_check.CheckError:
                continue
            if result.flagged:
                comment.check_status = CheckStatus.FLAGGED
                comment.needs_review, comment.flag_reason = True, result.reason
                if comment.status == Status.VISIBLE:
                    comment.status = Status.HIDDEN
                    publish(db, "comment_hidden", {"id": comment.id})  # vanishes live
            else:
                comment.check_status = CheckStatus.CLEAN
                if comment.flag_reason == UNAVAILABLE:
                    comment.flag_reason = None
                    comment.needs_review = _open_reports(db, comment.id) > 0
            publish(db, "queue_changed", {})
            commit_and_notify(db)
            return

    # Every retry failed: don't let it slip by silently, send it to a human.
    with database.SessionLocal() as db:
        comment = db.get(Comment, comment_id)
        if comment and not comment.reviewed and comment.status == Status.VISIBLE \
                and comment.check_status == CheckStatus.UNCHECKED:
            comment.needs_review = True
            comment.flag_reason = comment.flag_reason or UNAVAILABLE
            publish(db, "queue_changed", {})
            commit_and_notify(db)


# ---------- reports --------------------------------------------------------

def _open_reports(db: Session, comment_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Report)
                     .where(Report.comment_id == comment_id, Report.resolved.is_(False))) or 0


def report_comment(db: Session, comment_id: int, reporter_id: str) -> None:
    comment = db.get(Comment, comment_id)
    if comment is None:
        raise NotFound()
    if comment.status != Status.VISIBLE or comment.author_id == reporter_id:
        raise NotAllowed()
    already = db.scalar(select(Report.id).where(
        Report.comment_id == comment_id, Report.reporter_id == reporter_id,
        Report.resolved.is_(False)))
    if already:
        return  # reporting twice does nothing
    db.add(Report(comment_id=comment_id, reporter_id=reporter_id))
    comment.needs_review = True  # reported comments stay VISIBLE until a human decides
    publish(db, "queue_changed", {})
    commit_and_notify(db)


# ---------- moderator actions ---------------------------------------------

def get_queue(db: Session) -> QueueOut:
    comments = list(db.scalars(
        select(Comment).where(Comment.needs_review.is_(True)).order_by(Comment.id)))
    counts = dict(db.execute(
        select(Report.comment_id, func.count()).where(
            Report.resolved.is_(False),
            Report.comment_id.in_([c.id for c in comments] or [0]))
        .group_by(Report.comment_id)).all())
    items = []
    for c in comments:
        reasons = []
        if c.flag_reason:
            reasons.append(c.flag_reason if c.flag_reason == UNAVAILABLE
                           else f"AI: {c.flag_reason}")
        if counts.get(c.id):
            reasons.append(f"{counts[c.id]} user report(s)")
        items.append(QueueItem(
            id=c.id, parent_id=c.parent_id, author_name=c.author_name, text=c.text,
            status=c.status, check_status=c.check_status,
            created_at=c.created_at.replace(tzinfo=timezone.utc), reasons=reasons))
    unchecked = db.scalar(select(func.count()).select_from(Comment).where(
        Comment.check_status == CheckStatus.UNCHECKED, Comment.status == Status.VISIBLE)) or 0
    return QueueOut(items=items, unchecked_count=unchecked)


def _load_for_review(db: Session, comment_id: int) -> Comment:
    comment = db.get(Comment, comment_id)
    if comment is None:
        raise NotFound()
    if comment.status == Status.REMOVED:
        raise NotAllowed()  # already decided
    return comment


def _close_case(db: Session, comment: Comment) -> None:
    db.execute(update(Report).where(Report.comment_id == comment.id,
                                    Report.resolved.is_(False)).values(resolved=True))
    comment.needs_review, comment.flag_reason = False, None
    publish(db, "queue_changed", {})


def approve(db: Session, comment_id: int) -> None:
    comment = _load_for_review(db, comment_id)
    comment.reviewed = True
    _close_case(db, comment)
    if comment.status == Status.HIDDEN:  # first time (or again) everyone may see it
        comment.status = Status.VISIBLE
        publish(db, "comment_created", _published(comment))
    commit_and_notify(db)


def remove(db: Session, comment_id: int) -> None:
    comment = _load_for_review(db, comment_id)
    comment.status = Status.REMOVED  # row stays, so replies keep their place
    comment.reviewed = True
    _close_case(db, comment)
    publish(db, "comment_removed", {"id": comment.id})
    commit_and_notify(db)
