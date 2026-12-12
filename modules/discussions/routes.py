"""Piazza's discussions-related API routes."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.sql import functions

from database import get_db
from modules.auth.models import User
from modules.auth.security import get_current_user
from utils import get_current_time

from . import models, schemas
from .topics_registry import TopicsRegistry

router = APIRouter()


@router.post(
    "/posts",
    response_model=schemas.DiscussionPost,
    status_code=201,
)
def create_discussion_post(
    post: schemas.DiscussionPostCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    current_time: datetime = Depends(get_current_time),
) -> schemas.DiscussionPost:
    """Create a discussion post."""

    topic_ids = []
    for topic in post.topics:
        topic_id = TopicsRegistry.get_db_id(topic)
        if topic_id is None:
            raise HTTPException(
                status_code=422, detail=f"Unknown topic: '{topic}'"
            )
        topic_ids.append(topic_id)

    if post.expires_at <= current_time:
        raise HTTPException(
            status_code=422, detail="Post has already expired!"
        )

    db_post = models.DiscussionPost(
        author_id=current_user.id,
        created_at=current_time,
        title=post.title,
        body=post.body,
        expires_at=post.expires_at.astimezone(timezone.utc),
    )
    try:
        db.add(db_post)
        db.commit()

        db.add_all(
            models.DiscussionPostTopic(post_id=db_post.id, topic_id=topic_id)
            for topic_id in topic_ids
        )
        db.commit()
    except SQLAlchemyError as err:
        raise HTTPException(status_code=500, detail=str(err))

    # Unfortunately TZ info is clobbered by the Session.refresh().
    db_post.created_at = db_post.created_at.replace(tzinfo=timezone.utc)
    db_post.expires_at = db_post.expires_at.replace(tzinfo=timezone.utc)

    return schemas.DiscussionPost.create_from_db_model(db_post, current_time)


@router.post(
    "/posts/{post_id}/comments",
    response_model=schemas.DiscussionPostComment,
    status_code=201,
)
def add_discussion_post_comment(
    post_id: int,
    comment: schemas.DiscussionPostCommentAdd,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    current_time: datetime = Depends(get_current_time),
) -> schemas.DiscussionPostComment:
    """Add a comment on a discussion post."""

    db_post = db.get(models.DiscussionPost, post_id)
    if db_post == None:
        raise HTTPException(
            status_code=404, detail=f"Unknown post ID: {post_id}"
        )
    # Unfortunately TZ info is lost.  For reasons.
    db_post.created_at = db_post.created_at.replace(tzinfo=timezone.utc)
    db_post.expires_at = db_post.expires_at.replace(tzinfo=timezone.utc)
    if db_post.expires_at <= current_time:
        expired = db_post.expires_at.strftime("%Y-%m-%dT%H:%M:%SZ")
        raise HTTPException(
            status_code=409, detail=f"Post expired at {expired}"
        )

    db_comment = models.DiscussionPostComment(
        author_id=current_user.id,
        created_at=current_time,
        post_id=post_id,
        body=comment.body,
    )
    try:
        db.add(db_comment)
        db.commit()
    except SQLAlchemyError as err:
        raise HTTPException(status_code=500, detail=str(err))

    # Unfortunately TZ info is clobbered by the Session.refresh().
    db_comment.created_at = db_comment.created_at.replace(tzinfo=timezone.utc)

    return db_comment


@router.put(
    "/posts/{post_id}/reaction",
    response_model=schemas.DiscussionPostReactionCounts,
    status_code=200,
)
def react_to_discussion_post(
    post_id: int,
    reaction: schemas.DiscussionPostReaction,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    current_time: datetime = Depends(get_current_time),
) -> schemas.DiscussionPostReactionCounts:
    """React to a discussion post."""

    db_post = db.get(models.DiscussionPost, post_id)
    if db_post == None:
        raise HTTPException(
            status_code=404, detail=f"Unknown post ID: {post_id}"
        )
    # Unfortunately TZ info is lost.  For reasons.
    db_post.created_at = db_post.created_at.replace(tzinfo=timezone.utc)
    db_post.expires_at = db_post.expires_at.replace(tzinfo=timezone.utc)
    if db_post.author_id == current_user.id:
        raise HTTPException(
            status_code=403, detail="You may not react to your own live post"
        )
    if db_post.expires_at <= current_time:
        expired = db_post.expires_at.strftime("%Y-%m-%dT%H:%M:%SZ")
        raise HTTPException(
            status_code=409, detail=f"Post expired at {expired}"
        )

    db_reaction = models.DiscussionPostReaction(
        post_id=post_id,
        user_id=current_user.id,
    )
    if reaction.value == "like":
        db_reaction.like = 1
        db_reaction.dislike = 0
    elif reaction.value == "dislike":
        db_reaction.dislike = 1
        db_reaction.like = 0
    else:
        raise HTTPException(
            status_code=422, detail=f"Invalid reaction: '{reaction.value}'"
        )
    try:
        db.merge(db_reaction)
        db.commit()

        reactions = (
            db.query(
                functions.sum(models.DiscussionPostReaction.like),
                functions.sum(models.DiscussionPostReaction.dislike),
            )
            .where(models.DiscussionPostReaction.post_id == post_id)
            .first()
        )
        return schemas.DiscussionPostReactionCounts(
            post_id=post_id,
            # pyrefly: ignore
            likes=reactions[0],
            # pyrefly: ignore
            dislikes=reactions[1],
        )
    except SQLAlchemyError as err:
        raise HTTPException(status_code=500, detail=str(err))


@router.get("/posts/{post_id}", response_model=schemas.DiscussionPost)
def get_discussion_post(
    post_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    current_time: datetime = Depends(get_current_time),
) -> schemas.DiscussionPost:
    """Get a discussion post."""

    try:
        db_post = db.get(models.DiscussionPost, post_id)
        if db_post == None:
            raise HTTPException(
                status_code=404, detail=f"Unknown post ID: {post_id}"
            )
    except SQLAlchemyError as err:
        raise HTTPException(status_code=500, detail=str(err))

    # Unfortunately TZ info is lost.  For reasons.
    db_post.created_at = db_post.created_at.replace(tzinfo=timezone.utc)
    db_post.expires_at = db_post.expires_at.replace(tzinfo=timezone.utc)

    return schemas.DiscussionPost.create_from_db_model(db_post, current_time)


@router.get("/posts", response_model=list[schemas.DiscussionPost])
def get_discussion_posts(
    topic: str = "",
    status: str = "",
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    current_time: datetime = Depends(get_current_time),
) -> list[schemas.DiscussionPost]:
    """Get discussion posts."""

    try:
        statement = select(models.DiscussionPost)
        if topic:
            statement = (
                statement.join(models.DiscussionPost.topics)
                .join(models.DiscussionPostTopic.topic)
                .where(models.DiscussionTopic.name == topic)
            )
        if status:
            if status == "Live":
                statement = statement.where(
                    models.DiscussionPost.expires_at > current_time
                )
            elif status == "Expired":
                statement = statement.where(
                    models.DiscussionPost.expires_at <= current_time
                )
            else:
                raise HTTPException(
                    status_code=422, detail=f"Invalid status: '{status}'"
                )

        db_posts = db.scalars(statement).all()

    except SQLAlchemyError as err:
        raise HTTPException(status_code=500, detail=str(err))

    posts = []
    for db_post in db_posts:
        # Unfortunately TZ info is lost.  For reasons.
        db_post.created_at = db_post.created_at.replace(tzinfo=timezone.utc)
        db_post.expires_at = db_post.expires_at.replace(tzinfo=timezone.utc)
        posts.append(
            schemas.DiscussionPost.create_from_db_model(db_post, current_time)
        )
    return posts


@router.get(
    "/topics/{topic}/most-active",
    response_model=list[schemas.DiscussionPost],
)
def get_most_active_discussion_post(
    topic: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    current_time: datetime = Depends(get_current_time),
) -> list[schemas.DiscussionPost]:
    """Get the most-active discussion post on a particular topic."""

    try:
        statement = (
            select(models.DiscussionPost)
            .join(models.DiscussionPost.topics)
            .join(models.DiscussionPostTopic.topic)
            .where(models.DiscussionTopic.name == topic)
            .where(models.DiscussionPost.expires_at > current_time)
            .order_by(
                desc(
                    models.DiscussionPost.likes
                    + models.DiscussionPost.dislikes
                )
            )
            .order_by(models.DiscussionPost.created_at)
            .order_by(models.DiscussionPost.id)
        )

        db_post = db.scalars(statement).first()

    except SQLAlchemyError as err:
        raise HTTPException(status_code=500, detail=str(err))

    if not db_post:
        return []

    # Unfortunately TZ info is clobbered by the Session.refresh().
    db_post.created_at = db_post.created_at.replace(tzinfo=timezone.utc)
    db_post.expires_at = db_post.expires_at.replace(tzinfo=timezone.utc)

    return [schemas.DiscussionPost.create_from_db_model(db_post, current_time)]
