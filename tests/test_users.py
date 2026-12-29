import pytest

from app.user_service import UserService
from app.security import hash_password, verify_password


@pytest.fixture
def user_service(tmp_path):

    db_path = tmp_path / "test_media_review.db"
    return UserService(db_path=db_path)



def test_create_user(user_service):
    user_id = user_service.create_user(
        "alice",
        "SecurePass123!"
    )

    user = user_service.get_user(user_id)

    assert user is not None
    assert user["username"] == "alice"
    assert user["user_id"] == user_id



def test_duplicate_username_is_rejected(user_service):
    user_service.create_user("alice","SecurePass123!")

    with pytest.raises(ValueError, match="Already exists!"):
        user_service.create_user("alice","AnotherPass123!")



def test_username_is_case_insensitive(user_service):
    user_service.create_user("Alice", "SecurePass123!")

    with pytest.raises(ValueError, match="already exists"):
        user_service.create_user("alice", "AnotherPass123!")



def test_empty_username_is_rejected(user_service):
    with pytest.raises(ValueError, match="cannot be empty"):
        user_service.create_user("   ", "SecurePass123!")



def test_short_password_is_rejected(user_service):
    with pytest.raises(ValueError, match="at least 8 characters"):
        user_service.create_user("alice", "short")



def test_list_users(user_service):
    user_service.create_user("alice", "SecurePass123!")
    user_service.create_user("bob", "SecurePass456!")

    users = user_service.list_users()

    assert len(users) == 2
    assert [user["username"] for user in users] == [
        "alice",
        "bob"
    ]



def test_unknown_user_returns_none(user_service):
    assert user_service.get_user(9999) is None



def test_password_hashing():
    password = "SecurePass123!"

    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash

    assert verify_password(password, first_hash)
    assert not verify_password("WrongPassword123!", first_hash)



def test_password_hash_is_not_returned(user_service):
    user_id = user_service.create_user(
        "alice",
        "SecurePass123!"
    )

    user = user_service.get_user(user_id)

    assert "password_hash" not in user