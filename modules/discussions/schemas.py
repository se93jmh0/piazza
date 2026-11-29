"""Piazza's discussions-related Pydantic-based API schemas."""

from datetime import datetime
from typing import cast

from pydantic import (
    BaseModel,
    Field,
    ValidationInfo,
    model_validator,
)
from typing_extensions import Self

from . import models


class DiscussionPostCreate(BaseModel):
    """Create a discussion post."""

    title: str
    body: str
    expires_at: datetime
    topics: list[str]


class DiscussionPost(BaseModel):
    """A discussion post."""

    id: int
    author: str
    created_at: datetime
    title: str
    body: str
    expires_at: datetime
    topics: list[str] = Field(validation_alias="topic_names")
    comments: list[DiscussionPostComment]
    likes: int
    dislikes: int
    status: str

    @model_validator(mode="before")
    def calculate_status(self, info: ValidationInfo) -> Self:
        """Calculate the status of a discussion post based on its expiry."""
        self.status = (
            "Live"
            if self.expires_at > cast(datetime, info.context)
            else "Expired"
        )
        return self

    @classmethod
    def create_from_db_model(
        cls, db_model: models.DiscussionPost, current_time: datetime
    ) -> DiscussionPost:
        """Convert an SQLAlchemy DiscussionPost object to a Pydantic one."""
        return cls.model_validate(
            db_model,
            from_attributes=True,
            context=current_time,
        )


class DiscussionPostCommentAdd(BaseModel):
    """Add a comment on a discussion post."""

    body: str


class DiscussionPostComment(BaseModel):
    """A comment on a discussion post."""

    id: int
    author: str
    created_at: datetime
    post_id: int
    body: str


class DiscussionPostReaction(BaseModel):
    """React to a discussion post."""

    value: str


class DiscussionPostReactionCounts(BaseModel):
    """Like&Dislike counts for a discussion post."""

    post_id: int
    likes: int
    dislikes: int
