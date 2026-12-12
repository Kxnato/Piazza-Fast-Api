"""Post/comment/reaction/ranking API integration tests (TC01-TC20 and edge cases)."""

from datetime import datetime, timezone

from freezegun import freeze_time

from tests.conftest import login_user, make_user


def register_and_login(client, email: str, password: str = "password123"):
    make_user(client, email, password)
    return login_user(client, email, password)


def create_post(client, headers, title, body, topics, expires_at):
    return client.post(
        "/posts",
        json={"title": title, "body": body, "topics": topics, "expires_at": expires_at},
        headers=headers,
    )


def test_tc01_to_tc20_full_scenario(client):
    # TC01: Olga, Nick, Mary and Nestor register
    olga = register_and_login(client, "olga@example.com")
    nick = register_and_login(client, "nick@example.com")
    mary = register_and_login(client, "mary@example.com")
    nestor = register_and_login(client, "nestor@example.com")

    # TC02: login tokens already obtained (non-empty bearer tokens)
    assert olga["Authorization"].startswith("Bearer ")
    assert nick["Authorization"].startswith("Bearer ")
    assert mary["Authorization"].startswith("Bearer ")
    assert nestor["Authorization"].startswith("Bearer ")

    # Control time so TC20 can be evaluated while Tech posts remain live and
    # the Health post can expire for TC17/TC18.
    with freeze_time("2026-01-01 10:00:00+00:00") as frozen_time:
        # TC03: Olga's request without token is rejected
        r = client.post(
            "/posts",
            json={
                "title": "No token",
                "body": "Should fail",
                "topics": ["Tech"],
                "expires_at": "2026-01-01T11:00:00Z",
            },
        )
        assert r.status_code == 401

        # TC04: Olga creates a Tech post with expiry
        r = create_post(client, olga, "Olga Tech", "Post by Olga", ["Tech"], "2026-01-01T12:00:00Z")
        assert r.status_code == 201
        olga_post = r.json()

        # TC05: Nick creates another Tech post
        r = create_post(client, nick, "Nick Tech", "Post by Nick", ["Tech"], "2026-01-01T12:30:00Z")
        assert r.status_code == 201
        nick_post = r.json()

        # TC06: Mary creates another Tech post
        r = create_post(client, mary, "Mary Tech", "Post by Mary", ["Tech"], "2026-01-01T13:00:00Z")
        assert r.status_code == 201
        mary_post = r.json()

        # TC07: Tech browsing returns three posts with no initial reactions or comments
        r = client.get("/posts?topic=Tech", headers=olga)
        assert r.status_code == 200
        tech_posts = r.json()
        assert len(tech_posts) == 3
        ids = {p["id"] for p in tech_posts}
        assert {olga_post["id"], nick_post["id"], mary_post["id"]} == ids
        for p in tech_posts:
            assert p["reactions"] == {"likes": 0, "dislikes": 0}
            assert p["comments"] == []

        # TC08: Nick and Olga like Mary's post
        r = client.put(f"/posts/{mary_post['id']}/reaction", json={"value": "like"}, headers=nick)
        assert r.status_code == 200
        r = client.put(f"/posts/{mary_post['id']}/reaction", json={"value": "like"}, headers=olga)
        assert r.status_code == 200
        assert r.json()["likes"] == 2

        # TC09: Nestor likes Nick's post and dislikes Mary's post
        r = client.put(f"/posts/{nick_post['id']}/reaction", json={"value": "like"}, headers=nestor)
        assert r.status_code == 200
        r = client.put(f"/posts/{mary_post['id']}/reaction", json={"value": "dislike"}, headers=nestor)
        assert r.status_code == 200

        # TC10: Counts show Mary with two likes and one dislike, and Nick with one like
        r = client.get(f"/posts/{mary_post['id']}", headers=olga)
        assert r.status_code == 200
        mary_detail = r.json()
        assert mary_detail["reactions"]["likes"] == 2
        assert mary_detail["reactions"]["dislikes"] == 1

        r = client.get(f"/posts/{nick_post['id']}", headers=olga)
        assert r.status_code == 200
        nick_detail = r.json()
        assert nick_detail["reactions"]["likes"] == 1
        assert nick_detail["reactions"]["dislikes"] == 0

        # TC11: Mary's attempt to like her own post is rejected
        r = client.put(f"/posts/{mary_post['id']}/reaction", json={"value": "like"}, headers=mary)
        assert r.status_code == 403

        # TC12: Nick and Olga each add at least two comments to Mary's post
        comments_created = []
        for actor, bodies in [
            (nick, ["Nick comment 1", "Nick comment 2"]),
            (olga, ["Olga comment 1", "Olga comment 2"]),
        ]:
            for body in bodies:
                r = client.post(f"/posts/{mary_post['id']}/comments", json={"body": body}, headers=actor)
                assert r.status_code == 201
                comments_created.append(r.json())
        assert len(comments_created) == 4

        # TC13: Browsing returns the correct reaction counts and comments
        r = client.get("/posts?topic=Tech", headers=mary)
        assert r.status_code == 200
        tech_posts = {p["id"]: p for p in r.json()}
        mary_view = tech_posts[mary_post["id"]]
        assert mary_view["reactions"]["likes"] == 2
        assert mary_view["reactions"]["dislikes"] == 1
        assert len(mary_view["comments"]) == 4
        assert [c["body"] for c in mary_view["comments"]] == [
            "Nick comment 1",
            "Nick comment 2",
            "Olga comment 1",
            "Olga comment 2",
        ]

        # TC14: Nestor creates a Health post
        r = create_post(client, nestor, "Nestor Health", "Health post", ["Health"], "2026-01-01T10:30:00Z")
        assert r.status_code == 201
        health_post = r.json()

        # TC15: Health browsing returns the appropriate Health post
        r = client.get("/posts?topic=Health", headers=olga)
        assert r.status_code == 200
        health_posts = r.json()
        assert len(health_posts) == 1
        assert health_posts[0]["id"] == health_post["id"]
        assert health_posts[0]["topics"] == ["Health"]

        # TC16: Mary comments on Nestor's live Health post
        r = client.post(f"/posts/{health_post['id']}/comments", json={"body": "Mary on health"}, headers=mary)
        assert r.status_code == 201

        # Advance time past health expiry but keep Tech posts live (needed for TC20)
        frozen_time.move_to("2026-01-01 11:00:00+00:00")

        # TC17: Mary's attempted reaction after its expiry is rejected
        r = client.put(f"/posts/{health_post['id']}/reaction", json={"value": "like"}, headers=mary)
        assert r.status_code == 409

        # TC18: The expired Health post remains readable with its existing comment
        r = client.get(f"/posts/{health_post['id']}", headers=olga)
        assert r.status_code == 200
        expired_health = r.json()
        assert expired_health["status"] == "Expired"
        assert len(expired_health["comments"]) == 1
        assert expired_health["comments"][0]["body"] == "Mary on health"

        # TC19: Expired-post browsing for Sport returns an empty list when none exist
        r = client.get("/posts?topic=Sport&status=Expired", headers=olga)
        assert r.status_code == 200
        assert r.json() == []

        # TC20: Mary's post is the most-active Tech post while relevant Tech posts remain live
        r = client.get("/topics/Tech/most-active", headers=olga)
        assert r.status_code == 200
        body = r.json()
        assert "posts" in body
        assert len(body["posts"]) == 1
        assert body["posts"][0]["id"] == mary_post["id"]
        assert body["posts"][0]["status"] == "Live"
