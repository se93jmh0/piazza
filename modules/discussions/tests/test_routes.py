from datetime import datetime, timezone
from unittest.mock import Mock

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from tests.conftest import client, fake_time, session_frobbers


def test_create_discussion_post(client, fake_time):
    fake_time.set("2026-11-14T15:42:37Z")
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 201
    post = response.json()
    assert post["id"] >= 0
    assert post["author"] == "user@example.com"
    assert post["created_at"] == "2026-11-14T15:42:37Z"
    assert post["title"] == "foo"
    assert post["body"] == "bar"
    assert post["expires_at"] == "2026-11-14T15:42:38Z"
    assert post["topics"] == ["Tech"]
    assert post["status"] == "Live"


def test_create_discussion_post_unknown_topic(client):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["baz"],
        },
    )

    assert response.status_code == 422
    assert "baz" in response.json()["detail"]


def test_create_discussion_post_unauthd(client):
    response = client.post("/posts")

    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}


def test_create_discussion_post_encounters_SQLAlchemyError(
    client, session_frobbers
):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    def commit_throws_SQLAlchemyError(session):
        def throw_integrity_error():
            raise SQLAlchemyError("Uh-Oh! :(")

        session.commit = throw_integrity_error

    session_frobbers.append(commit_throws_SQLAlchemyError)

    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 500
    assert "Uh-Oh! :(" in response.json()["detail"]


def test_add_discussion_post_comment(client, fake_time):
    fake_time.set("2026-11-14T15:42:37Z")
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]

    before_comment = datetime.now(timezone.utc)
    response = client.post(
        f"/posts/{post_id}/comments",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "body": "frob",
        },
    )

    assert response.status_code == 201
    comment = response.json()
    assert comment["id"] >= 0
    assert comment["author"] == "user@example.com"
    assert comment["created_at"] == "2026-11-14T15:42:37Z"
    assert comment["body"] == "frob"


def test_add_discussion_post_comment_unknown_post(client):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    before_comment = datetime.now(timezone.utc)
    response = client.post(
        f"/posts/1234567890/comments",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "body": "frob",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown post ID: 1234567890"


def test_add_discussion_post_comment_encounters_SQLAlchemyError(
    client, session_frobbers
):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]

    def commit_throws_SQLAlchemyError(session):
        def throw_integrity_error():
            raise SQLAlchemyError("Uh-Oh! :(")

        session.commit = throw_integrity_error

    session_frobbers.append(commit_throws_SQLAlchemyError)

    before_comment = datetime.now(timezone.utc)
    response = client.post(
        f"/posts/{post_id}/comments",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "body": "frob",
        },
    )

    assert response.status_code == 500
    assert "Uh-Oh! :(" in response.json()["detail"]


