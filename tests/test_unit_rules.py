"""Unit tests for application rules (expiry, reactions, ranking)."""

from datetime import datetime, timedelta, timezone

from app.core.posts import (
    add_comment,
    create_post,
    get_most_active_post,
    get_post_status,
    get_reaction_counts,
    set_reaction,
)
from app.models.post import Post
from app.models.user import User
from app.schemas.comment import CommentCreate
from app.schemas.post import PostCreate
from app.schemas.reaction import ReactionRequest


def _make_user(db, email: str) -> User:
    u = User(email=email, password_hash="hashed", created_at=datetime(2026, 1, 1, tzinfo=timezone.utc))
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


def _make_post(db, author: User, title: str, topics: str, created_at: datetime, expires_at: datetime) -> Post:
    p = Post(
        author_id=author.id,
        title=title,
        body="body",
        topics=topics,
        created_at=created_at,
        expires_at=expires_at,
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return p


def test_post_status_boundary(db):
    author = _make_user(db, "author@example.com")
    created = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    expires = datetime(2026, 1, 1, 13, 0, 0, tzinfo=timezone.utc)
    post = _make_post(db, author, "t", "Tech", created, expires)

    assert get_post_status(post, created) == "Live"
    assert get_post_status(post, expires - timedelta(seconds=1)) == "Live"
    assert get_post_status(post, expires) == "Expired"  # boundary: >= expiry
    assert get_post_status(post, expires + timedelta(seconds=1)) == "Expired"


def test_reaction_switch_and_repeat(db):
    author = _make_user(db, "author2@example.com")
    liker = _make_user(db, "liker@example.com")
    created = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    expires = datetime(2026, 1, 2, 12, 0, 0, tzinfo=timezone.utc)
    post = _make_post(db, author, "t", "Tech", created, expires)

    # like
    res = set_reaction(db, post.id, liker.id, ReactionRequest(value="like"), current_time=created)
    assert res["likes"] == 1 and res["dislikes"] == 0
    # repeat same reaction -> no-op
    res = set_reaction(db, post.id, liker.id, ReactionRequest(value="like"), current_time=created)
    assert res["likes"] == 1 and res["dislikes"] == 0
    # switch to dislike
    res = set_reaction(db, post.id, liker.id, ReactionRequest(value="dislike"), current_time=created)
    assert res["likes"] == 0 and res["dislikes"] == 1
    assert get_reaction_counts(db, post.id) == {"likes": 0, "dislikes": 1}


def test_most_active_ranking_tie_breakers(db):
    author = _make_user(db, "rank-author@example.com")
    u1 = _make_user(db, "u1@example.com")
    u2 = _make_user(db, "u2@example.com")
    now = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    later = datetime(2026, 1, 1, 12, 30, 0, tzinfo=timezone.utc)
    expires = datetime(2026, 1, 2, 12, 0, 0, tzinfo=timezone.utc)

    # same activity (1 like each). newer created_at should win (post2)
    post1 = _make_post(db, author, "p1", "Tech", now, expires)
    post2 = _make_post(db, author, "p2", "Tech", later, expires)
    set_reaction(db, post1.id, u1.id, ReactionRequest(value="like"), current_time=now)
    set_reaction(db, post2.id, u2.id, ReactionRequest(value="like"), current_time=now)

    winner = get_most_active_post(db, "Tech", current_time=now)
    assert winner is not None
    assert winner.id == post2.id

    # tie on activity and timestamp -> lowest id wins
    same_time = datetime(2026, 1, 1, 13, 0, 0, tzinfo=timezone.utc)
    p3 = _make_post(db, author, "p3", "Health", same_time, expires)
    p4 = _make_post(db, author, "p4", "Health", same_time, expires)
    set_reaction(db, p3.id, u1.id, ReactionRequest(value="like"), current_time=now)
    set_reaction(db, p4.id, u2.id, ReactionRequest(value="like"), current_time=now)
    winner2 = get_most_active_post(db, "Health", current_time=now)
    assert winner2 is not None
    assert winner2.id == min(p3.id, p4.id)
