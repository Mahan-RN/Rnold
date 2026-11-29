from pathlib import Path
from typing import Any, TypedDict, cast

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.exceptions.evaluation_case_exceptions import EvaluationCaseConflictError
from src.exceptions.problem_exceptions import ProblemConflictError
from src.models import Difficulty, Problem
from src.services import problem_parser
from tests.factory_types import EvaluationCaseMaker, ProblemMaker, TopicMaker
from tests.routers.assertions import assert_forbidden, assert_unauthorized

BASE_URL = "/api/problems"
ALL_CLIENTS = ["unauth_client", "auth_user_client", "auth_admin_client"]
TEMPLATES_DIR = Path(__file__).parents[1] / "data" / "problem_parser" / "templates"

PROBLEMS_KEYS = {"id", "topic_id", "sort_order", "title", "difficulty"}
PROBLEM_KEYS = PROBLEMS_KEYS | {"description", "starter_code"}
TEST_CASE_KEYS = {"id", "problem_id", "sort_order", "code"}


class ProblemData(TypedDict):
    topic_id: int
    sort_order: int
    title: str
    description: str
    difficulty: Difficulty
    starter_code: str


NEW_PROBLEM: ProblemData = {
    "topic_id": 1,
    "sort_order": 30,
    "title": "new problem",
    "description": "new description",
    "difficulty": Difficulty.HARD,
    "starter_code": "new code",
}
PROBLEM_UPDATE = {"title": "updated"}


@pytest.fixture(params=ALL_CLIENTS)
def client(request: pytest.FixtureRequest) -> TestClient:
    return cast(TestClient, request.getfixturevalue(request.param))


@pytest.fixture(autouse=True)
def setup(
    make_topic: TopicMaker,
    make_problem: ProblemMaker,
    make_evaluation_case: EvaluationCaseMaker,
) -> None:
    # Name matches the topic referenced by the problem templates
    make_topic(name="Test Topic")
    make_problem(title="problem 1", sort_order=20)
    make_problem(title="problem 2", sort_order=10)
    make_evaluation_case(problem_id=1, code="code 2", sort_order=20)
    make_evaluation_case(problem_id=1, code="code 1", sort_order=10)


class TestGetProblems:
    ENDPOINT_URL = ""

    def test_any_user(self, client: TestClient) -> None:
        response = client.get(BASE_URL + TestGetProblems.ENDPOINT_URL)
        assert response.status_code == 200
        data = response.json()
        for problem in data:
            assert set(problem.keys()) == PROBLEMS_KEYS
        assert [problem["title"] for problem in data] == ["problem 2", "problem 1"]


