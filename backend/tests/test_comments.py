from app.models import Comment, Status
from conftest import ALICE, BOB, MOD, TestSession, listing, post


def set_status(comment_id, status):
    with TestSession() as db:
        db.get(Comment, comment_id).status = status
        db.commit()


def test_post_and_reply_at_any_depth(client, checker):
    parent_id = None
    for depth in range(6):
        r = post(client, f"level {depth}", parent_id)
        assert r.status_code == 201
        parent_id = r.json()["id"]
    assert listing(client, parent_id=parent_id - 1)["items"][0]["text"] == "level 5"


def test_validation_rejects_blank_and_missing_parent(client, checker):
    assert post(client, "   ").status_code == 422
    assert post(client, "hi", parent_id=999).status_code == 404
    assert client.post("/api/comments", json={"text": "hi"}).status_code == 422


def test_cursor_paging_oldest_first_with_no_duplicates(client, checker):
    for i in range(5):
        post(client, f"c{i}")
    page1 = listing(client, limit=2)
    assert [c["text"] for c in page1["items"]] == ["c0", "c1"]
    post(client, "arrives while reading")
    page2 = listing(client, limit=2, after=page1["next_cursor"])
    assert [c["text"] for c in page2["items"]] == ["c2", "c3"]
    page3 = listing(client, limit=2, after=page2["next_cursor"])
    assert [c["text"] for c in page3["items"]] == ["c4", "arrives while reading"]
    assert page3["next_cursor"] is None


def test_reply_count(client, checker):
    top = post(client, "top").json()["id"]
    post(client, "r1", top)
    post(client, "r2", top)
    assert listing(client)["items"][0]["reply_count"] == 2


def test_removed_comment_is_placeholder_and_replies_stay(client, checker):
    top = post(client, "secret words").json()["id"]
    post(client, "a reply", top, headers=BOB)
    set_status(top, Status.REMOVED)
    shown = listing(client, BOB)["items"][0]
    assert shown["text"] == "[deleted]" and shown["author_name"] == "Anonymous"
    assert "secret" not in str(shown)
    assert listing(client, BOB, parent_id=top)["items"][0]["text"] == "a reply"
    assert post(client, "reply to removed", top).status_code == 409


def test_hidden_comment_visible_only_to_author_and_moderator(client, checker):
    cid = post(client, "borderline").json()["id"]
    set_status(cid, Status.HIDDEN)
    assert len(listing(client, ALICE)["items"]) == 1
    assert len(listing(client, BOB)["items"]) == 0
    assert len(listing(client, MOD)["items"]) == 1


def test_bad_role_rejected(client):
    assert client.get("/api/comments", headers={**ALICE, "X-Role": "admin"}).status_code == 400
