from typing import Any, TypedDict, cast

import pytest
from fastapi import status
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from src.models import Topic
from tests.factory_types import TopicMaker
from tests.routers.assertions import assert_forbidden, assert_unauthorized

BASE_URL = "/api/topics"
ALL_CLIENTS = ["unauth_client", "auth_user_client", "auth_admin_client"]
TOPIC_KEYS = {"id", "name", "description", "sort_order"}


class TopicData(TypedDict):
    name: str
    description: str
    sort_order: int


NEW_TOPIC: TopicData = {
    "name": "new topic",
    "description": "new description",
    "sort_order": 30,
}
TOPIC_UPDATE = {"name": "updated"}


@pytest.fixture(params=ALL_CLIENTS)
def client(request: pytest.FixtureRequest) -> TestClient:
    return cast(TestClient, request.getfixturevalue(request.param))


@pytest.fixture(autouse=True)
def setup(make_topic: TopicMaker) -> None:
    make_topic(name="topic 2", sort_order=20)
    make_topic(name="topic 1", sort_order=10)


class TestGetTopics:
    ENDPOINT_URL = ""

    def test_any_user(self, client: TestClient) -> None:
        response = client.get(BASE_URL + TestGetTopics.ENDPOINT_URL)
        assert response.status_code == 200
        data = response.json()
        for topic in data:
            _assert_topic_response_shape(topic)
        assert [topic["name"] for topic in data] == ["topic 1", "topic 2"]


class TestGetTopic:
    ENDPOINT_URL = "/{topic_id}"

    def test_any_user(self, client: TestClient) -> None:
        response = client.get(BASE_URL + TestGetTopic.ENDPOINT_URL.format(topic_id=1))
        assert response.status_code == 200
        data = response.json()
        _assert_topic_response_shape(data)
        assert data["id"] == 1
        assert data["name"] == "topic 2"

    def test_topic_not_found(self, client: TestClient) -> None:
        response = client.get(BASE_URL + TestGetTopic.ENDPOINT_URL.format(topic_id=99))
        assert response.status_code == status.HTTP_404_NOT_FOUND


class TestUpdateTopic:
    ENDPOINT_URL = "/{topic_id}"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.patch(
            BASE_URL + TestUpdateTopic.ENDPOINT_URL.format(topic_id=1),
            json=TOPIC_UPDATE,
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.patch(
            BASE_URL + TestUpdateTopic.ENDPOINT_URL.format(topic_id=1),
            json=TOPIC_UPDATE,
        )
        assert_forbidden(response)

    def test_auth_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.patch(
            BASE_URL + TestUpdateTopic.ENDPOINT_URL.format(topic_id=1),
            json=TOPIC_UPDATE,
        )
        assert response.status_code == 200
        data = response.json()
        _assert_topic_response_shape(data)
        assert data == {
            "id": 1,
            "name": "updated",
            "description": "description 1",
            "sort_order": 20,
        }

        db_session.rollback()  # Only committed changes survive
        assert db_session.get_one(Topic, 1).name == "updated"

    def test_topic_not_found(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.patch(
            BASE_URL + TestUpdateTopic.ENDPOINT_URL.format(topic_id=99),
            json=TOPIC_UPDATE,
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND

    def test_conflict(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.patch(
            BASE_URL + TestUpdateTopic.ENDPOINT_URL.format(topic_id=1),
            json={"name": "topic 1"},
        )
        assert response.status_code == status.HTTP_409_CONFLICT


class TestAddTopic:
    ENDPOINT_URL = ""

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.post(
            BASE_URL + TestAddTopic.ENDPOINT_URL, json=NEW_TOPIC
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.post(
            BASE_URL + TestAddTopic.ENDPOINT_URL, json=NEW_TOPIC
        )
        assert_forbidden(response)

    def test_auth_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.post(
            BASE_URL + TestAddTopic.ENDPOINT_URL, json=NEW_TOPIC
        )
        assert response.status_code == 200
        data = response.json()
        _assert_topic_response_shape(data)
        assert data == {"id": 3, **NEW_TOPIC}

        db_session.rollback()  # Only committed changes survive
        assert db_session.get_one(Topic, 3).name == "new topic"

    def test_conflict(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.post(
            BASE_URL + TestAddTopic.ENDPOINT_URL, json={**NEW_TOPIC, "name": "topic 1"}
        )
        assert response.status_code == status.HTTP_409_CONFLICT


class TestDeleteTopic:
    ENDPOINT_URL = "/{topic_id}"

    def test_unauth_user(self, unauth_client: TestClient) -> None:
        response = unauth_client.delete(
            BASE_URL + TestDeleteTopic.ENDPOINT_URL.format(topic_id=1)
        )
        assert_unauthorized(response)

    def test_auth_user(self, auth_user_client: TestClient) -> None:
        response = auth_user_client.delete(
            BASE_URL + TestDeleteTopic.ENDPOINT_URL.format(topic_id=1)
        )
        assert_forbidden(response)

    def test_auth_admin(
        self, auth_admin_client: TestClient, db_session: Session
    ) -> None:
        response = auth_admin_client.delete(
            BASE_URL + TestDeleteTopic.ENDPOINT_URL.format(topic_id=1)
        )
        assert response.status_code == status.HTTP_204_NO_CONTENT

        db_session.rollback()  # Only committed changes survive
        assert db_session.get(Topic, 1) is None

    def test_topic_not_found(self, auth_admin_client: TestClient) -> None:
        response = auth_admin_client.delete(
            BASE_URL + TestDeleteTopic.ENDPOINT_URL.format(topic_id=99)
        )
        assert response.status_code == status.HTTP_404_NOT_FOUND


## Private Helpers


def _assert_topic_response_shape(topic: dict[str, Any]) -> None:
    assert set(topic.keys()) == TOPIC_KEYS
    assert isinstance(topic["id"], int)
    assert isinstance(topic["name"], str)
    assert isinstance(topic["description"], str)
    assert isinstance(topic["sort_order"], int)
