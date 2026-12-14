"""Piazza's discussions-related SQLAlchemy database models."""

from datetime import datetime, timezone
from typing import Iterable

from sqlalchemy import DateTime, Integer, String, event, select
from sqlalchemy.orm import (
    Mapped,
    QueryContext,
    column_property,
    mapped_column,
    relationship,
)
from sqlalchemy.schema import ForeignKey, PrimaryKeyConstraint
from sqlalchemy.sql.expression import func

from database import Base
from modules.auth.models import User


class DiscussionPostReaction(Base):
    """Reactions on a Piazza discussion post."""

    __tablename__ = "discussion_post_reactions"
    __table_args__ = (PrimaryKeyConstraint("post_id", "user_id"),)

    post_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("discussion_posts.id"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    # 1 or 0.  But specifically integer for the purposes of SUM().
    like: Mapped[int] = mapped_column(Integer, default=0)
    # 1 or 0.  But specifically integer for the purposes of SUM().
    dislike: Mapped[int] = mapped_column(Integer, default=0)


class DiscussionPost(Base):
    """A Piazza discussion post."""

    __tablename__ = "discussion_posts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    author_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    title: Mapped[str] = mapped_column(String, nullable=False)
    body: Mapped[str] = mapped_column(String, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    __author: Mapped[User] = relationship(User)
    author = property(lambda self: self.__author.email)

    topics: Mapped[list["DiscussionPostTopic"]] = relationship(
        "DiscussionPostTopic"
    )
    topic_names = property(
        lambda self: [topic.topic.name for topic in self.topics]
    )

    comments: Mapped[list["DiscussionPostComment"]] = relationship()
    likes: Mapped[int] = column_property(
        select(func.coalesce(func.sum(DiscussionPostReaction.like), 0))
        .where(DiscussionPostReaction.post_id == id)
        .scalar_subquery()
    )
    dislikes: Mapped[int] = column_property(
        select(func.coalesce(func.sum(DiscussionPostReaction.dislike), 0))
        .where(DiscussionPostReaction.post_id == id)
        .scalar_subquery()
    )


# Because <https://github.com/sqlalchemy/sqlalchemy/issues/1985>.
@event.listens_for(DiscussionPost, "load")
@event.listens_for(DiscussionPost, "refresh")
@event.listens_for(DiscussionPost, "refresh_flush")
def fix_DiscussionPost_datetimes(
    target: DiscussionPost,
    context: QueryContext,
    attrs: Iterable[str] | None = None,
) -> None:
    """Fix up db deserialized DiscussionPost datetimes to be UTC."""

    target.created_at = target.created_at.replace(tzinfo=timezone.utc)
    target.expires_at = target.expires_at.replace(tzinfo=timezone.utc)


class DiscussionTopic(Base):
    """A Piazza discussion topic."""

    __tablename__ = "discussion_topics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, unique=True, nullable=False)


class DiscussionPostTopic(Base):
    """Association of a Piazza discussion post with one of its topics."""

    __tablename__ = "discussion_post_topics"
    __table_args__ = (PrimaryKeyConstraint("post_id", "topic_id"),)

    post_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("discussion_posts.id"), nullable=False
    )
    topic_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("discussion_topics.id"), nullable=False
    )

    topic: Mapped["DiscussionTopic"] = relationship(DiscussionTopic)


class DiscussionPostComment(Base):
    """A comment on a Piazza discussion post."""

    __tablename__ = "discussion_post_comments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    author_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    post_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("discussion_posts.id"), nullable=False
    )
    body: Mapped[str] = mapped_column(String, nullable=False)

    __author: Mapped[User] = relationship(User)
    author = property(lambda self: self.__author.email)

    discussion_post: Mapped[DiscussionPostComment] = relationship(
        DiscussionPost, back_populates="comments"
    )


# Because <https://github.com/sqlalchemy/sqlalchemy/issues/1985>.
@event.listens_for(DiscussionPostComment, "load")
@event.listens_for(DiscussionPostComment, "refresh")
@event.listens_for(DiscussionPostComment, "refresh_flush")
def fix_DiscussionPost_datetimes(
    target: DiscussionPostComment,
    context: QueryContext,
    attrs: Iterable[str] | None = None,
) -> None:
    """Fix up db deserialized DiscussionPostComment datetimes to be UTC."""

    target.created_at = target.created_at.replace(tzinfo=timezone.utc)
