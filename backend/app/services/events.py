"""Live updates over SSE.

The `events` table is the source of truth. The notifier is only a nudge that
says "something new was written, go look". Because every wake-up re-reads the
table by id, a nudge can never lose or duplicate an event, and a client that
reconnects with its last id gets exactly what it missed.
"""
import asyncio
import json

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from .. import database
from ..models import Event


class Notifier:
    def __init__(self):
        self._subs: set[asyncio.Event] = set()
        self._loop: asyncio.AbstractEventLoop | None = None

    def subscribe(self) -> asyncio.Event:
        self._loop = asyncio.get_running_loop()
        wake = asyncio.Event()
        self._subs.add(wake)
        return wake

    def unsubscribe(self, wake: asyncio.Event) -> None:
        self._subs.discard(wake)

    def notify(self) -> None:
        """Safe to call from request threads: hops onto the event loop."""
        if self._loop is None:
            return
        for wake in list(self._subs):
            self._loop.call_soon_threadsafe(wake.set)


notifier = Notifier()


def publish(db: Session, type: str, data: dict) -> None:
    """Add an event in the SAME transaction as the change it describes."""
    db.add(Event(type=type, payload=json.dumps(data)))


def commit_and_notify(db: Session) -> None:
    db.commit()
    notifier.notify()


def latest_id(db: Session) -> int:
    return db.scalar(select(func.max(Event.id))) or 0


def _fetch_after(last_id: int, limit: int = 200) -> tuple[int, list[tuple[int, str, str]]]:
    with database.SessionLocal() as db:
        rows = db.execute(select(Event.id, Event.type, Event.payload)
                          .where(Event.id > last_id).order_by(Event.id).limit(limit)).all()
        return latest_id(db), [tuple(r) for r in rows]


def _format(event_id: int | None, type: str, payload: str) -> str:
    head = f"id: {event_id}\n" if event_id is not None else ""
    return f"{head}event: {type}\ndata: {payload}\n\n"


async def event_stream(last_id: int, follow: bool = True, keepalive: float = 15.0):
    """Yields SSE text. First replays everything after last_id, then waits for more."""
    wake = notifier.subscribe()
    try:
        yield ": connected\n\n"  # flush headers now so the browser knows the stream is open
        while True:
            wake.clear()  # clear BEFORE reading so a nudge during the read is not lost
            latest, events = await run_in_threadpool(_fetch_after, last_id)
            if last_id > latest:  # client is "from the future" (e.g. database was reset)
                yield _format(None, "reset", "{}")
                last_id = latest
                continue
            for event_id, type, payload in events:
                yield _format(event_id, type, payload)
                last_id = event_id
            if events:
                continue  # there may be more than one batch
            if not follow:
                return
            try:
                await asyncio.wait_for(wake.wait(), keepalive)
            except asyncio.TimeoutError:
                yield ": keepalive\n\n"  # stops proxies closing an idle connection
    finally:
        notifier.unsubscribe(wake)
