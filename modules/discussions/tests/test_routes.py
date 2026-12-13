from dataclasses import dataclass
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError

from tests.conftest import app_factory, client, fake_time, session_frobbers


def create_user_and_log_in(client, username):
    email = f"{username}@example.com"
    response = client.post(
        "/auth/register",
        json={"email": email, "password": "hunter2"},
    )
    assert response.status_code == 201
    response = client.post(
        "/auth/login",
        json={"email": email, "password": "hunter2"},
    )
    assert response.status_code == 200
    jwt = response.json()["access_token"]

    class LoggedInUser:
        def get_email(self):
            return email

        def get_auth_headers(self):
            return {"Authorization": f"Bearer {jwt}"}

    return LoggedInUser()


@pytest.fixture
def adam(client):
    return create_user_and_log_in(client, "adam")


@pytest.fixture
def eve(client):
    return create_user_and_log_in(client, "eve")


@pytest.fixture
def cain(client):
    return create_user_and_log_in(client, "cain")


def make_session_method_raise_SQLAlchemyError(
    monkeypatch, session_frobbers, methodname, error_message
):
    def SQLAlchemyError_shenanigans(session):
        def raise_SQLAlchemyError(*args, **kwargs):
            raise SQLAlchemyError(error_message)

        monkeypatch.setattr(
            session,
            methodname,
            Mock(
                wraps=getattr(session, methodname),
                side_effect=raise_SQLAlchemyError,
            ),
        )

    session_frobbers.append(SQLAlchemyError_shenanigans)


def create_discussion_post(
    client,
    fake_time,
    user,
    title="foo",
    body="bar",
    expires_at=None,
    topics=["Tech"],
):
    response = client.post(
        "/posts",
        headers=user.get_auth_headers(),
        json={
            "title": title,
            "body": body,
            "expires_at": (
                expires_at if expires_at else fake_time.now(add_seconds=1)
            ),
            "topics": topics,
        },
    )
    assert response.status_code == 201
    return response.json()


def like_discussion_post(client, user, post_id):
    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=user.get_auth_headers(),
        json={"value": "like"},
    )
    assert response.status_code == 200


def dislike_discussion_post(client, user, post_id):
    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=user.get_auth_headers(),
        json={"value": "like"},
    )
    assert response.status_code == 200


def get_discussion_post(client, user, post_id):
    response = client.get(
        f"/posts/{post_id}",
        headers=user.get_auth_headers(),
    )
    assert response.status_code == 200
    return response.json()


def test_create_discussion_post(client, fake_time, adam):
    fake_time.set("2026-11-14T15:42:37Z")

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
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
    assert post["author"] == adam.get_email()
    assert post["created_at"] == "2026-11-14T15:42:37Z"
    assert post["title"] == "foo"
    assert post["body"] == "bar"
    assert post["expires_at"] == "2026-11-14T15:42:38Z"
    assert post["topics"] == ["Tech"]
    assert post["status"] == "Live"


def test_create_discussion_post_unknown_topic(client, adam):
    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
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
    monkeypatch, client, session_frobbers, fake_time, adam
):
    fake_time.set("2026-11-14T15:42:37Z")
    make_session_method_raise_SQLAlchemyError(
        monkeypatch, session_frobbers, "commit", "Uh-Oh! :("
    )

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-11-14T15:42:38Z",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 500
    assert "Uh-Oh! :(" in response.json()["detail"]


