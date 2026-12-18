from app.models import Comment
from app.seed import seed_demo_data
from conftest import ALICE, MOD, TestSession, listing


def test_seed_adds_each_edge_case_once(client):
    with TestSession() as db:
        assert seed_demo_data(db) is True
        assert seed_demo_data(db) is False          # second call does nothing
        assert db.query(Comment).count() == 5

    # a regular visitor sees: normal comment, removed placeholder; NOT the flagged one
    top = listing(client, ALICE)["items"]
    assert [c["author_name"] for c in top] == ["Aarav", "Rohan"]
    assert top[0]["reply_count"] == 1                # the normal comment has its reply
    assert top[1]["text"] == "[deleted]" and top[1]["reply_count"] == 1
    assert listing(client, ALICE, parent_id=top[1]["id"])["items"][0]["author_name"] == "Meera"

    # a moderator also sees the flagged comment in the thread and in the queue
    assert len(listing(client, MOD)["items"]) == 3
    queue = client.get("/api/moderation/queue", headers=MOD).json()
    assert [i["reasons"] for i in queue["items"]] == [["AI: looks like spam"]]


def test_seed_skips_a_database_that_already_has_comments(client):
    with TestSession() as db:
        db.add(Comment(author_id="x" * 8, author_name="Real", text="hi", status="visible"))
        db.commit()
        assert seed_demo_data(db) is False
        assert db.query(Comment).count() == 1
