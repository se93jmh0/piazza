import random
from dataclasses import dataclass
from typing import Final, Optional

import pytest

# COVERAGE!


@dataclass
class User:
    email_address: str


Olga: Final[User] = User("olga@example.org")
Nick: Final[User] = User("nick@example.net")
Mary: Final[User] = User("mary@example.com")
Nestor: Final[User] = User("nestor@example.net")


class TestScenario:
    # This is maybe a tad wasteful, but it ensures that it doesn't matter what
    # order pytest decides to run the tests in (which doesn't seem to be well-
    # defined, and can even be randomized, e.g., by the pytest-random-order
    # plugin).
    @pytest.fixture(autouse=True)
    def __testcase_setup(self, request, client, fake_time):
        self.__client = client
        self.__fake_time = fake_time

        self.__fake_time.set("2026-12-02T19:27:16Z")

        testcase_function_names = {}
        my_ordinal = 0
        for attribute in dir(self):
            if attribute.startswith("test_tc"):
                ordinal = int(attribute.replace("test_tc", ""))
                if attribute == request.node.name:
                    my_ordinal = ordinal
                testcase_function_names[ordinal] = attribute
        for i in range(1, my_ordinal):
            getattr(self, testcase_function_names[i])()

    def __register_user(self, user: User):
        response = self.__client.post(
            "/auth/register",
            json={"email": user.email_address, "password": "hunter2"},
        )
        return response

    def __log_in_user(self, user: User):
        response = self.__client.post(
            "/auth/login",
            json={"email": user.email_address, "password": "hunter2"},
        )
        return response

    def __get_jwt(self, user: Optional[User] = None):
        if user is Olga:
            return self.__olga_jwt
        elif user is Nick:
            return self.__nick_jwt
        elif user is Mary:
            return self.__mary_jwt
        elif user is Nestor:
            return self.__nestor_jwt
        else:
            return random.choice(
                (
                    self.__olga_jwt,
                    self.__nick_jwt,
                    self.__mary_jwt,
                    self.__nestor_jwt,
                )
            )

    def __create_discussion_post(
        self,
        user: User,
        topic: str,
        expires_at: str,
        title: str = "Discussion Post Title",
        body: str = "Lorem ipsum dolor sit amet, ...",
    ):
        jwt = self.__get_jwt(user)
        response = self.__client.post(
            "/posts",
            headers={"Authorization": f"Bearer {jwt}"},
            json={
                "topics": [topic],
                "expires_at": expires_at,
                "title": title,
                "body": body,
            },
        )
        return response

    def __assert_created_and_get_post_id(self, response):
        assert response.status_code == 201
        return response.json()["id"]

    def __get_discussion_post(self, post_id: int, user: Optional[User] = None):
        jwt = self.__get_jwt(user)
        response = self.__client.get(
            f"/posts/{post_id}", headers={"Authorization": f"Bearer {jwt}"}
        )
        return response

    def __get_discussion_posts(
        self,
        topic: str = "",
        status: str = "",
        user: Optional[User] = None,
    ):
        jwt = self.__get_jwt(user)
        query = None
        if topic and status:
            query = f"topic={topic}&status={status}"
        elif topic:
            query = f"topic={topic}"
        elif status:
            query = f"status={status}"
        response = self.__client.get(
            f"/posts?{query}" if query else "/posts",
            headers={"Authorization": f"Bearer {jwt}"},
        )
        return response

    def __like_discussion_post(self, user: User, post_id: int):
        jwt = self.__get_jwt(user)
        response = self.__client.put(
            f"/posts/{post_id}/reaction",
            headers={"Authorization": f"Bearer {jwt}"},
            json={"value": "like"},
        )
        return response

    def __dislike_discussion_post(self, user: User, post_id: int):
        jwt = self.__get_jwt(user)
        response = self.__client.put(
            f"/posts/{post_id}/reaction",
            headers={"Authorization": f"Bearer {jwt}"},
            json={"value": "dislike"},
        )
        return response

    def __comment_discussion_post(
        self,
        user: User,
        post_id: int,
        body: str = "Lorem ipsum dolor sit amet, ...",
    ):
        jwt = self.__get_jwt(user)
        response = self.__client.post(
            f"/posts/{post_id}/comments",
            headers={"Authorization": f"Bearer {jwt}"},
            json={
                "body": body,
            },
        )
        return response

    # TC01: Olga, Nick, Mary and Nestor register successfully
    def test_tc01(self):
        assert self.__register_user(Olga).status_code == 201
        assert self.__register_user(Nick).status_code == 201
        assert self.__register_user(Mary).status_code == 201
        assert self.__register_user(Nestor).status_code == 201

    # TC02: All four users log in and receive tokens
    def test_tc02(self):
        def assert_ok_and_get_jwt(response):
            assert response.status_code == 200
            return response.json()["access_token"]

        self.__olga_jwt = assert_ok_and_get_jwt(self.__log_in_user(Olga))
        self.__nick_jwt = assert_ok_and_get_jwt(self.__log_in_user(Nick))
        self.__mary_jwt = assert_ok_and_get_jwt(self.__log_in_user(Mary))
        self.__nestor_jwt = assert_ok_and_get_jwt(self.__log_in_user(Nestor))

    # TC03: Olga’s request without a token is rejected
    def test_tc03(self):
        # Since the user is determined from the bearer token, we can't really
        # do this as Olga specifically.
        response = self.__client.get("/posts")
        assert response.status_code == 401

    # TC04: Olga creates a Tech post with an expiry timestamp
    def test_tc04(self):
        self.__olga_tech_post = self.__assert_created_and_get_post_id(
            self.__create_discussion_post(
                Olga,
                topic="Tech",
                expires_at=self.__fake_time.now(add_seconds=1),
            )
        )

    # TC05: Nick creates another Tech post
    def test_tc05(self):
        self.__nick_tech_post = self.__assert_created_and_get_post_id(
            self.__create_discussion_post(
                Nick,
                topic="Tech",
                expires_at=self.__fake_time.now(add_seconds=1),
            )
        )

    # TC06: Mary creates another Tech post
    def test_tc06(self):
        self.__mary_tech_post = self.__assert_created_and_get_post_id(
            self.__create_discussion_post(
                Mary,
                topic="Tech",
                expires_at=self.__fake_time.now(add_seconds=1),
            )
        )

    # TC07: Tech browsing returns three posts with no initial reactions or
    #       comments
    def test_tc07(self):
        response = self.__get_discussion_posts(topic="Tech")
        assert response.status_code == 200
        posts = response.json()
        assert len(posts) == 3
        for post in posts:
            assert post["likes"] == 0
            assert post["dislikes"] == 0
            assert len(post["comments"]) == 0

    # TC08: Nick and Olga like Mary’s post
    def test_tc08(self):
        assert (
            self.__like_discussion_post(
                Nick, self.__mary_tech_post
            ).status_code
            == 200
        )
        assert (
            self.__like_discussion_post(
                Olga, self.__mary_tech_post
            ).status_code
            == 200
        )

    # TC09: Nestor likes Nick’s post and dislikes Mary’s post
    def test_tc09(self):
        assert (
            self.__like_discussion_post(
                Nestor, self.__nick_tech_post
            ).status_code
            == 200
        )
        assert (
            self.__dislike_discussion_post(
                Nestor, self.__mary_tech_post
            ).status_code
            == 200
        )

    # TC10: Counts show Mary with two likes and one dislike, and Nick with one
    #       like
    def test_tc10(self):
        response = self.__get_discussion_post(self.__mary_tech_post)
        assert response.status_code == 200
        assert response.json()["likes"] == 2
        assert response.json()["dislikes"] == 1
        response = self.__get_discussion_post(self.__nick_tech_post)
        assert response.status_code == 200
        assert response.json()["likes"] == 1
        assert response.json()["dislikes"] == 0

    # TC11: Mary’s attempt to like her own post is rejected
    def test_tc11(self):
        assert (
            self.__like_discussion_post(
                Mary, self.__mary_tech_post
            ).status_code
            == 403
        )

    # TC12: Nick and Olga each add at least two comments to Mary’s post
    def test_tc12(self):
        assert (
            self.__comment_discussion_post(
                Nick, self.__mary_tech_post
            ).status_code
            == 201
        )
        assert (
            self.__comment_discussion_post(
                Nick, self.__mary_tech_post
            ).status_code
            == 201
        )
        assert (
            self.__comment_discussion_post(
                Olga, self.__mary_tech_post
            ).status_code
            == 201
        )
        assert (
            self.__comment_discussion_post(
                Olga, self.__mary_tech_post
            ).status_code
            == 201
        )

    # TC13: Browsing returns the correct reaction counts and comments
    def test_tc13(self):
        response = self.__get_discussion_posts()
        assert response.status_code == 200
        posts = response.json()
        posts = {post["id"]: post for post in response.json()}
        assert len(posts) == 3
        post = posts[self.__mary_tech_post]
        assert len(post["comments"]) == 4
        assert post["likes"] == 2
        assert post["dislikes"] == 1
        post = posts[self.__nick_tech_post]
        assert len(post["comments"]) == 0
        assert post["likes"] == 1
        assert post["dislikes"] == 0
        post = posts[self.__olga_tech_post]
        assert len(post["comments"]) == 0
        assert post["likes"] == 0
        assert post["dislikes"] == 0

    # TC14: Nestor creates a Health post
    def test_tc14(self):
        self.__nestor_health_post = self.__assert_created_and_get_post_id(
            self.__create_discussion_post(
                Nestor,
                topic="Health",
                expires_at=self.__fake_time.now(add_seconds=1),
            )
        )

    # TC15: Health browsing returns the appropriate Health post
    def test_tc15(self):
        response = self.__get_discussion_posts(topic="Health")
        assert response.status_code == 200
        posts = response.json()
        assert len(posts) == 1
        assert posts[0]["id"] == self.__nestor_health_post

    # TC16: Mary comments on Nestor’s live Health post
    def test_tc16(self):
        assert (
            self.__comment_discussion_post(
                Mary, self.__nestor_health_post
            ).status_code
            == 201
        )

    # TC17: Mary’s attempted reaction after its expiry is rejected
    def test_tc17(self):
        self.__fake_time.set(self.__fake_time.now(add_seconds=1))
        assert (
            self.__like_discussion_post(
                Mary, self.__nestor_health_post
            ).status_code
            == 409
        )

    # TC18: The expired Health post remains readable with its existing comment
    def test_tc18(self):
        response = self.__get_discussion_posts()
        assert response.status_code == 200
        posts = response.json()
        posts = {post["id"]: post for post in response.json()}
        assert len(posts) == 4
        post = posts[self.__nestor_health_post]
        assert len(post["comments"]) == 1

    # TC19: Expired-post browsing for Sport returns an empty list when none
    #       exist
    def test_tc19(self):
        response = self.__get_discussion_posts(topic="Sport", status="Expired")
        assert response.status_code == 200
        posts = response.json()
        assert len(posts) == 0

    # TC20: Mary’s post is the most-active Tech post while the relevant Tech
    #       posts remain live
    def test_tc20(self):
        jwt = self.__get_jwt()
        self.__fake_time.set(self.__fake_time.now(add_seconds=-1))
        response = self.__client.get(
            f"/topics/Tech/most-active",
            headers={"Authorization": f"Bearer {jwt}"},
        )
        assert response.status_code == 200
        assert len(response.json()) == 1
        assert response.json()[0]["id"] == self.__mary_tech_post
        self.__fake_time.set(self.__fake_time.now(add_seconds=1))
        response = self.__client.get(
            f"/topics/Tech/most-active",
            headers={"Authorization": f"Bearer {jwt}"},
        )
        assert response.status_code == 200
        assert len(response.json()) == 0
