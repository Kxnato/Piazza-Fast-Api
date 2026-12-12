"""Additional post API edge-case tests (beyond TC01-TC20)."""

from freezegun import freeze_time

from tests.conftest import register_and_login


def _create_post(client, headers, title="T", body="B", topics=None, expires_at="2026-01-01T12:00:00Z"):
    if topics is None:
        topics = ["Tech"]
    return client.post(
        "/posts",
        json={"title": title, "body": body, "topics": topics, "expires_at": expires_at},
        headers=headers,
    )


def test_post_creation_validation(client):
    h = register_and_login(client, "val@example.com")
    # missing title
    r = client.post("/posts", json={"body": "B", "topics": ["Tech"], "expires_at": "2099-01-01T00:00:00Z"}, headers=h)
    assert r.status_code == 422
    # empty/whitespace title
    r = _create_post(client, h, title="   ", expires_at="2099-01-01T00:00:00Z")
    assert r.status_code == 422
    # whitespace body
    r = _create_post(client, h, body="   ", expires_at="2099-01-01T00:00:00Z")
    assert r.status_code == 422
    # invalid topic
    r = _create_post(client, h, topics=["Unknown"], expires_at="2099-01-01T00:00:00Z")
    assert r.status_code == 422
    # no topics
    r = _create_post(client, h, topics=[], expires_at="2099-01-01T00:00:00Z")
    assert r.status_code == 422
    # naive datetime (no timezone)
    r = client.post(
        "/posts",
        json={"title": "T", "body": "B", "topics": ["Tech"], "expires_at": "2099-01-01T00:00:00"},
        headers=h,
    )
    assert r.status_code == 422
    # past expiry
    with freeze_time("2026-01-01 12:00:00+00:00"):
        r = _create_post(client, h, expires_at="2026-01-01T11:59:59Z")
        assert r.status_code == 422


def test_browse_filters_and_invalid_filters(client):
    h = register_and_login(client, "browse@example.com")
    with freeze_time("2026-01-01 10:00:00+00:00"):
        r1 = _create_post(client, h, title="Tech live", topics=["Tech"], expires_at="2026-01-01T12:00:00Z")
        r2 = _create_post(client, h, title="Health expired", topics=["Health"], expires_at="2026-01-01T10:30:00Z")
        r3 = _create_post(client, h, title="Multi", topics=["Tech", "Politics"], expires_at="2026-01-01T12:00:00Z")
        assert r1.status_code == r2.status_code == r3.status_code == 201
        id1, id2, id3 = r1.json()["id"], r2.json()["id"], r3.json()["id"]

    with freeze_time("2026-01-01 11:00:00+00:00"):
        # no filters -> all posts
        r = client.get("/posts", headers=h)
        assert r.status_code == 200
        assert len(r.json()) == 3

        # topic filter
        r = client.get("/posts?topic=Tech", headers=h)
        assert r.status_code == 200
        ids = {p["id"] for p in r.json()}
        assert id1 in ids and id3 in ids and id2 not in ids

        # multi-topic post appears in both topics
        r = client.get("/posts?topic=Politics", headers=h)
        assert r.status_code == 200
        ids = {p["id"] for p in r.json()}
        assert id3 in ids

        # status filter
        r = client.get("/posts?status=Expired", headers=h)
        assert r.status_code == 200
        ids = {p["id"] for p in r.json()}
        assert ids == {id2}

        # combined filter returns empty when no match
        r = client.get("/posts?topic=Sport&status=Live", headers=h)
        assert r.status_code == 200
        assert r.json() == []

    # invalid filters
    r = client.get("/posts?topic=BadTopic", headers=h)
    assert r.status_code == 422
    r = client.get("/posts?status=bad", headers=h)
    assert r.status_code == 422


def test_get_post_404(client):
    h = register_and_login(client, "missing@example.com")
    r = client.get("/posts/99999", headers=h)
    assert r.status_code == 404


