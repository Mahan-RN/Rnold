from typing import cast

import pytest
from fastapi.testclient import TestClient
from httpx2 import Response

from tests.factory_types import (
    ProblemMaker,
    TopicMaker,
)

CURRICULUM_URL = "/api/curriculum"

ALL_CLIENTS = ["unauth_client", "auth_user_client", "auth_admin_client"]

TOPIC_KEYS = {"id", "name", "description", "problems"}
PROBLEM_KEYS = {"id", "title", "difficulty"}


@pytest.fixture(params=ALL_CLIENTS)
def client(request: pytest.FixtureRequest) -> TestClient:
    return cast(TestClient, request.getfixturevalue(request.param))


@pytest.fixture(autouse=True)
def setup(make_topic: TopicMaker, make_problem: ProblemMaker) -> None:
    make_topic()
    make_problem()
    make_problem(title="problem 2")

    make_topic(name="topic 2", sort_order=20)
    make_problem(topic_id=2, title="problem 3")
    make_problem(topic_id=2, title="problem 4")

    make_topic(name="topic 3", sort_order=30)
    make_problem(topic_id=3, title="problem 5")
    make_problem(topic_id=3, title="problem 6")


class TestGetCurriculum:
    def test_unauth_user(self, client: TestClient) -> None:
        response = client.get(CURRICULUM_URL)
        _assert_get_curriculum_response_shape(response)
        data = response.json()

        assert len(data) == 3

        assert data[0]["name"] == "topic 1"
        assert [p["title"] for p in data[0]["problems"]] == ["problem 1", "problem 2"]

        assert data[1]["name"] == "topic 2"
        assert [p["title"] for p in data[1]["problems"]] == ["problem 3", "problem 4"]

        assert data[2]["name"] == "topic 3"
        assert [p["title"] for p in data[2]["problems"]] == ["problem 5", "problem 6"]


def _assert_get_curriculum_response_shape(response: Response) -> None:
    assert response.status_code == 200

    data = response.json()
    assert isinstance(data, list)

    for topic in cast(list[object], data):
        assert isinstance(topic, dict)
        topic_dict = cast(dict[str, object], topic)
        assert set(topic_dict.keys()) == TOPIC_KEYS
        assert isinstance(topic_dict["id"], int)
        assert isinstance(topic_dict["name"], str)
        assert isinstance(topic_dict["description"], str)
        assert isinstance(topic_dict["problems"], list)

        problems = cast(list[object], topic_dict["problems"])
        for problem in problems:
            assert isinstance(problem, dict)
            problem_dict = cast(dict[str, object], problem)
            assert set(problem_dict.keys()) == PROBLEM_KEYS
            assert isinstance(problem_dict["id"], int)
            assert isinstance(problem_dict["title"], str)
            assert isinstance(problem_dict["difficulty"], int)
            assert problem_dict["difficulty"] >= 1 and problem_dict["difficulty"] <= 3
