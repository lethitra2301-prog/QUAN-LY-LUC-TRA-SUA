
import pytest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

from member1_auth.models import User
from member1_auth.auth_service import (
    authenticate_user,
    InvalidCredentialsError,
    AccountLockedError,
)


def create_test_user(active=True):
    return User(
        id=1,
        username="test_user",
        password_hash=generate_password_hash("Test@123"),
        full_name="Test User",
        role="staff",
        is_active=active
    )


def test_authenticate_user_success():
    user = create_test_user()

    with patch(
        "member1_auth.auth_service.get_user_by_username",
        return_value=user
    ):
        result = authenticate_user("test_user", "Test@123")

    assert result is user


def test_authenticate_user_not_found():
    with patch(
        "member1_auth.auth_service.get_user_by_username",
        return_value=None
    ):
        with pytest.raises(InvalidCredentialsError):
            authenticate_user("unknown_user", "Test@123")


def test_authenticate_user_wrong_password():
    user = create_test_user()

    with patch(
        "member1_auth.auth_service.get_user_by_username",
        return_value=user
    ):
        with pytest.raises(InvalidCredentialsError):
            authenticate_user("test_user", "Wrong@123")


def test_authenticate_user_inactive():
    user = create_test_user(active=False)

    with patch(
        "member1_auth.auth_service.get_user_by_username",
        return_value=user
    ):
        with pytest.raises(AccountLockedError):
            authenticate_user("test_user", "Test@123")


def test_authenticate_user_empty_username():
    with pytest.raises(InvalidCredentialsError):
        authenticate_user("", "Test@123")


def test_authenticate_user_empty_password():
    with pytest.raises(InvalidCredentialsError):
        authenticate_user("test_user", "")