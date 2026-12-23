from member1_auth.user_repository import get_user_by_username


def test_get_user_by_username_uses_shared_database(app):
    with app.app_context():
        user = get_user_by_username(" admin ")

    assert user is not None
    assert user.username == "admin"
    assert user.is_active is True
    assert user.role == "admin"