def test_create_discussion_post_empty_title(client, fake_time, adam):
    fake_time.set("2026-12-12T17:04:24Z")

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
        json={
            "title": "",
            "body": "bar",
            "expires_at": "2026-12-12T17:04:25Z",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 422
    detail = response.json()["detail"][0]
    assert detail["type"] == "string_too_short"
    assert detail["loc"] == ["body", "title"]


def test_create_discussion_post_whitespace_title(client, fake_time, adam):
    fake_time.set("2026-12-12T17:04:24Z")

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
        json={
            "title": " \t\v\r\n",
            "body": "bar",
            "expires_at": "2026-12-12T17:04:25Z",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 422
    detail = response.json()["detail"][0]
    assert detail["type"] == "string_too_short"
    assert detail["loc"] == ["body", "title"]


def test_create_discussion_post_empty_body(client, fake_time, adam):
    fake_time.set("2026-12-12T17:04:24Z")

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
        json={
            "title": "foo",
            "body": "",
            "expires_at": "2026-12-12T17:04:25Z",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 422
    detail = response.json()["detail"][0]
    assert detail["type"] == "string_too_short"
    assert detail["loc"] == ["body", "body"]


def test_create_discussion_post_whitespace_body(client, fake_time, adam):
    fake_time.set("2026-12-12T17:04:24Z")

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
        json={
            "title": "foo",
            "body": " \t\v\r\n",
            "expires_at": "2026-12-12T17:04:25Z",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 422
    detail = response.json()["detail"][0]
    assert detail["type"] == "string_too_short"
    assert detail["loc"] == ["body", "body"]


def test_create_discussion_post_no_topics(client, fake_time, adam):
    fake_time.set("2026-12-12T17:04:24Z")

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-12-12T17:04:25Z",
            "topics": [],
        },
    )

    assert response.status_code == 422
    detail = response.json()["detail"][0]
    assert detail["type"] == "too_short"
    assert detail["loc"] == ["body", "topics"]


def test_create_discussion_post_already_expired(client, fake_time, adam):
    fake_time.set("2026-12-12T17:04:24Z")

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-12-12T17:04:24Z",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Post has already expired!"


def test_create_discussion_post_seriously_expired(client, fake_time, adam):
    fake_time.set("3026-12-12T17:04:24Z")

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-12-12T17:04:24Z",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Post has already expired!"


def test_create_discussion_post_expires_no_timezone(client, fake_time, adam):
    fake_time.set("2026-12-12T20:01:31Z")

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-12-12T20:01:31",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 422
    detail = response.json()["detail"][0]
    assert detail["type"] == "timezone_aware"
    assert detail["loc"] == ["body", "expires_at"]


def test_create_discussion_post_expires_different_timezone(
    client, fake_time, adam
):
    fake_time.set("2026-12-12T20:01:31Z")

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-12-13T06:01:32+1000",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 201
    post = response.json()
    assert post["expires_at"] == "2026-12-12T20:01:32Z"
    assert post["status"] == "Live"


def test_create_discussion_post_expires_different_timezone_already_expired(
    client, fake_time, adam
):
    fake_time.set("2026-12-12T20:01:31Z")

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-12-13T06:01:31+1000",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Post has already expired!"


def test_create_discussion_post_expires_timezone_offset_ft_colon(
    client, fake_time, adam
):
    fake_time.set("2026-12-12T20:01:31Z")

    response = client.post(
        "/posts",
        headers=adam.get_auth_headers(),
        json={
            "title": "foo",
            "body": "bar",
            "expires_at": "2026-12-13T06:01:32+10:00",
            "topics": ["Tech"],
        },
    )

    assert response.status_code == 201
    post = response.json()
    assert post["expires_at"] == "2026-12-12T20:01:32Z"
    assert post["status"] == "Live"


def test_discussion_post_expires(client, fake_time, adam):
    fake_time.set("2026-12-12T20:26:27Z")
    post = create_discussion_post(
        client, fake_time, adam, expires_at="2026-12-12T20:26:28Z"
    )
    post_id = post["id"]

    # One second before expiry.
    fake_time.set("2026-12-12T20:26:27Z")
    post = get_discussion_post(client, adam, post_id)
    assert post["status"] == "Live"
    # Same time as expiry.
    fake_time.set("2026-12-12T20:26:28Z")
    post = get_discussion_post(client, adam, post_id)
    assert post["status"] == "Expired"

    # Back to one second before expiry.
    fake_time.set("2026-12-12T20:26:27Z")
    post = get_discussion_post(client, adam, post_id)
    assert post["status"] == "Live"
    # One second after expiry.
    fake_time.set("2026-12-12T20:26:29Z")
    post = get_discussion_post(client, adam, post_id)
    assert post["status"] == "Expired"


def test_add_discussion_post_comment(client, fake_time, adam):
    fake_time.set("2026-11-14T15:42:37Z")
    post_id = create_discussion_post(client, fake_time, adam)["id"]

    response = client.post(
        f"/posts/{post_id}/comments",
        headers=adam.get_auth_headers(),
        json={
            "body": "frob",
        },
    )

    assert response.status_code == 201
    comment = response.json()
    assert comment["id"] >= 0
    assert comment["author"] == adam.get_email()
    assert comment["created_at"] == "2026-11-14T15:42:37Z"
    assert comment["body"] == "frob"


def test_add_discussion_post_comment_unknown_post(client, adam):
    response = client.post(
        f"/posts/1234567890/comments",
        headers=adam.get_auth_headers(),
        json={
            "body": "frob",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown post ID: 1234567890"


def test_add_discussion_post_comment_encounters_SQLAlchemyError(
    monkeypatch, client, session_frobbers, fake_time, adam
):
    post_id = create_discussion_post(client, fake_time, adam)["id"]
    make_session_method_raise_SQLAlchemyError(
        monkeypatch, session_frobbers, "commit", "Uh-Oh! :("
    )

    response = client.post(
        f"/posts/{post_id}/comments",
        headers=adam.get_auth_headers(),
        json={
            "body": "frob",
        },
    )

    assert response.status_code == 500
    assert "Uh-Oh! :(" in response.json()["detail"]


def test_add_discussion_post_comment_empty_body(client, fake_time, adam):
    post_id = create_discussion_post(client, fake_time, adam)["id"]

    response = client.post(
        f"/posts/{post_id}/comments",
        headers=adam.get_auth_headers(),
        json={
            "body": "",
        },
    )

    assert response.status_code == 422
    detail = response.json()["detail"][0]
    assert detail["type"] == "string_too_short"
    assert detail["loc"] == ["body", "body"]


def test_add_discussion_post_comment_whitespace_body(client, fake_time, adam):
    post_id = create_discussion_post(client, fake_time, adam)["id"]

    response = client.post(
        f"/posts/{post_id}/comments",
        headers=adam.get_auth_headers(),
        json={
            "body": " \t\v\r\n",
        },
    )

    assert response.status_code == 422
    detail = response.json()["detail"][0]
    assert detail["type"] == "string_too_short"
    assert detail["loc"] == ["body", "body"]


def test_add_discussion_post_comment_multiple(
    client, fake_time, adam, eve, cain
):
    fake_time.set("2026-11-14T15:42:37Z")
    post_id = create_discussion_post(client, fake_time, adam)["id"]

    response = client.post(
        f"/posts/{post_id}/comments",
        headers=adam.get_auth_headers(),
        json={
            "body": "frob",
        },
    )
    assert response.status_code == 201
    response = client.post(
        f"/posts/{post_id}/comments",
        headers=adam.get_auth_headers(),
        json={
            "body": "frob",
        },
    )
    assert response.status_code == 201
    response = client.post(
        f"/posts/{post_id}/comments",
        headers=eve.get_auth_headers(),
        json={
            "body": "frob",
        },
    )
    assert response.status_code == 201
    response = client.post(
        f"/posts/{post_id}/comments",
        headers=eve.get_auth_headers(),
        json={
            "body": "frob",
        },
    )
    assert response.status_code == 201

    post = get_discussion_post(client, cain, post_id)
    assert len(post["comments"]) == 4
    adam_comment_tally = 0
    eve_comment_tally = 0
    for comment in post["comments"]:
        if comment["author"] == adam.get_email():
            adam_comment_tally += 1
        elif comment["author"] == eve.get_email():
            eve_comment_tally += 1
    assert adam_comment_tally == 2
    assert eve_comment_tally == 2


def test_add_discussion_post_comment_expired_post(client, fake_time, adam):
    fake_time.set("2026-11-14T15:42:37Z")
    post = create_discussion_post(
        client, fake_time, adam, expires_at="2026-11-14T15:42:38Z"
    )
    fake_time.set("2026-11-14T15:42:38Z")

    response = client.post(
        f"/posts/{post["id"]}/comments",
        headers=adam.get_auth_headers(),
        json={
            "body": "frob",
        },
    )

    assert response.status_code == 409
    assert response.json()["detail"] == f"Post expired at {fake_time.now()}"


def test_react_to_discussion_post_like(client, fake_time, adam, eve):
    fake_time.set("2026-11-14T15:42:37Z")
    post_id = create_discussion_post(client, fake_time, adam)["id"]

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "like"},
    )

    assert response.status_code == 200
    reaction_counts = response.json()
    assert reaction_counts["post_id"] == post_id
    assert reaction_counts["likes"] == 1
    assert reaction_counts["dislikes"] == 0


def test_react_to_discussion_post_dislike(client, fake_time, adam, eve):
    fake_time.set("2026-11-14T15:42:37Z")
    post_id = create_discussion_post(client, fake_time, adam)["id"]

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "dislike"},
    )

    assert response.status_code == 200
    reaction_counts = response.json()
    assert reaction_counts["post_id"] == post_id
    assert reaction_counts["likes"] == 0
    assert reaction_counts["dislikes"] == 1