def test_react_to_discussion_post_like(client, fake_time):
    fake_time.set("2026-11-14T15:42:37Z")
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]
    response = client.post(
        "/auth/register",
        json={"email": "luser@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "luser@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers={"Authorization": f"Bearer {token}"},
        json={"value": "like"},
    )

    assert response.status_code == 200
    reaction_counts = response.json()
    assert reaction_counts["post_id"] == post_id
    assert reaction_counts["likes"] == 1
    assert reaction_counts["dislikes"] == 0


def test_react_to_discussion_post_dislike(client, fake_time):
    fake_time.set("2026-11-14T15:42:37Z")
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]
    response = client.post(
        "/auth/register",
        json={"email": "luser@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "luser@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers={"Authorization": f"Bearer {token}"},
        json={"value": "dislike"},
    )

    assert response.status_code == 200
    reaction_counts = response.json()
    assert reaction_counts["post_id"] == post_id
    assert reaction_counts["likes"] == 0
    assert reaction_counts["dislikes"] == 1


def test_react_to_discussion_post_unknown_post(client):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    before_comment = datetime.now(timezone.utc)
    response = client.put(
        f"/posts/1234567890/reaction",
        headers={"Authorization": f"Bearer {token}"},
        json={"value": "like"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown post ID: 1234567890"


def test_react_to_discussion_post_as_author(client):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers={"Authorization": f"Bearer {token}"},
        json={"value": "dislike"},
    )

    assert response.status_code == 403
    assert response.json() == {
        "detail": "You may not react to your own live post"
    }


def test_react_to_discussion_post_expired_post(client, fake_time):
    fake_time.set("2026-12-08T15:32:06Z")
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-12-08T15:32:07Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]
    response = client.post(
        "/auth/register",
        json={"email": "luser@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "luser@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    fake_time.set("2026-12-08T15:32:07Z")
    response = client.put(
        f"/posts/{post_id}/reaction",
        headers={"Authorization": f"Bearer {token}"},
        json={"value": "dislike"},
    )

    assert response.status_code == 409
    assert (
        response.json()["detail"]
        == "Post expired at 2026-12-08 15:32:07+00:00"
    )


def test_react_to_discussion_post_invalid_value(client, fake_time):
    fake_time.set("2026-11-14T15:42:37Z")
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]
    response = client.post(
        "/auth/register",
        json={"email": "luser@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "luser@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers={"Authorization": f"Bearer {token}"},
        json={"value": "pooh-pooh"},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid reaction: 'pooh-pooh'"


def test_react_to_discussion_post_encounters_SQLAlchemyError(
    client, session_frobbers, fake_time
):
    fake_time.set("2026-11-14T15:42:37Z")
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]
    response = client.post(
        "/auth/register",
        json={"email": "luser@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "luser@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    def commit_throws_SQLAlchemyError(session):
        def throw_integrity_error():
            raise SQLAlchemyError("Uh-Oh! :(")

        session.commit = throw_integrity_error

    session_frobbers.append(commit_throws_SQLAlchemyError)

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers={"Authorization": f"Bearer {token}"},
        json={"value": "like"},
    )

    assert response.status_code == 500
    assert "Uh-Oh! :(" in response.json()["detail"]


def test_get_discussion_post(client, fake_time):
    fake_time.set("2026-11-14T15:42:37Z")
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]

    response = client.get(
        f"/posts/{post_id}", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    post = response.json()
    assert post["id"] >= 0
    assert post["author"] == "user@example.com"
    assert post["created_at"] == "2026-11-14T15:42:37Z"
    assert post["title"] == "foo"
    assert post["body"] == "bar"
    assert post["expires_at"] == "2026-11-14T15:42:38Z"
    assert post["topics"] == ["Tech"]
    assert post["comments"] == []
    assert post["likes"] == 0
    assert post["dislikes"] == 0
    assert post["status"] == "Live"


def test_get_discussion_post_unknown_post(client):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = client.get(
        f"/posts/1234567890", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown post ID: 1234567890"


def test_get_discussion_post_encounters_SQLAlchemyError(
    client, session_frobbers
):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.get(
        f"/posts/1234567890", headers={"Authorization": f"Bearer {token}"}
    )

    def get_throws_SQLAlchemyError(session):
        def throw_SQLAlchemyError(*args, **kwargs):
            raise SQLAlchemyError("Uh-Oh! :(")

        session.get = throw_SQLAlchemyError

    session_frobbers.append(get_throws_SQLAlchemyError)

    response = client.get(
        f"/posts/1234567890", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 500
    assert "Uh-Oh! :(" in response.json()["detail"]


def test_get_discussion_posts(client, fake_time):
    fake_time.set("2026-11-14T15:42:37Z")
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]

    response = client.get(
        f"/posts", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    posts = response.json()
    assert len(posts) == 1
    post = posts[0]
    assert post["id"] == post_id
    assert post["author"] == "user@example.com"
    assert post["created_at"] == "2026-11-14T15:42:37Z"
    assert post["title"] == "foo"
    assert post["body"] == "bar"
    assert post["expires_at"] == "2026-11-14T15:42:38Z"
    assert post["topics"] == ["Tech"]
    assert post["comments"] == []
    assert post["likes"] == 0
    assert post["dislikes"] == 0
    assert post["status"] == "Live"


def test_get_discussion_posts_encounters_SQLAlchemyError(
    client, session_frobbers
):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    def query_throws_SQLAlchemyError(session: Session):
        def throw_SQLAlchemyError(*args, **kwargs):
            raise SQLAlchemyError("Uh-Oh! :(")

        session.scalars = Mock(
            wraps=session.scalars,
            side_effect=throw_SQLAlchemyError,
        )

    session_frobbers.append(query_throws_SQLAlchemyError)

    response = client.get(
        f"/posts", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 500
    assert "Uh-Oh! :(" in response.json()["detail"]


def test_get_discussion_posts_with_topic_filter(client):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Politics Post 0",
            "body": "Lorem ipsum",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Politics"],
        },
    )
    assert response.status_code == 201
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Tech Post 0",
            "body": "Lorem ipsum",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    tech_post_id = response.json()["id"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Politics Post 1",
            "body": "Lorem ipsum",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Politics"],
        },
    )
    assert response.status_code == 201

    response = client.get(
        f"/posts?topic=Tech", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    posts = response.json()
    assert len(posts) == 1
    assert posts[0]["id"] == tech_post_id


def test_get_discussion_posts_with_live_status(client, fake_time):
    fake_time.set("2026-11-24T22:47:30Z")
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Politics Post 0",
            "body": "Lorem ipsum",
            "expires_at": "2026-11-24T22:48:00Z",
            "topics": ["Politics"],
        },
    )
    assert response.status_code == 201
    should_be_live_post_id = response.json()["id"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Tech Post 0",
            "body": "Lorem ipsum",
            "expires_at": "2026-11-24T22:47:00Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201

    response = client.get(
        f"/posts?status=Live", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    posts = response.json()
    assert len(posts) == 1
    assert posts[0]["id"] == should_be_live_post_id
    assert posts[0]["status"] == "Live"


def test_get_discussion_posts_with_expired_status(client, fake_time):
    fake_time.set("2026-11-24T22:47:30Z")
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Politics Post 0",
            "body": "Lorem ipsum",
            "expires_at": "2026-11-24T22:48:00Z",
            "topics": ["Politics"],
        },
    )
    assert response.status_code == 201
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "title": "Tech Post 0",
            "body": "Lorem ipsum",
            "expires_at": "2026-11-24T22:47:00Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    should_be_expired_post_id = response.json()["id"]

    response = client.get(
        f"/posts?status=Expired", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 200
    posts = response.json()
    assert len(posts) == 1
    assert posts[0]["id"] == should_be_expired_post_id
    assert posts[0]["status"] == "Expired"


def test_get_discussion_posts_with_invalid_status(client, fake_time):
    fake_time.set("2026-11-24T22:47:30Z")
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = client.get(
        f"/posts?status=Draft", headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid status: 'Draft'"


def test_get_most_active_discussion_post(client, fake_time):
    fake_time.set("2026-11-29T22:37:58Z")
    response = client.post(
        "/auth/register",
        json={"email": "alice@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "alice@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    alice_token = response.json()["access_token"]
    response = client.post(
        "/auth/register",
        json={"email": "bob@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "bob@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    bob_token = response.json()["access_token"]
    response = client.post(
        "/auth/register",
        json={"email": "carol@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "carol@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    carol_token = response.json()["access_token"]
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={
            "title": "Tech Post 0",
            "body": "Lorem ipsum",
            "expires_at": "2026-11-29T22:37:59Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]
    response = client.put(
        f"/posts/{post_id}/reaction",
        headers={"Authorization": f"Bearer {bob_token}"},
        json={"value": "like"},
    )
    assert response.status_code == 200
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {bob_token}"},
        json={
            "title": "Tech Post 1",
            "body": "Lorem ipsum",
            "expires_at": "2026-11-29T22:37:59Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]
    response = client.put(
        f"/posts/{post_id}/reaction",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"value": "like"},
    )
    assert response.status_code == 200
    response = client.put(
        f"/posts/{post_id}/reaction",
        headers={"Authorization": f"Bearer {carol_token}"},
        json={"value": "dislike"},
    )
    assert response.status_code == 200
    most_active_post_id = post_id
    response = client.post(
        "/posts",
        headers={"Authorization": f"Bearer {carol_token}"},
        json={
            "title": "Tech Post 2",
            "body": "Lorem ipsum",
            "expires_at": "2026-11-29T22:37:59Z",
            "topics": ["Tech"],
        },
    )
    assert response.status_code == 201
    post_id = response.json()["id"]
    response = client.put(
        f"/posts/{post_id}/reaction",
        headers={"Authorization": f"Bearer {alice_token}"},
        json={"value": "dislike"},
    )
    assert response.status_code == 200

    response = client.get(
        f"/topics/Tech/most-active",
        headers={"Authorization": f"Bearer {carol_token}"},
    )

    assert response.status_code == 200
    posts = response.json()
    assert len(posts) == 1
    assert posts[0]["id"] == most_active_post_id


def test_get_most_active_discussion_post_empty_list(client):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    response = client.get(
        f"/topics/Tech/most-active",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json() == []


def test_get_most_active_discussion_post_encounters_SQLAlchemyError(
    client, session_frobbers
):
    response = client.post(
        "/auth/register",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": "user@example.com", "password": "hunter2"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]

    def scalars_throws_SQLAlchemyError(session: Session):
        def throw_SQLAlchemyError(*args, **kwargs):
            raise SQLAlchemyError("Uh-Oh! :(")

        session.scalars = Mock(
            wraps=session.scalars,
            side_effect=throw_SQLAlchemyError,
        )

    session_frobbers.append(scalars_throws_SQLAlchemyError)

    response = client.get(
        f"/topics/Tech/most-active",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 500
    assert "Uh-Oh! :(" in response.json()["detail"]
