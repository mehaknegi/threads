from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_moderator
from ..schemas import QueueOut
from ..services import moderation

router = APIRouter(prefix="/api/moderation", tags=["moderation"],
                   dependencies=[Depends(require_moderator)])


@router.get("/queue", response_model=QueueOut)
def queue(db: Session = Depends(get_db)):
    return moderation.get_queue(db)


def _act(fn, db: Session, comment_id: int):
    try:
        fn(db, comment_id)
    except moderation.NotFound:
        raise HTTPException(404, "Comment not found")
    except moderation.NotAllowed:
        raise HTTPException(409, "This comment was already removed")


@router.post("/{comment_id}/approve", status_code=204)
def approve(comment_id: int, db: Session = Depends(get_db)):
    _act(moderation.approve, db, comment_id)


@router.post("/{comment_id}/remove", status_code=204)
def remove(comment_id: int, db: Session = Depends(get_db)):
    _act(moderation.remove, db, comment_id)
