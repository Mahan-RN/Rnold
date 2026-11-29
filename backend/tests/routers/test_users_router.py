from typing import Any, cast

import pytest
from dateutil.parser import parse as parse_date
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.models import Role, User
from tests.factory_types import UserMaker
from tests.routers.assertions import assert_forbidden, assert_unauthorized

BASE_URL = "/api/users"
USER_KEYS = {
    "github_id",
    "github_email",
    "username",
    "created_at",
    "last_login",
    "role",
}

AUTH_CLIENTS = ["auth_user_client", "auth_admin_client"]


@pytest.fixture(params=AUTH_CLIENTS)
def auth_client(request: pytest.FixtureRequest) -> TestClient:
    return cast(TestClient, request.getfixturevalue(request.param))


@pytest.fixture(autouse=True)
def setup(make_user: UserMaker) -> None:
    make_user(github_id=-2, username="user 2")
    make_user(github_id=-3, username="user 3", role=Role.ADMIN)
    make_user(github_id=-4, username="user 4", role=Role.ADMIN)


class TestGetUsers:
    ENDPOINT_URL = ""

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.get(BASE_URL + TestGetUsers.ENDPOINT_URL)
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.get(BASE_URL + TestGetUsers.ENDPOINT_URL)
        assert_forbidden(response)

    def test_auth_admin(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.get(BASE_URL + TestGetUsers.ENDPOINT_URL)
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        user_list = cast(list[dict[str, object]], data)
        assert len(user_list) == 4
        for user in user_list:
            _assert_user_response_shape(user)

        assert user_list[0]["github_id"] == -1
        assert user_list[1]["github_id"] == -2
        assert user_list[2]["github_id"] == -3
        assert user_list[3]["github_id"] == -4


class TestGetUser:
    ENDPOINT_URL = "/me"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.get(BASE_URL + TestGetUser.ENDPOINT_URL)
        assert_unauthorized(response)

    def test_auth_user(self, auth_client: TestClient) -> None:
        response = auth_client.get(BASE_URL + TestGetUser.ENDPOINT_URL)
        assert response.status_code == 200
        data = response.json()
        _assert_user_response_shape(data)
        assert data["github_id"] == -1

    def test_user_not_found(
        self, auth_user_client: TestClient, current_user: User, db_session: Session
    ) -> None:
        db_session.delete(current_user)
        db_session.flush()

        response = auth_user_client.get(BASE_URL + TestGetUser.ENDPOINT_URL)
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestDeleteMe:
    ENDPOINT_URL = "/me"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.delete(BASE_URL + TestDeleteMe.ENDPOINT_URL)
        assert_unauthorized(response)

    def test_auth_user(self, auth_client: TestClient, db_session: Session) -> None:
        response = auth_client.delete(BASE_URL + TestDeleteMe.ENDPOINT_URL)
        assert response.status_code == status.HTTP_204_NO_CONTENT

        db_session.rollback()  # Only committed changes survive
        assert db_session.get(User, -1) is None
        assert db_session.get(User, -2) is not None

    def test_user_not_found(
        self, auth_user_client: TestClient, current_user: User, db_session: Session
    ) -> None:
        db_session.delete(current_user)
        db_session.flush()

        response = auth_user_client.delete(BASE_URL + TestDeleteMe.ENDPOINT_URL)
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_last_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        _remove_other_admins(db_session)

        response = auth_admin_client.delete(BASE_URL + TestDeleteMe.ENDPOINT_URL)
        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert response.json()["detail"] == "Last admin cannot be deleted"
        assert db_session.get(User, -1) is not None


class TestUpdateUsername:
    ENDPOINT_URL = "/me"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.patch(
            BASE_URL + TestUpdateUsername.ENDPOINT_URL, json={"username": "new"}
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_client: TestClient, db_session: Session) -> None:
        response = auth_client.patch(
            BASE_URL + TestUpdateUsername.ENDPOINT_URL, json={"username": "new"}
        )
        assert response.status_code == 200
        data = response.json()
        _assert_user_response_shape(data)
        assert data["github_id"] == -1
        assert data["username"] == "new"

        db_session.rollback()  # Only committed changes survive
        user = db_session.get(User, -1)
        assert user is not None
        assert user.username == "new"

    def test_user_not_found(
        self, auth_user_client: TestClient, current_user: User, db_session: Session
    ) -> None:
        db_session.delete(current_user)
        db_session.flush()

        response = auth_user_client.patch(
            BASE_URL + TestUpdateUsername.ENDPOINT_URL, json={"username": "new"}
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestUpdateUserRole:
    ENDPOINT_URL = "/{github_id}/role"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.patch(
            BASE_URL + TestUpdateUserRole.ENDPOINT_URL.format(github_id=-2),
            json={"role": Role.ADMIN},
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.patch(
            BASE_URL + TestUpdateUserRole.ENDPOINT_URL.format(github_id=-1),
            json={"role": Role.ADMIN},
        )
        assert_forbidden(response)

    def test_auth_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.patch(
            BASE_URL + TestUpdateUserRole.ENDPOINT_URL.format(github_id=-2),
            json={"role": Role.ADMIN},
        )
        assert response.status_code == 200
        data = response.json()
        _assert_user_response_shape(data)
        assert data["github_id"] == -2
        assert data["role"] == Role.ADMIN

        db_session.rollback()  # Only committed changes survive
        user = db_session.get(User, -2)
        assert user is not None
        assert user.role == Role.ADMIN

    def test_user_not_found(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.patch(
            BASE_URL + TestUpdateUserRole.ENDPOINT_URL.format(github_id=-99),
            json={"role": Role.ADMIN},
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_missing_role(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.patch(
            BASE_URL + TestUpdateUserRole.ENDPOINT_URL.format(github_id=-2), json={}
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_last_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        _remove_other_admins(db_session)

        response = auth_admin_client.patch(
            BASE_URL + TestUpdateUserRole.ENDPOINT_URL.format(github_id=-1),
            json={"role": Role.USER},
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN

        db_session.rollback()
        assert db_session.get_one(User, -1).role == Role.ADMIN


class TestDeleteUser:
    ENDPOINT_URL = "/{github_id}"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.delete(
            BASE_URL + TestDeleteUser.ENDPOINT_URL.format(github_id=-2)
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.delete(
            BASE_URL + TestDeleteUser.ENDPOINT_URL.format(github_id=-2)
        )
        assert_forbidden(response)

    def test_auth_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.delete(
            BASE_URL + TestDeleteUser.ENDPOINT_URL.format(github_id=-2)
        )
        assert response.status_code == status.HTTP_204_NO_CONTENT

        db_session.rollback()  # Only committed changes survive
        assert db_session.get(User, -2) is None

    def test_user_not_found(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.delete(
            BASE_URL + TestDeleteUser.ENDPOINT_URL.format(github_id=-99)
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_last_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        _remove_other_admins(db_session)

        response = auth_admin_client.delete(
            BASE_URL + TestDeleteUser.ENDPOINT_URL.format(github_id=-1)
        )
        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert response.json()["detail"] == "Last admin cannot be deleted"


## Private Helpers


def _remove_other_admins(db_session: Session) -> None:
    for github_id in (-3, -4):
        db_session.delete(db_session.get_one(User, github_id))
    db_session.commit()


def _assert_user_response_shape(user_dict: dict[Any, Any]) -> None:

    assert isinstance(user_dict, dict)
    user_dict = cast(dict[str, object], user_dict)
    assert set(user_dict.keys()) == USER_KEYS
    assert isinstance(user_dict["github_id"], int)
    assert isinstance(user_dict["github_email"], str)
    assert isinstance(user_dict["username"], str)

    assert isinstance(user_dict["created_at"], str)
    parse_date(user_dict["created_at"], yearfirst=True)

    assert isinstance(user_dict["last_login"], str)
    parse_date(user_dict["last_login"], yearfirst=True)

    assert user_dict["role"] in Role
