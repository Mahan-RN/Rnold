from typing import cast

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Executable
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

ALL_CLIENTS = ["unauth_client", "auth_user_client", "auth_admin_client"]


@pytest.fixture(params=ALL_CLIENTS)
def client(request: pytest.FixtureRequest) -> TestClient:
    return cast(TestClient, request.getfixturevalue(request.param))


class TestGetHealth:
    def test_healthy(self, client: TestClient) -> None:
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)

        data_dict = cast(dict[str, str], data)

        assert data_dict["status"] == "ok"


class TestGetReady:
    def test_ready(self, client: TestClient) -> None:
        response = client.get("/ready")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)

        data_dict = cast(dict[str, str], data)

        assert data_dict["status"] == "ready"

    def test_db_failure(
        self, db_session: Session, monkeypatch: pytest.MonkeyPatch, client: TestClient
    ) -> None:
        def _raise_operational_error(
            statement: Executable, params: None = None
        ) -> None:
            raise OperationalError(statement=None, params=None, orig=Exception())

        monkeypatch.setattr(db_session, "execute", _raise_operational_error)

        response = client.get("/ready")
        assert response.status_code == 503
        data = response.json()
        assert isinstance(data, dict)

        data_dict = cast(dict[str, str], data)

        assert data_dict["detail"] == "Database unavailable"
