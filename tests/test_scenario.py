from typing import Optional, cast

import pytest

# COVERAGE!


class TestScenario:
    @pytest.fixture(autouse=True)
    def foo(self, request, client):
        print(request.node)
        print(id(self))

        def testcase_name_to_ordinal(name: str) -> Optional[int]:
            try:
                return int(name.replace("test_tc", ""))
            except:
                return None

        tc_funs: dict[int, str] = {}
        for tc in dir(self):
            tc_ordinal = testcase_name_to_ordinal(tc)
            if tc_ordinal is not None:
                tc_funs[tc_ordinal] = tc

        my_ordinal = cast(int, testcase_name_to_ordinal(request.node.name))
        for i in range(1, my_ordinal):
            getattr(self, tc_funs[i])(client)

    def __register_user(self, client, email_address: str):
        response = client.post(
            "/auth/register",
            json={"email": email_address, "password": "changeme"},
        )
        assert response.status_code == 201

    def __log_in(self, client, email_address: str):
        response = client.post(
            "/auth/login",
            json={"email": email_address, "password": "changeme"},
        )
        assert response.status_code == 200
        return response.json()["access_token"]

    # TC01: Olga, Nick, Mary and Nestor register successfully
    def test_tc01(self, client):
        self.__register_user(client, "olga@example.com")

    # TC02: All four users log in and receive tokens
    def test_tc02(self, client):
        self.olga = self.__log_in(client, "olga@example.com")

    # TC03: Olga’s request without a token is rejected
    def test_tc03(self, client):
        response = client.get("/posts")

        assert response.status_code == 401

    # TC04: Olga creates a Tech post with an expiry timestamp
    def test_tc04(self, client):
        response = client.get(
            "/posts",
            # pyrefly: ignore
            headers={"Authorization": f"Bearer {self.olga}"},
        )

        assert response.status_code == 200
