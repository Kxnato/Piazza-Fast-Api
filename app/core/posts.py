"""Business logic for posts, reactions, comments, and topic ranking."""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.comment import Comment
from app.models.post import Post
from app.models.reaction import Reaction
from app.models.user import User
from app.schemas.comment import CommentCreate
from app.schemas.post import PostCreate
from app.schemas.reaction import ReactionRequest

VALID_TOPICS = {"Politics", "Health", "Sport", "Tech"}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _as_utc(dt: datetime) -> datetime:
    """Normalize a datetime to UTC. Naive datetimes are treated as UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def parse_topics(topics_str: str) -> List[str]:
    if not topics_str:
        return []
    return [t for t in (part.strip() for part in topics_str.split(",")) if t]


def serialize_topics(topics: List[str]) -> str:
    # Preserve order but remove duplicates
    seen = set()
    ordered = []
    for t in topics:
        if t not in seen:
            seen.add(t)
            ordered.append(t)
    return ",".join(ordered)


def get_post_status(post: Post, current_time: Optional[datetime] = None) -> str:
    now = _as_utc(current_time) if current_time else _utc_now()
    expires_at = _as_utc(post.expires_at)
    return "Expired" if now >= expires_at else "Live"


def _ensure_post_exists(post: Optional[Post]) -> Post:
    if post is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    return post


def _ensure_live(post: Post, current_time: Optional[datetime] = None) -> None:
    if get_post_status(post, current_time) == "Expired":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Post has expired and cannot be modified",
        )


def create_post(db: Session, post_data: PostCreate, author: User, current_time: Optional[datetime] = None) -> Post:
    now = _as_utc(current_time) if current_time else _utc_now()
    expires_at = _as_utc(post_data.expires_at)
    if expires_at <= now:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="expires_at must be in the future",
        )

    post = Post(
        author_id=author.id,
        title=post_data.title.strip(),
        body=post_data.body.strip(),
        topics=serialize_topics(post_data.topics),
        created_at=now,
        expires_at=expires_at,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


def get_post_by_id(db: Session, post_id: int) -> Optional[Post]:
    return db.query(Post).filter(Post.id == post_id).first()


def get_posts(
    db: Session,
    topic_filter: Optional[str] = None,
    status_filter: Optional[str] = None,
    current_time: Optional[datetime] = None,
) -> List[Post]:
    now = _as_utc(current_time) if current_time else _utc_now()
    query = db.query(Post)

    if topic_filter:
        # topics stored as comma-separated exact names
        like_pattern = f"%{topic_filter}%"
        query = query.filter(Post.topics.like(like_pattern))

    posts = query.order_by(Post.created_at.desc(), Post.id.asc()).all()

    # Exact topic match (avoid Tech matching "Techno" if that ever existed)
    if topic_filter:
        posts = [p for p in posts if topic_filter in parse_topics(p.topics)]

    if status_filter:
        posts = [p for p in posts if get_post_status(p, now) == status_filter]

    return posts


def get_reaction_counts(db: Session, post_id: int) -> dict:
    likes = db.query(Reaction).filter(Reaction.post_id == post_id, Reaction.value == "like").count()
    dislikes = db.query(Reaction).filter(Reaction.post_id == post_id, Reaction.value == "dislike").count()
    return {"likes": likes, "dislikes": dislikes}


def get_user_reaction(db: Session, post_id: int, user_id: int) -> Optional[str]:
    reaction = db.query(Reaction).filter(Reaction.post_id == post_id, Reaction.user_id == user_id).first()
    return reaction.value if reaction else None


def set_reaction(
    db: Session,
    post_id: int,
    user_id: int,
    reaction_data: ReactionRequest,
    current_time: Optional[datetime] = None,
) -> dict:
    post = _ensure_post_exists(get_post_by_id(db, post_id))
    _ensure_live(post, current_time)

    if post.author_id == user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Authors cannot react to their own posts",
        )

    existing = db.query(Reaction).filter(Reaction.post_id == post_id, Reaction.user_id == user_id).first()
    now = _as_utc(current_time) if current_time else _utc_now()

    if existing is None:
        reaction = Reaction(user_id=user_id, post_id=post_id, value=reaction_data.value, created_at=now)
        db.add(reaction)
        db.commit()
    elif existing.value != reaction_data.value:
        existing.value = reaction_data.value
        existing.created_at = now
        db.commit()
    # same reaction -> no-op (do not increase count)

    counts = get_reaction_counts(db, post_id)
    counts["user_reaction"] = get_user_reaction(db, post_id, user_id)
    return counts


def add_comment(
    db: Session,
    post_id: int,
    user_id: int,
    comment_data: CommentCreate,
    current_time: Optional[datetime] = None,
) -> Comment:
    post = _ensure_post_exists(get_post_by_id(db, post_id))
    _ensure_live(post, current_time)

    now = _as_utc(current_time) if current_time else _utc_now()
    comment = Comment(
        author_id=user_id,
        post_id=post_id,
        body=comment_data.body.strip(),
        created_at=now,
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)
    return comment


def get_comments(db: Session, post_id: int) -> List[Comment]:
    return (
        db.query(Comment)
        .filter(Comment.post_id == post_id)
        .order_by(Comment.created_at.asc(), Comment.id.asc())
        .all()
    )


def get_most_active_post(
    db: Session,
    topic: str,
    current_time: Optional[datetime] = None,
) -> Optional[Post]:
    now = _as_utc(current_time) if current_time else _utc_now()
    candidates = get_posts(db, topic_filter=topic, status_filter="Live", current_time=now)
    if not candidates:
        return None

    def score(post: Post):
        counts = get_reaction_counts(db, post.id)
        activity = counts["likes"] + counts["dislikes"]
        created = _as_utc(post.created_at)
        # sort key: activity desc, created_at desc, id asc
        return (-activity, -created.timestamp(), post.id)

    candidates.sort(key=score)
    return candidates[0]


def build_post_response(
    post: Post,
    db: Session,
    current_time: Optional[datetime] = None,
) -> dict:
    now = _as_utc(current_time) if current_time else _utc_now()
    counts = get_reaction_counts(db, post.id)
    comments = get_comments(db, post.id)

    return {
        "id": post.id,
        "author_id": post.author_id,
        "author_email": post.author.email if post.author else "",
        "title": post.title,
        "body": post.body,
        "topics": parse_topics(post.topics),
        "created_at": _as_utc(post.created_at).isoformat(),
        "expires_at": _as_utc(post.expires_at).isoformat(),
        "status": get_post_status(post, now),
        "reactions": {"likes": counts["likes"], "dislikes": counts["dislikes"]},
        "comments": [
            {
                "id": c.id,
                "author_id": c.author_id,
                "author_email": c.author.email if c.author else "",
                "body": c.body,
                "created_at": _as_utc(c.created_at).isoformat(),
            }
            for c in comments
        ],
    }
