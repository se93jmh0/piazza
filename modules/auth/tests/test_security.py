import os
from datetime import datetime, timedelta, timezone
from importlib import reload
from unittest.mock import create_autospec

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from database import get_db
from tests.conftest import app_factory, client, fake_time, session_frobbers

from .. import models, security
from ..security import (
    create_access_token,
    get_current_user,
    hash_password,
    verify_password,
)


def test_JWT_SECRET_paranoia(monkeypatch):
    orig_jwt_secret = os.environ["JWT_SECRET"]
    os.environ["JWT_SECRET"] = "4"
    try:
        with pytest.raises(RuntimeError):
            reload(security)
    finally:
        os.environ["JWT_SECRET"] = orig_jwt_secret
        reload(security)


def test_hash_password_and_verify_password_cycle():
    hashed = hash_password("hunter2")

    # Make sure that our hash isn't _completely_ braindead.
    assert hashed != "hunter2"

    assert verify_password("hunter2", hashed)
    # Make sure that verify_password doesn't say yes to everything.
    assert not verify_password("hunter2s", hashed)


def test_get_current_user_happy_path():
    credentials = create_autospec(
        HTTPAuthorizationCredentials, spec_set=False, instance=True
    )
    session = create_autospec(Session, spec_set=True, instance=True)
    mock_user = create_autospec(models.User, spec_set=True, instance=True)
    mock_user.email = "user@example.com"
    session.query.return_value.filter.return_value.first.return_value = (
        mock_user
    )
    tomorrow = datetime.now(timezone.utc) + timedelta(days=1)
    payload = {"sub": "user@example.com", "exp": tomorrow}
    credentials.credentials = jwt.encode(
        payload, security.SECRET_KEY, algorithm=security.ALGORITHM
    )

    user = get_current_user(credentials, session)

    assert user.email == "user@example.com"


def test_get_current_user_empty_subject():
    credentials = create_autospec(
        HTTPAuthorizationCredentials, spec_set=False, instance=True
    )
    session = create_autospec(Session, spec_set=True, instance=True)
    credentials.credentials = create_access_token({"sub": ""})

    with pytest.raises(HTTPException) as exc_info:
        get_current_user(credentials, session)

    assert exc_info.value.status_code == 401


def test_get_current_user_expired_jwt():
    credentials = create_autospec(
        HTTPAuthorizationCredentials, spec_set=False, instance=True
    )
    session = create_autospec(Session, spec_set=True, instance=True)
    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    payload = {"sub": "user@example.com", "exp": yesterday}
    credentials.credentials = jwt.encode(
        payload, security.SECRET_KEY, algorithm=security.ALGORITHM
    )

    with pytest.raises(HTTPException) as exc_info:
        get_current_user(credentials, session)

    assert exc_info.value.status_code == 401


def test_get_current_user_unknown_subject():
    credentials = create_autospec(
        HTTPAuthorizationCredentials, spec_set=False, instance=True
    )
    credentials.credentials = create_access_token(
        {"sub": "donotreply@example.com"}
    )
    session = create_autospec(Session, spec_set=True, instance=True)
    mock_user = create_autospec(models.User, spec_set=True, instance=True)
    mock_user.email = "user@example.com"
    session.query.return_value.filter.return_value.first.return_value = None

    with pytest.raises(HTTPException) as exc_info:
        user = get_current_user(credentials, session)

    assert exc_info.value.status_code == 401
    assert "User not found" in str(exc_info)
