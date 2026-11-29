from urllib.parse import parse_qs, urlparse

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from httpx2 import Response
from sqlalchemy.orm import Session

from src.exceptions.github_oauth_exceptions import GithubOAuthError
from src.models import User
from src.services import github_oauth
from src.services.github_oauth import GithubProfile
from tests.routers.assertions import assert_unauthorized

BASE_URL = "/api/auth/github"
ME_URL = "/api/users/me"

PROFILE = GithubProfile(github_id=42, username="octocat", email="octocat@email.com")


@pytest.fixture(autouse=True)
def fake_github(monkeypatch: pytest.MonkeyPatch) -> None:
    def _exchange_code_for_token(code: str) -> str:
        return "token"

    def _fetch_github_profile(access_token: str) -> GithubProfile:
        return PROFILE

    monkeypatch.setattr(
        github_oauth, "exchange_code_for_token", _exchange_code_for_token
    )
    monkeypatch.setattr(github_oauth, "fetch_github_profile", _fetch_github_profile)


class TestGithubLogin:
    ENDPOINT_URL = "/login"

    def test_redirects_to_github(self, unauth_client: TestClient) -> None:
        response = unauth_client.get(
            BASE_URL + TestGithubLogin.ENDPOINT_URL, follow_redirects=False
        )
        assert response.status_code == status.HTTP_307_TEMPORARY_REDIRECT
        location = response.headers["location"]
        assert location.startswith(github_oauth.GITHUB_AUTHORIZE_URL)
        assert parse_qs(urlparse(location).query)["state"][0]


class TestGithubCallback:
    ENDPOINT_URL = "/callback"

    def test_logs_user_in(self, unauth_client: TestClient, db_session: Session) -> None:
        response = _login(unauth_client)
        assert response.status_code == status.HTTP_303_SEE_OTHER
        assert response.headers["location"] == "/"

        db_session.rollback()  # Only committed changes survive
        assert db_session.get_one(User, 42).username == "octocat"

        me = unauth_client.get(ME_URL)
        assert me.status_code == 200
        assert me.json()["github_id"] == 42

    def test_missing_state(self, unauth_client: TestClient) -> None:
        response = unauth_client.get(
            BASE_URL + TestGithubCallback.ENDPOINT_URL,
            params={"code": "code", "state": "state"},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["detail"] == "invalid oauth state"

    def test_wrong_state(self, unauth_client: TestClient) -> None:
        unauth_client.get(
            BASE_URL + TestGithubLogin.ENDPOINT_URL, follow_redirects=False
        )
        response = unauth_client.get(
            BASE_URL + TestGithubCallback.ENDPOINT_URL,
            params={"code": "code", "state": "wrong"},
        )
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["detail"] == "invalid oauth state"

    def test_github_error(
        self, unauth_client: TestClient, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def _raise(code: str) -> str:
            raise GithubOAuthError("bad code")

        monkeypatch.setattr(github_oauth, "exchange_code_for_token", _raise)

        response = _login(unauth_client)
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert response.json()["detail"] == "bad code"

    def test_deleted_user_session(
        self, unauth_client: TestClient, db_session: Session
    ) -> None:
        _login(unauth_client)
        db_session.delete(db_session.get_one(User, 42))
        db_session.commit()

        assert_unauthorized(unauth_client.get(ME_URL))


class TestGithubLogout:
    ENDPOINT_URL = "/logout"

    def test_logs_user_out(self, unauth_client: TestClient) -> None:
        _login(unauth_client)

        response = unauth_client.post(BASE_URL + TestGithubLogout.ENDPOINT_URL)
        assert response.status_code == status.HTTP_204_NO_CONTENT
        assert_unauthorized(unauth_client.get(ME_URL))


## Private Helpers


def _login(client: TestClient) -> Response:
    login = client.get(BASE_URL + TestGithubLogin.ENDPOINT_URL, follow_redirects=False)
    state = parse_qs(urlparse(login.headers["location"]).query)["state"][0]
    return client.get(
        BASE_URL + TestGithubCallback.ENDPOINT_URL,
        params={"code": "code", "state": state},
        follow_redirects=False,
    )