def test_react_to_discussion_post_unknown_post(client, adam):
    response = client.put(
        f"/posts/1234567890/reaction",
        headers=adam.get_auth_headers(),
        json={"value": "like"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown post ID: 1234567890"


def test_react_to_discussion_post_as_author(client, fake_time, adam):
    post_id = create_discussion_post(client, fake_time, adam)["id"]

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=adam.get_auth_headers(),
        json={"value": "dislike"},
    )

    assert response.status_code == 403
    assert response.json() == {
        "detail": "You may not react to your own live post"
    }


def test_react_to_discussion_post_expired_post(client, fake_time, adam, eve):
    fake_time.set("2026-12-08T15:32:06Z")
    post = create_discussion_post(client, fake_time, adam)
    fake_time.set(post["expires_at"])

    response = client.put(
        f"/posts/{post["id"]}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "dislike"},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == f"Post expired at {fake_time.now()}"


def test_react_to_discussion_post_as_author_expired_post(
    client, fake_time, adam
):
    fake_time.set("2026-12-08T15:32:06Z")
    post = create_discussion_post(client, fake_time, adam)
    fake_time.set(post["expires_at"])

    response = client.put(
        f"/posts/{post["id"]}/reaction",
        headers=adam.get_auth_headers(),
        json={"value": "dislike"},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == f"Post expired at {fake_time.now()}"


def test_react_to_discussion_post_invalid_value(client, fake_time, adam, eve):
    fake_time.set("2026-11-14T15:42:37Z")
    post_id = create_discussion_post(client, fake_time, adam)["id"]

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "pooh-pooh"},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid reaction: 'pooh-pooh'"


def test_react_to_discussion_post_encounters_SQLAlchemyError(
    monkeypatch, client, session_frobbers, fake_time, adam, eve
):
    fake_time.set("2026-11-14T15:42:37Z")
    post_id = create_discussion_post(client, fake_time, adam)["id"]
    make_session_method_raise_SQLAlchemyError(
        monkeypatch, session_frobbers, "commit", "Uh-Oh! :("
    )

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "like"},
    )

    assert response.status_code == 500
    assert "Uh-Oh! :(" in response.json()["detail"]


