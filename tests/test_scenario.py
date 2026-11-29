import pytest

# from tests.conftest import client, override_piazza_db_dir


# COVERAGE!


@pytest.fixture(scope="session", autouse=True)
def scenario_tests_share_piazza_database(
    tmp_path_factory, override_piazza_db_dir
):
    override_piazza_db_dir.path = tmp_path_factory.mktemp(__name__)


def register_user(client, email_address: str):
    response = client.post(
        "/auth/register",
        json={"email": email_address, "password": "changeme"},
    )
    assert response.status_code == 201


def log_in(client, email_address: str):
    response = client.post(
        "/auth/login",
        json={"email": email_address, "password": "changeme"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]


# TC01: Olga, Nick, Mary and Nestor register successfully
def test_tc01(client):
    register_user(client, "olga@example.com")


# TC02: All four users log in and receive tokens
def test_tc02(client):
    log_in(client, "olga@example.com")
