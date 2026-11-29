from collections.abc import Sequence
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from src.database import get_db
from src.dependency import CurrentAdmin, CurrentUser
from src.exceptions.submission_exceptions import (
    SubmissionConflictError,
    SubmissionNotFoundError,
)
from src.models import Submission
from src.schemas.submission import CreateSubmissionRequest, SubmissionResponse
from src.services import submission_services

router = APIRouter(prefix="/submissions", tags=["submissions"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[SubmissionResponse])
def get_submissions(session: DbSession, admin: CurrentAdmin) -> Sequence[Submission]:
    return submission_services.get_all(session)


@router.get("/accepted", response_model=list[int])
def get_completed_problems_per_user(
    session: DbSession, user: CurrentUser
) -> Sequence[int]:
    user_id = user.github_id
    result = submission_services.get_completed_problems_per_user(user_id, session)
    return result


@router.get("/{problem_id}/me")
def get_problem_status_per_user(
    problem_id: int, session: DbSession, user: CurrentUser
) -> bool:
    user_id = user.github_id
    result = submission_services.get_problem_status_per_user(
        user_id, problem_id, session
    )
    return result


@router.get(
    "/{submission_id}",
    response_model=SubmissionResponse,
    responses={404: {"description": "Submission not found"}},
)
def get_submission(
    submission_id: int, session: DbSession, admin: CurrentAdmin
) -> Submission:
    try:
        submission = submission_services.get_one(submission_id, session)
        return submission
    except SubmissionNotFoundError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(e))


@router.post(
    "",
    response_model=SubmissionResponse,
    responses={409: {"description": "Submission cannot be added"}},
)
def add_submission(
    request: CreateSubmissionRequest, session: DbSession, user: CurrentUser
) -> Submission:
    try:
        result = submission_services.insert_one(
            user_id=user.github_id,
            problem_id=request.problem_id,
            accepted=request.accepted,
            session=session,
        )
        session.commit()
    except SubmissionConflictError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(e))
    return result


@router.delete("/me")
def delete_user_submissions(session: DbSession, user: CurrentUser) -> Response:
    submission_services.delete_user_submissions(user.github_id, session)
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