def test_react_to_discussion_post_like_twice(client, fake_time, adam, eve):
    fake_time.set("2026-11-14T15:42:37Z")
    post_id = create_discussion_post(client, fake_time, adam)["id"]

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "like"},
    )
    assert response.status_code == 200
    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "like"},
    )
    assert response.status_code == 200

    reaction_counts = response.json()
    assert reaction_counts["post_id"] == post_id
    assert reaction_counts["likes"] == 1
    assert reaction_counts["dislikes"] == 0


def test_react_to_discussion_post_dislike_twice(client, fake_time, adam, eve):
    fake_time.set("2026-11-14T15:42:37Z")
    post_id = create_discussion_post(client, fake_time, adam)["id"]

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "dislike"},
    )
    assert response.status_code == 200
    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "dislike"},
    )
    assert response.status_code == 200

    reaction_counts = response.json()
    assert reaction_counts["post_id"] == post_id
    assert reaction_counts["likes"] == 0
    assert reaction_counts["dislikes"] == 1


def test_react_to_discussion_post_like_then_dislike(
    client, fake_time, adam, eve
):
    fake_time.set("2026-11-14T15:42:37Z")
    post_id = create_discussion_post(client, fake_time, adam)["id"]

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "like"},
    )
    assert response.status_code == 200
    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "dislike"},
    )
    assert response.status_code == 200

    reaction_counts = response.json()
    assert reaction_counts["post_id"] == post_id
    assert reaction_counts["likes"] == 0
    assert reaction_counts["dislikes"] == 1


