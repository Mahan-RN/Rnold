from typing import Any, cast

import pytest
from dateutil.parser import parse as parse_date
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.models import Submission
from tests.factory_types import ProblemMaker, SubmissionMaker, TopicMaker, UserMaker
from tests.routers.assertions import assert_forbidden, assert_unauthorized

BASE_URL = "/api/submissions"
AUTH_CLIENTS = ["auth_user_client", "auth_admin_client"]
SUBMISSION_KEYS = {"id", "user_id", "problem_id", "accepted", "created_at"}


@pytest.fixture(params=AUTH_CLIENTS)
def auth_client(
    request: pytest.FixtureRequest,
    make_submission: SubmissionMaker,
    db_session: Session,
) -> TestClient:
    client = cast(TestClient, request.getfixturevalue(request.param))
    # The current user (-1) only exists once its client fixture has created it
    make_submission(user_id=-1, problem_id=1, accepted=False)
    make_submission(user_id=-1, problem_id=1, accepted=True)
    make_submission(user_id=-1, problem_id=2, accepted=False)
    db_session.commit()
    return client


@pytest.fixture(autouse=True)
def setup(
    make_topic: TopicMaker,
    make_problem: ProblemMaker,
    make_user: UserMaker,
    make_submission: SubmissionMaker,
) -> None:
    make_topic()
    make_problem(title="problem 1")
    make_problem(title="problem 2")
    make_user(github_id=-2, username="user 2")
    make_submission(user_id=-2, problem_id=2, accepted=True)
    make_submission(user_id=-2, problem_id=1, accepted=False)


class TestGetSubmissions:
    ENDPOINT_URL = ""

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.get(BASE_URL + TestGetSubmissions.ENDPOINT_URL)
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.get(BASE_URL + TestGetSubmissions.ENDPOINT_URL)
        assert_forbidden(response)

    def test_auth_admin(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.get(BASE_URL + TestGetSubmissions.ENDPOINT_URL)
        assert response.status_code == 200
        data = response.json()
        for submission in data:
            _assert_submission_response_shape(submission)
        assert {submission["id"] for submission in data} == {1, 2}


class TestGetCompletedProblems:
    ENDPOINT_URL = "/accepted"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.get(BASE_URL + TestGetCompletedProblems.ENDPOINT_URL)
        assert_unauthorized(response)

    def test_auth_user(self, auth_client: TestClient) -> None:
        response = auth_client.get(BASE_URL + TestGetCompletedProblems.ENDPOINT_URL)
        assert response.status_code == 200
        assert response.json() == [1]


class TestGetProblemStatus:
    ENDPOINT_URL = "/{problem_id}/me"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.get(
            BASE_URL + TestGetProblemStatus.ENDPOINT_URL.format(problem_id=1)
        )
        assert_unauthorized(response)

    @pytest.mark.parametrize(("problem_id", "expected"), [(1, True), (2, False)])
    def test_auth_user(
        self, auth_client: TestClient, problem_id: int, expected: bool
    ) -> None:
        response = auth_client.get(
            BASE_URL + TestGetProblemStatus.ENDPOINT_URL.format(problem_id=problem_id)
        )
        assert response.status_code == 200
        assert response.json() is expected


class TestGetSubmission:
    ENDPOINT_URL = "/{submission_id}"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.get(
            BASE_URL + TestGetSubmission.ENDPOINT_URL.format(submission_id=1)
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.get(
            BASE_URL + TestGetSubmission.ENDPOINT_URL.format(submission_id=1)
        )
        assert_forbidden(response)

    def test_auth_admin(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.get(
            BASE_URL + TestGetSubmission.ENDPOINT_URL.format(submission_id=1)
        )
        assert response.status_code == 200
        data = response.json()
        _assert_submission_response_shape(data)
        assert data["id"] == 1
        assert data["user_id"] == -2
        assert data["problem_id"] == 2
        assert data["accepted"] is True

    def test_submission_not_found(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.get(
            BASE_URL + TestGetSubmission.ENDPOINT_URL.format(submission_id=99)
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestAddSubmission:
    ENDPOINT_URL = ""

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.post(
            BASE_URL + TestAddSubmission.ENDPOINT_URL,
            json={"problem_id": 2, "accepted": True},
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_client: TestClient, db_session: Session) -> None:
        response = auth_client.post(
            BASE_URL + TestAddSubmission.ENDPOINT_URL,
            # user_id is not part of the request and must be ignored
            json={"problem_id": 2, "accepted": True, "user_id": -2},
        )
        assert response.status_code == 200
        data = response.json()
        _assert_submission_response_shape(data)
        assert data["id"] == 6
        assert data["user_id"] == -1
        assert data["problem_id"] == 2
        assert data["accepted"] is True

        db_session.rollback()  # Only committed changes survive
        assert db_session.get_one(Submission, 6).user_id == -1

    def test_problem_not_found(self, auth_client: TestClient) -> None:
        response = auth_client.post(
            BASE_URL + TestAddSubmission.ENDPOINT_URL,
            json={"problem_id": 99, "accepted": True},
        )
        assert response.status_code == status.HTTP_409_CONFLICT


class TestDeleteUserSubmissions:
    ENDPOINT_URL = "/me"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.delete(
            BASE_URL + TestDeleteUserSubmissions.ENDPOINT_URL
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_client: TestClient, db_session: Session) -> None:
        response = auth_client.delete(BASE_URL + TestDeleteUserSubmissions.ENDPOINT_URL)
        assert response.status_code == status.HTTP_204_NO_CONTENT

        db_session.rollback()  # Only committed changes survive
        user_ids = db_session.scalars(select(Submission.user_id)).all()
        assert user_ids == [-2, -2]


## Private Helpers


def _assert_submission_response_shape(submission: dict[str, Any]) -> None:
    assert set(submission.keys()) == SUBMISSION_KEYS
    assert isinstance(submission["id"], int)
    assert isinstance(submission["user_id"], int)
    assert isinstance(submission["problem_id"], int)
    assert isinstance(submission["accepted"], bool)
    assert isinstance(submission["created_at"], str)
    parse_date(submission["created_at"], yearfirst=True)
