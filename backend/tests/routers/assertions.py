from fastapi import status
from httpx2 import Response


def assert_unauthorized(response: Response) -> None:
    assert response.status_code == status.HTTP_401_UNAUTHORIZED
    assert response.json()["detail"] == "not authenticated"


def assert_forbidden(response: Response) -> None:
    assert response.status_code == status.HTTP_403_FORBIDDEN
    assert response.json()["detail"] == "Admin privileges required"