def test_react_to_discussion_post_dislike_then_like(
    client, fake_time, adam, eve
):
    fake_time.set("2026-11-14T15:42:37Z")
    post_id = create_discussion_post(client, fake_time, adam)["id"]

    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "dislike"},
    )
    assert response.status_code == 200
    response = client.put(
        f"/posts/{post_id}/reaction",
        headers=eve.get_auth_headers(),
        json={"value": "like"},
    )
    assert response.status_code == 200

    reaction_counts = response.json()
    assert reaction_counts["post_id"] == post_id
    assert reaction_counts["likes"] == 1
    assert reaction_counts["dislikes"] == 0


def test_get_discussion_post(client, fake_time, adam):
    fake_time.set("2026-11-14T15:42:37Z")
    created_post = create_discussion_post(
        client,
        fake_time,
        adam,
        topics=["Tech"],
        title="foo",
        body="bar",
        expires_at="2026-11-14T15:42:38Z",
    )

    response = client.get(
        f"/posts/{created_post["id"]}", headers=adam.get_auth_headers()
    )

    assert response.status_code == 200
    post = response.json()
    assert post["id"] == created_post["id"]
    assert post["author"] == adam.get_email()
    assert post["created_at"] == "2026-11-14T15:42:37Z"
    assert post["title"] == "foo"
    assert post["body"] == "bar"
    assert post["expires_at"] == "2026-11-14T15:42:38Z"
    assert post["topics"] == ["Tech"]
    assert post["comments"] == []
    assert post["likes"] == 0
    assert post["dislikes"] == 0
    assert post["status"] == "Live"


def test_get_discussion_post_unknown_post(client, adam):
    response = client.get(
        f"/posts/1234567890", headers=adam.get_auth_headers()
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown post ID: 1234567890"


def test_get_discussion_post_encounters_SQLAlchemyError(
    monkeypatch, client, session_frobbers, adam
):
    make_session_method_raise_SQLAlchemyError(
        monkeypatch, session_frobbers, "get", "Uh-Oh! :("
    )

    response = client.get(
        f"/posts/1234567890", headers=adam.get_auth_headers()
    )

    assert response.status_code == 500
    assert "Uh-Oh! :(" in response.json()["detail"]


def test_get_discussion_posts(client, fake_time, adam):
    fake_time.set("2026-11-14T15:42:37Z")
    created_post = create_discussion_post(
        client,
        fake_time,
        adam,
        topics=["Tech"],
        title="foo",
        body="bar",
        expires_at="2026-11-14T15:42:38Z",
    )

    response = client.get(f"/posts", headers=adam.get_auth_headers())

    assert response.status_code == 200
    posts = response.json()
    assert len(posts) == 1
    post = posts[0]
    assert post["id"] == created_post["id"]
    assert post["author"] == adam.get_email()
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
    monkeypatch, client, session_frobbers, adam
):
    make_session_method_raise_SQLAlchemyError(
        monkeypatch, session_frobbers, "scalars", "Uh-Oh! :("
    )

    response = client.get(f"/posts", headers=adam.get_auth_headers())

    assert response.status_code == 500
    assert "Uh-Oh! :(" in response.json()["detail"]


def test_get_discussion_posts_with_topic_filter(client, fake_time, adam):
    create_discussion_post(client, fake_time, adam, topics=["Politics"])
    tech_post = create_discussion_post(
        client, fake_time, adam, topics=["Tech"]
    )
    create_discussion_post(client, fake_time, adam, topics=["Politics"])

    response = client.get(
        f"/posts?topic=Tech", headers=adam.get_auth_headers()
    )

    assert response.status_code == 200
    posts = response.json()
    assert len(posts) == 1
    assert posts[0]["id"] == tech_post["id"]


