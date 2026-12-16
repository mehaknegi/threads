from conftest import ALICE, BOB, MOD, listing, post


def queue(client):
    return client.get("/api/moderation/queue", headers=MOD).json()


def test_flagged_comment_is_hidden_and_queued_then_approved(client, checker):
    checker.mode = "flag"
    r = post(client, "buy now spam")
    assert r.json()["status"] == "hidden"                     # author sees "under review"
    assert listing(client, BOB)["items"] == []                # nobody else sees it
    q = queue(client)
    assert [i["id"] for i in q["items"]] == [r.json()["id"]]
    assert q["items"][0]["reasons"] == ["AI: test flag"]

    assert client.post(f"/api/moderation/{r.json()['id']}/approve", headers=MOD).status_code == 204
    assert listing(client, BOB)["items"][0]["text"] == "buy now spam"
    assert queue(client)["items"] == []


def test_flagged_comment_removed_becomes_placeholder(client, checker):
    checker.mode = "flag"
    cid = post(client, "abuse").json()["id"]
    client.post(f"/api/moderation/{cid}/remove", headers=MOD)
    item = listing(client, BOB)["items"][0]
    assert item["text"] == "[deleted]"
    assert client.post(f"/api/moderation/{cid}/approve", headers=MOD).status_code == 409


def test_user_report_keeps_comment_visible_and_queues_it(client, checker):
    cid = post(client, "meh").json()["id"]
    assert client.post(f"/api/comments/{cid}/report", headers=BOB).status_code == 204
    client.post(f"/api/comments/{cid}/report", headers=BOB)   # twice = same report
    assert len(listing(client, BOB)["items"]) == 1            # still visible
    item = queue(client)["items"][0]
    assert item["reasons"] == ["1 user report(s)"]
    # can't report your own comment
    assert client.post(f"/api/comments/{cid}/report", headers=ALICE).status_code == 409


def test_only_moderators_can_use_moderation_endpoints(client, checker):
    assert client.get("/api/moderation/queue", headers=ALICE).status_code == 403
    assert client.post("/api/moderation/1/remove", headers=ALICE).status_code == 403


def test_fail_open_then_retry_flags_and_hides(client, checker):
    checker.mode = "error"
    cid = post(client, "check is down").json()["id"]
    # retries also fail -> comment stays public, but lands in the queue for a human
    assert listing(client, BOB)["items"][0]["status"] == "visible"
    q = queue(client)
    assert q["unchecked_count"] == 1
    assert q["items"][0]["reasons"] == ["AI check unavailable"]

    # provider comes back and says "flag": the comment now disappears
    checker.mode = "flag"
    from app.services import moderation
    moderation.retry_check(cid)
    assert listing(client, BOB)["items"] == []
    assert queue(client)["items"][0]["reasons"] == ["AI: test flag"]


def test_retry_succeeds_clean_removes_from_queue(client, checker):
    checker.mode = "error"
    cid = post(client, "fine comment").json()["id"]
    assert len(queue(client)["items"]) == 1
    checker.mode = "clean"
    from app.services import moderation
    moderation.retry_check(cid)
    assert queue(client)["items"] == [] and queue(client)["unchecked_count"] == 0


def test_moderator_decision_beats_late_ai_retry(client, checker):
    checker.mode = "error"
    cid = post(client, "approved by human").json()["id"]
    client.post(f"/api/moderation/{cid}/approve", headers=MOD)
    checker.mode = "flag"
    from app.services import moderation
    moderation.retry_check(cid)
    assert listing(client, BOB)["items"][0]["status"] == "visible"
