from typing import Any, TypedDict, cast

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.models import EvaluationCase
from tests.factory_types import EvaluationCaseMaker, ProblemMaker, TopicMaker
from tests.routers.assertions import assert_forbidden, assert_unauthorized

BASE_URL = "/api/test-cases"
ALL_CLIENTS = ["unauth_client", "auth_user_client", "auth_admin_client"]
TEST_CASE_KEYS = {"id", "problem_id", "sort_order", "code"}


class EvaluationCaseData(TypedDict):
    problem_id: int
    sort_order: int
    code: str


NEW_TEST_CASE: EvaluationCaseData = {
    "problem_id": 1,
    "sort_order": 30,
    "code": "new code",
}


@pytest.fixture(params=ALL_CLIENTS)
def client(request: pytest.FixtureRequest) -> TestClient:
    return cast(TestClient, request.getfixturevalue(request.param))


@pytest.fixture(autouse=True)
def setup(
    make_topic: TopicMaker,
    make_problem: ProblemMaker,
    make_evaluation_case: EvaluationCaseMaker,
) -> None:
    make_topic()
    make_problem()
    make_evaluation_case(code="code 1", sort_order=10)
    make_evaluation_case(code="code 2", sort_order=20)


class TestGetTestCase:
    ENDPOINT_URL = "/{test_case_id}"

    def test_any_user(self, client: TestClient) -> None:
        response = client.get(
            BASE_URL + TestGetTestCase.ENDPOINT_URL.format(test_case_id=2)
        )
        assert response.status_code == 200
        data = response.json()
        _assert_test_case_response_shape(data)
        assert data == {"id": 2, "problem_id": 1, "sort_order": 20, "code": "code 2"}

    def test_test_case_not_found(self, client: TestClient) -> None:
        response = client.get(
            BASE_URL + TestGetTestCase.ENDPOINT_URL.format(test_case_id=99)
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestAddTestCase:
    ENDPOINT_URL = ""

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.post(
            BASE_URL + TestAddTestCase.ENDPOINT_URL, json=NEW_TEST_CASE
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.post(
            BASE_URL + TestAddTestCase.ENDPOINT_URL, json=NEW_TEST_CASE
        )
        assert_forbidden(response)

    def test_auth_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.post(
            BASE_URL + TestAddTestCase.ENDPOINT_URL, json=NEW_TEST_CASE
        )
        assert response.status_code == 200
        data = response.json()
        _assert_test_case_response_shape(data)
        assert data == {"id": 3, **NEW_TEST_CASE}

        db_session.rollback()  # Only committed changes survive
        assert db_session.get_one(EvaluationCase, 3).code == "new code"

    def test_conflict(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.post(
            BASE_URL + TestAddTestCase.ENDPOINT_URL,
            json={**NEW_TEST_CASE, "sort_order": 10},
        )
        assert response.status_code == status.HTTP_409_CONFLICT


class TestUpdateTestCase:
    ENDPOINT_URL = "/{test_case_id}"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.patch(
            BASE_URL + TestUpdateTestCase.ENDPOINT_URL.format(test_case_id=1),
            json={"code": "updated"},
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.patch(
            BASE_URL + TestUpdateTestCase.ENDPOINT_URL.format(test_case_id=1),
            json={"code": "updated"},
        )
        assert_forbidden(response)

    def test_auth_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.patch(
            BASE_URL + TestUpdateTestCase.ENDPOINT_URL.format(test_case_id=1),
            json={"code": "updated"},
        )
        assert response.status_code == 200
        data = response.json()
        _assert_test_case_response_shape(data)
        assert data == {"id": 1, "problem_id": 1, "sort_order": 10, "code": "updated"}

        db_session.rollback()  # Only committed changes survive
        assert db_session.get_one(EvaluationCase, 1).code == "updated"

    def test_test_case_not_found(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.patch(
            BASE_URL + TestUpdateTestCase.ENDPOINT_URL.format(test_case_id=99),
            json={"code": "updated"},
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_conflict(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.patch(
            BASE_URL + TestUpdateTestCase.ENDPOINT_URL.format(test_case_id=1),
            json={"sort_order": 20},
        )
        assert response.status_code == status.HTTP_409_CONFLICT


class TestDeleteTestCase:
    ENDPOINT_URL = "/{test_case_id}"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.delete(
            BASE_URL + TestDeleteTestCase.ENDPOINT_URL.format(test_case_id=1)
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.delete(
            BASE_URL + TestDeleteTestCase.ENDPOINT_URL.format(test_case_id=1)
        )
        assert_forbidden(response)

    def test_auth_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.delete(
            BASE_URL + TestDeleteTestCase.ENDPOINT_URL.format(test_case_id=1)
        )
        assert response.status_code == status.HTTP_204_NO_CONTENT

        db_session.rollback()  # Only committed changes survive
        assert db_session.get(EvaluationCase, 1) is None

    def test_test_case_not_found(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.delete(
            BASE_URL + TestDeleteTestCase.ENDPOINT_URL.format(test_case_id=99)
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND


## Private Helpers


def _assert_test_case_response_shape(test_case: dict[str, Any]) -> None:
    assert set(test_case.keys()) == TEST_CASE_KEYS
    assert isinstance(test_case["id"], int)
    assert isinstance(test_case["problem_id"], int)
    assert isinstance(test_case["sort_order"], int)
    assert isinstance(test_case["code"], str)