def test_get_discussion_posts_with_topic_filter_and_multitopic_post(
    client, fake_time, adam
):
    create_discussion_post(client, fake_time, adam, topics=["Health", "Sport"])

    health_response = client.get(
        f"/posts?topic=Health", headers=adam.get_auth_headers()
    )
    sport_response = client.get(
        f"/posts?topic=Sport", headers=adam.get_auth_headers()
    )
    tech_response = client.get(
        f"/posts?topic=Tech", headers=adam.get_auth_headers()
    )

    assert health_response.status_code == 200
    assert len(health_response.json()) == 1
    assert sport_response.status_code == 200
    assert len(sport_response.json()) == 1
    assert health_response.status_code == 200
    assert len(tech_response.json()) == 0


def test_get_discussion_posts_with_live_status(client, fake_time, adam):
    fake_time.set("2026-11-24T22:47:30Z")
    should_be_live_post = create_discussion_post(
        client,
        fake_time,
        adam,
        topics=["Politics"],
        expires_at="2026-11-24T22:48:00Z",
    )
    fake_time.set("2026-11-24T22:46:59Z")
    create_discussion_post(
        client,
        fake_time,
        adam,
        topics=["Tech"],
        expires_at="2026-11-24T22:47:00Z",
    )
    fake_time.set("2026-11-24T22:47:30Z")

    response = client.get(
        f"/posts?status=Live", headers=adam.get_auth_headers()
    )

    assert response.status_code == 200
    posts = response.json()
    assert len(posts) == 1
    assert posts[0]["id"] == should_be_live_post["id"]
    assert posts[0]["status"] == "Live"


def test_get_discussion_posts_with_expired_status(client, fake_time, adam):
    fake_time.set("2026-11-24T22:47:30Z")
    create_discussion_post(
        client,
        fake_time,
        adam,
        topics=["Politics"],
        expires_at="2026-11-24T22:48:00Z",
    )
    fake_time.set("2026-11-24T22:46:59Z")
    should_be_expired_post = create_discussion_post(
        client,
        fake_time,
        adam,
        topics=["Tech"],
        expires_at="2026-11-24T22:47:00Z",
    )
    fake_time.set("2026-11-24T22:47:30Z")

    response = client.get(
        f"/posts?status=Expired", headers=adam.get_auth_headers()
    )

    assert response.status_code == 200
    posts = response.json()
    assert len(posts) == 1
    assert posts[0]["id"] == should_be_expired_post["id"]
    assert posts[0]["status"] == "Expired"


def test_get_discussion_posts_with_invalid_status(client, adam):
    response = client.get(
        f"/posts?status=Draft", headers=adam.get_auth_headers()
    )

    assert response.status_code == 422
    assert response.json()["detail"] == "Invalid status: 'Draft'"


def test_get_discussion_posts_with_no_status_filter(client, fake_time, adam):
    fake_time.set("2026-11-24T22:47:30Z")
    should_be_live_post = create_discussion_post(
        client,
        fake_time,
        adam,
        topics=["Politics"],
        expires_at="2026-11-24T22:48:00Z",
    )
    fake_time.set("2026-11-24T22:46:59Z")
    should_be_expired_post = create_discussion_post(
        client,
        fake_time,
        adam,
        topics=["Tech"],
        expires_at="2026-11-24T22:47:00Z",
    )
    fake_time.set("2026-11-24T22:47:30Z")

    response = client.get(f"/posts", headers=adam.get_auth_headers())

    assert response.status_code == 200
    posts = response.json()
    assert len(posts) == 2
    assert (
        posts[0]["id"] == should_be_expired_post["id"]
        and posts[1]["id"] == should_be_live_post["id"]
    ) or (
        posts[0]["id"] == should_be_live_post["id"]
        and posts[1]["id"] == should_be_expired_post["id"]
    )


# For test_get_most_active_discussion_post, below.
@dataclass
class GetMostActiveDiscussionPostTestCasePostTemplate:
    topics: list[str]
    created: str
    # created and expired are just %H:%M
    expires: str
    likes: int
    dislikes: int


