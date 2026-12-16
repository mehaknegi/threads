from fastapi import APIRouter, Depends, Header, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from ..database import get_db
from ..services import events

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("/latest")
def latest(db: Session = Depends(get_db)):
    """The client reads this BEFORE loading the thread, so nothing falls in the gap."""
    return {"id": events.latest_id(db)}


@router.get("/stream")
async def stream(last_event_id: int | None = Query(None),
                 last_event_id_header: str | None = Header(None, alias="Last-Event-ID")):
    """First connect: ?last_event_id=N. Browser auto-reconnects send the header."""
    start = int(last_event_id_header) if (last_event_id_header or "").isdigit() \
        else (last_event_id or 0)
    return StreamingResponse(
        events.event_stream(start), media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
