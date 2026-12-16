import asyncio
import json

from app.services.events import event_stream
from conftest import MOD, post


def collect(last_id):
    async def run():
        chunks = [chunk async for chunk in event_stream(last_id, follow=False)]
        return [c for c in chunks if not c.startswith(":")]  # drop the "connected" greeting
    return asyncio.run(run())


def ids(chunks):
    return [int(c.split("\n")[0][4:]) for c in chunks if c.startswith("id:")]


def test_events_are_numbered_and_replayed_after_reconnect(client, checker):
    post(client, "one")
    post(client, "two")
    post(client, "three")
    everything = collect(0)
    assert ids(everything) == [1, 2, 3]
    # a viewer who last saw event 1 gets exactly events 2 and 3
    assert ids(collect(1)) == [2, 3]
    assert ids(collect(3)) == []


def test_flagged_comment_text_is_never_broadcast(client, checker):
    checker.mode = "flag"
    post(client, "nasty secret text")
    stream = "".join(collect(0))
    assert "nasty" not in stream and "queue_changed" in stream


def test_removal_and_hide_events(client, checker):
    cid = post(client, "hello").json()["id"]
    client.post(f"/api/moderation/{cid}/remove", headers=MOD)
    types = [c.split("\n")[1] for c in collect(0)]
    assert "event: comment_created" in types and "event: comment_removed" in types


def test_unknown_future_id_triggers_reset(client, checker):
    chunks = collect(999)
    assert chunks[0].startswith("event: reset")


def test_latest_endpoint(client, checker):
    post(client, "x")
    assert client.get("/api/events/latest").json() == {"id": 1}