# posts => list of GetMostActiveDiscussionPostTestCasePostTemplate tuples
@pytest.mark.parametrize(
    "test_case_posts, topic, winner",
    [
        pytest.param([], "Tech", None, id="no posts"),
        pytest.param(
            [(["Tech"], "11:59", "12:01", 0, 0)], "Tech", 0, id="one live post"
        ),
        pytest.param(
            [(["Tech"], "11:58", "11:59", 0, 0)],
            "Tech",
            None,
            id="one expired post",
        ),
        pytest.param(
            [
                (["Tech"], "11:59", "12:01", 0, 0),
                (["Tech"], "11:59", "12:01", 0, 0),
            ],
            "Tech",
            0,
            id="two live posts, same time",
        ),
        pytest.param(
            [
                (["Tech"], "11:58", "12:01", 0, 0),
                (["Tech"], "11:59", "12:01", 0, 0),
            ],
            "Tech",
            0,
            id="two live posts, creation order",
        ),
        pytest.param(
            [
                (["Tech"], "11:59", "12:01", 0, 0),
                (["Tech"], "11:58", "12:01", 0, 0),
            ],
            "Tech",
            1,
            id="two live posts, reverse creation order",
        ),
        pytest.param(
            [
                (["Tech"], "11:59", "12:01", 0, 0),
                (["Tech"], "11:59", "12:01", 1, 0),
                (["Tech"], "11:59", "12:01", 0, 0),
            ],
            "Tech",
            1,
            id="three live posts, same time, middle one liked",
        ),
        pytest.param(
            [
                (["Tech"], "11:59", "12:01", 0, 0),
                (["Tech"], "11:59", "12:01", 0, 1),
                (["Tech"], "11:59", "12:01", 0, 0),
            ],
            "Tech",
            1,
            id="three live posts, same time, middle one disliked",
        ),
    ],
)
def test_get_most_active_discussion_post(
    client, fake_time, cain, test_case_posts, topic, winner
):
    user_tally = 0

    # Just generate a new user every time to make reacting to posts simple.
    def new_user():
        nonlocal user_tally
        user = create_user_and_log_in(client, f"user{user_tally}")
        user_tally += 1
        return user

    post_ids = []
    for test_case_post in test_case_posts:
        post_template = GetMostActiveDiscussionPostTestCasePostTemplate(
            *test_case_post
        )
        fake_time.set(f"2027-01-01T{post_template.created}:00Z")
        expires_at = f"2027-01-01T{post_template.expires}:00Z"
        post = create_discussion_post(
            client,
            fake_time,
            new_user(),
            topics=post_template.topics,
            expires_at=expires_at,
        )
        post_id = post["id"]
        post_ids.append(post_id)
        for i in range(post_template.likes):
            like_discussion_post(client, new_user(), post_id)
        for i in range(post_template.dislikes):
            dislike_discussion_post(client, new_user(), post_id)

    fake_time.set("2027-01-01T12:00:00Z")
    response = client.get(
        f"/topics/{topic}/most-active",
        headers=cain.get_auth_headers(),
    )

    assert response.status_code == 200
    most_active_post = response.json()
    if winner is not None:
        assert len(most_active_post) == 1
        assert most_active_post[0]["id"] == post_ids[winner]
    else:
        assert len(most_active_post) == 0


def test_get_most_active_discussion_post_encounters_SQLAlchemyError(
    monkeypatch, client, session_frobbers, adam
):
    make_session_method_raise_SQLAlchemyError(
        monkeypatch, session_frobbers, "scalars", "OHNO! &:("
    )

    response = client.get(
        f"/topics/Tech/most-active", headers=adam.get_auth_headers()
    )

    assert response.status_code == 500
    assert "OHNO! &:(" in response.json()["detail"]


def test_discussion_post_survives_new_application(
    app_factory, fake_time, adam
):
    fake_time.set("2026-12-12T23:16:30Z")
    with TestClient(app_factory()) as first:
        response = first.post(
            "/posts",
            headers=adam.get_auth_headers(),
            json={
                "title": "First Post!",
                "body": "Lorem ipsum dolor sit amet, ...",
                "expires_at": "2026-12-12T23:16:31Z",
                "topics": ["Tech"],
            },
        )
        assert response.status_code == 201
        discussion_post = response.json()
    # A second app and new sessions use the same db file within this test.
    with TestClient(app_factory()) as restarted:
        response = restarted.get(
            f"/posts/{discussion_post["id"]}", headers=adam.get_auth_headers()
        )
        assert response.status_code == 200
        assert response.json() == discussion_post