def test_reaction_rules_and_edge_cases(client):
    author = register_and_login(client, "author-r@example.com")
    other = register_and_login(client, "other-r@example.com")

    with freeze_time("2026-01-01 10:00:00+00:00"):
        r = _create_post(client, author, expires_at="2026-01-01T11:00:00Z")
        assert r.status_code == 201
        post_id = r.json()["id"]

        # invalid reaction value
        r = client.put(f"/posts/{post_id}/reaction", json={"value": "upvote"}, headers=other)
        assert r.status_code == 422

        # like
        r = client.put(f"/posts/{post_id}/reaction", json={"value": "like"}, headers=other)
        assert r.status_code == 200
        assert r.json()["likes"] == 1 and r.json()["dislikes"] == 0

        # repeat same reaction (no-op)
        r = client.put(f"/posts/{post_id}/reaction", json={"value": "like"}, headers=other)
        assert r.status_code == 200
        assert r.json()["likes"] == 1 and r.json()["dislikes"] == 0

        # switch
        r = client.put(f"/posts/{post_id}/reaction", json={"value": "dislike"}, headers=other)
        assert r.status_code == 200
        assert r.json()["likes"] == 0 and r.json()["dislikes"] == 1

        # self-reaction forbidden
        r = client.put(f"/posts/{post_id}/reaction", json={"value": "like"}, headers=author)
        assert r.status_code == 403

        # missing post
        r = client.put("/posts/99999/reaction", json={"value": "like"}, headers=other)
        assert r.status_code == 404

    # expired post rejects new reaction and also repeat reaction
    with freeze_time("2026-01-01 11:00:00+00:00"):
        r = client.put(f"/posts/{post_id}/reaction", json={"value": "dislike"}, headers=other)
        assert r.status_code == 409  # repeat after expiry still blocked


def test_comment_rules(client):
    author = register_and_login(client, "author-c@example.com")
    other = register_and_login(client, "other-c@example.com")

    with freeze_time("2026-01-01 10:00:00+00:00"):
        r = _create_post(client, author, expires_at="2026-01-01T11:00:00Z")
        post_id = r.json()["id"]

        # empty/whitespace comment rejected
        r = client.post(f"/posts/{post_id}/comments", json={"body": "   "}, headers=other)
        assert r.status_code == 422

        # author can comment on own live post
        r = client.post(f"/posts/{post_id}/comments", json={"body": "author comment"}, headers=author)
        assert r.status_code == 201

        # multiple comments allowed
        r = client.post(f"/posts/{post_id}/comments", json={"body": "other comment 1"}, headers=other)
        assert r.status_code == 201
        r = client.post(f"/posts/{post_id}/comments", json={"body": "other comment 2"}, headers=other)
        assert r.status_code == 201

        # missing post
        r = client.post("/posts/99999/comments", json={"body": "x"}, headers=other)
        assert r.status_code == 404

    # expired post rejects comments
    with freeze_time("2026-01-01 11:00:00+00:00"):
        r = client.post(f"/posts/{post_id}/comments", json={"body": "too late"}, headers=other)
        assert r.status_code == 409


def test_most_active_empty_and_invalid_topic(client):
    h = register_and_login(client, "rank@example.com")
    # no live posts in topic
    r = client.get("/topics/Sport/most-active", headers=h)
    assert r.status_code == 200
    assert r.json() == {"posts": []}

    # invalid topic
    r = client.get("/topics/BadTopic/most-active", headers=h)
    assert r.status_code == 422


def test_expiry_boundary_api(client):
    h = register_and_login(client, "boundary@example.com")
    with freeze_time("2026-01-01 12:00:00+00:00") as frozen:
        r = _create_post(client, h, expires_at="2026-01-01T13:00:00Z")
        assert r.status_code == 201
        post_id = r.json()["id"]

        # before expiry
        r = client.get(f"/posts/{post_id}", headers=h)
        assert r.status_code == 200
        assert r.json()["status"] == "Live"

        # exactly at expiry -> expired
        frozen.move_to("2026-01-01 13:00:00+00:00")
        r = client.get(f"/posts/{post_id}", headers=h)
        assert r.status_code == 200
        assert r.json()["status"] == "Expired"

        # after expiry
        frozen.move_to("2026-01-01 13:00:01+00:00")
        r = client.get(f"/posts/{post_id}", headers=h)
        assert r.status_code == 200
        assert r.json()["status"] == "Expired"