class TestGetProblem:
    ENDPOINT_URL = "/{problem_id}"

    def test_any_user(self, client: TestClient) -> None:
        response = client.get(
            BASE_URL + TestGetProblem.ENDPOINT_URL.format(problem_id=1)
        )
        assert response.status_code == 200
        data = response.json()
        _assert_problem_response_shape(data)
        assert data["id"] == 1
        assert data["title"] == "problem 1"

    def test_problem_not_found(self, client: TestClient) -> None:
        response = client.get(
            BASE_URL + TestGetProblem.ENDPOINT_URL.format(problem_id=99)
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestGetTestCases:
    ENDPOINT_URL = "/{problem_id}/test-cases"

    def test_any_user(self, client: TestClient) -> None:
        response = client.get(
            BASE_URL + TestGetTestCases.ENDPOINT_URL.format(problem_id=1)
        )
        assert response.status_code == 200
        data = response.json()
        for test_case in data:
            assert set(test_case.keys()) == TEST_CASE_KEYS
        assert [test_case["code"] for test_case in data] == ["code 1", "code 2"]

    def test_problem_not_found(self, client: TestClient) -> None:
        response = client.get(
            BASE_URL + TestGetTestCases.ENDPOINT_URL.format(problem_id=99)
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestAddProblem:
    ENDPOINT_URL = ""

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.post(
            BASE_URL + TestAddProblem.ENDPOINT_URL, json=NEW_PROBLEM
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.post(
            BASE_URL + TestAddProblem.ENDPOINT_URL, json=NEW_PROBLEM
        )
        assert_forbidden(response)

    def test_auth_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.post(
            BASE_URL + TestAddProblem.ENDPOINT_URL, json=NEW_PROBLEM
        )
        assert response.status_code == 200
        data = response.json()
        _assert_problem_response_shape(data)
        assert data == {"id": 3, **NEW_PROBLEM}

        db_session.rollback()  # Only committed changes survive
        assert db_session.get_one(Problem, 3).title == "new problem"

    def test_conflict(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.post(
            BASE_URL + TestAddProblem.ENDPOINT_URL,
            json={**NEW_PROBLEM, "title": "problem 1"},
        )
        assert response.status_code == status.HTTP_409_CONFLICT


class TestUpdateProblem:
    ENDPOINT_URL = "/{problem_id}"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.patch(
            BASE_URL + TestUpdateProblem.ENDPOINT_URL.format(problem_id=1),
            json=PROBLEM_UPDATE,
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.patch(
            BASE_URL + TestUpdateProblem.ENDPOINT_URL.format(problem_id=1),
            json=PROBLEM_UPDATE,
        )
        assert_forbidden(response)

    def test_auth_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.patch(
            BASE_URL + TestUpdateProblem.ENDPOINT_URL.format(problem_id=1),
            json=PROBLEM_UPDATE,
        )
        assert response.status_code == 200
        data = response.json()
        _assert_problem_response_shape(data)
        assert data["title"] == "updated"
        assert data["description"] == "description 1"

        db_session.rollback()  # Only committed changes survive
        assert db_session.get_one(Problem, 1).title == "updated"

    def test_problem_not_found(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.patch(
            BASE_URL + TestUpdateProblem.ENDPOINT_URL.format(problem_id=99),
            json=PROBLEM_UPDATE,
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_conflict(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.patch(
            BASE_URL + TestUpdateProblem.ENDPOINT_URL.format(problem_id=1),
            json={"title": "problem 2"},
        )
        assert response.status_code == status.HTTP_409_CONFLICT


class TestDeleteProblem:
    ENDPOINT_URL = "/{problem_id}"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.delete(
            BASE_URL + TestDeleteProblem.ENDPOINT_URL.format(problem_id=1)
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.delete(
            BASE_URL + TestDeleteProblem.ENDPOINT_URL.format(problem_id=1)
        )
        assert_forbidden(response)

    def test_auth_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.delete(
            BASE_URL + TestDeleteProblem.ENDPOINT_URL.format(problem_id=1)
        )
        assert response.status_code == status.HTTP_204_NO_CONTENT

        db_session.rollback()  # Only committed changes survive
        assert db_session.get(Problem, 1) is None

    def test_problem_not_found(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.delete(
            BASE_URL + TestDeleteProblem.ENDPOINT_URL.format(problem_id=99)
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestUploadFile:
    ENDPOINT_URL = "/files"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.post(
            BASE_URL + TestUploadFile.ENDPOINT_URL, files=_template("valid.R")
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.post(
            BASE_URL + TestUploadFile.ENDPOINT_URL, files=_template("valid.R")
        )
        assert_forbidden(response)

    def test_auth_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.post(
            BASE_URL + TestUploadFile.ENDPOINT_URL, files=_template("valid.R")
        )
        assert response.status_code == 200
        assert response.json() == {"message": "Problem file processed successfully"}

        db_session.rollback()  # Only committed changes survive
        stmt = select(Problem).where(Problem.title == "Sum of Two Numbers")
        problem = db_session.scalars(stmt).one()
        assert [case.sort_order for case in problem.evaluation_cases] == [10, 20]

    @pytest.mark.parametrize(
        ("file", "expected_status"),
        [
            (("notes.txt", b"text"), status.HTTP_415_UNSUPPORTED_MEDIA_TYPE),
            (("big.R", b"#" * (15 * 1024 + 1)), status.HTTP_413_CONTENT_TOO_LARGE),
            (("bad.R", b"\xff\xfe"), status.HTTP_422_UNPROCESSABLE_CONTENT),
        ],
        ids=["wrong_extension", "too_large", "not_utf8"],
    )
    def test_invalid_file(
        self,
        auth_admin_client: TestClient,
        file: tuple[str, bytes],
        expected_status: int,
    ) -> None:
        response = auth_admin_client.post(
            BASE_URL + TestUploadFile.ENDPOINT_URL, files={"file": file}
        )
        assert response.status_code == expected_status

    @pytest.mark.parametrize(
        "template", ["missing_preamble.R", "non_numeric_sort_order.R"]
    )
    def test_invalid_template(
        self, auth_admin_client: TestClient, template: str
    ) -> None:
        response = auth_admin_client.post(
            BASE_URL + TestUploadFile.ENDPOINT_URL, files=_template(template)
        )
        assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT

    def test_topic_not_found(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.post(
            BASE_URL + TestUploadFile.ENDPOINT_URL,
            files={
                "file": (
                    "other.R",
                    _read_template("valid.R").replace(
                        b"topic_name: Test Topic", b"topic_name: Missing Topic"
                    ),
                )
            },
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    # The parser updates existing rows, so these conflicts can't be triggered
    # through file content alone
    @pytest.mark.parametrize(
        "error", [ProblemConflictError, EvaluationCaseConflictError]
    )
    def test_conflict(
        self,
        auth_admin_client: TestClient,
        monkeypatch: pytest.MonkeyPatch,
        error: type[Exception],
    ) -> None:
        def _raise(*args: object) -> None:
            raise error

        monkeypatch.setattr(problem_parser, "write_parser_output_to_db", _raise)

        response = auth_admin_client.post(
            BASE_URL + TestUploadFile.ENDPOINT_URL, files=_template("valid.R")
        )
        assert response.status_code == status.HTTP_409_CONFLICT


## Private Helpers


def _read_template(name: str) -> bytes:
    return (TEMPLATES_DIR / name).read_bytes()


def _template(name: str) -> dict[str, tuple[str, bytes]]:
    return {"file": (name, _read_template(name))}


def _assert_problem_response_shape(problem: dict[str, Any]) -> None:
    assert set(problem.keys()) == PROBLEM_KEYS
    assert isinstance(problem["id"], int)
    assert isinstance(problem["topic_id"], int)
    assert isinstance(problem["sort_order"], int)
    assert isinstance(problem["title"], str)
    assert isinstance(problem["description"], str)
    assert problem["difficulty"] in Difficulty
    assert isinstance(problem["starter_code"], str)
