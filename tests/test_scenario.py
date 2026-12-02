from dataclasses import dataclass
from typing import Final

import pytest

# COVERAGE!


@dataclass
class User:
    email_address: str


Olga: Final[User] = User("olga@example.com.tesrt.athever")


class TestScenario:
    # This is maybe a tad wasteful, but it ensures that it doesn't matter what
    # order pytest decides to run the tests in (which doesn't seem to be well-
    # defined, and can even be randomized, e.g., by the pytest-random-order
    # plugin).
    @pytest.fixture(autouse=True)
    def __run_upstream_testcases(self, request, client):
        testcase_function_names = {}
        my_ordinal = 0
        for attribute in dir(self):
            if attribute.startswith("test_tc"):
                ordinal = int(attribute.replace("test_tc", ""))
                if attribute == request.node.name:
                    my_ordinal = ordinal
                testcase_function_names[ordinal] = attribute

        for i in range(1, my_ordinal):
            getattr(self, testcase_function_names[i])(client)

    def __register_user(self, client, user: User):
        response = client.post(
            "/auth/register",
            json={"email": user.email_address, "password": "hunter2"},
        )
        assert response.status_code == 201

    def __log_in_user(self, client, user: User):
        response = client.post(
            "/auth/login",
            json={"email": user.email_address, "password": "hunter2"},
        )
        assert response.status_code == 200
        return response.json()["access_token"]

    # TC01: Olga, Nick, Mary and Nestor register successfully
    def test_tc01(self, client):
        assert False

    # TC02: All four users log in and receive tokens
    def test_tc02(self, client):
        assert False

    # TC03: Olga’s request without a token is rejected
    def test_tc03(self, client):
        assert False

    # TC04: Olga creates a Tech post with an expiry timestamp
    def test_tc04(self, client):
        assert False

    # TC05: Nick creates another Tech post
    def test_tc05(self, client):
        assert False

    # TC06: Mary creates another Tech post
    def test_tc06(self, client):
        assert False

    # TC07: Tech browsing returns three posts with no initial reactions or
    #       comments
    def test_tc07(self, client):
        assert False

    # TC08: Nick and Olga like Mary’s post
    def test_tc08(self, client):
        assert False

    # TC09: Nestor likes Nick’s post and dislikes Mary’s post
    def test_tc09(self, client):
        assert False

    # TC10: Counts show Mary with two likes and one dislike, and Nick with one
    #       like
    def test_tc10(self, client):
        assert False

    # TC11: Mary’s attempt to like her own post is rejected
    def test_tc11(self, client):
        assert False

    # TC12: Nick and Olga each add at least two comments to Mary’s post
    def test_tc12(self, client):
        assert False

    # TC13: Browsing returns the correct reaction counts and comments
    def test_tc13(self, client):
        assert False

    # TC14: Nestor creates a Health post
    def test_tc14(self, client):
        assert False

    # TC15: Health browsing returns the appropriate Health post
    def test_tc15(self, client):
        assert False

    # TC16: Mary comments on Nestor’s live Health post
    def test_tc16(self, client):
        assert False

    # TC17: Mary’s attempted reaction after its expiry is rejected
    def test_tc17(self, client):
        assert False

    # TC18: The expired Health post remains readable with its existing comment
    def test_tc18(self, client):
        assert False

    # TC19: Expired-post browsing for Sport returns an empty list when none
    #       exist
    def test_tc19(self, client):
        assert False

    # TC20: Mary’s post is the most-active Tech post while the relevant Tech
    #       posts remain live
    def test_tc20(self, client):
        assert False
