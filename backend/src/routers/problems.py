from collections.abc import Sequence
from typing import Annotated

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Response,
    UploadFile,
    status,
)
from pydantic import ValidationError
from sqlalchemy.orm import Session

from src.database import get_db
from src.dependency import CurrentAdmin
from src.exceptions.evaluation_case_exceptions import EvaluationCaseConflictError
from src.exceptions.problem_exceptions import ProblemConflictError, ProblemNotFoundError
from src.exceptions.problem_parser_exceptions import InvalidProblemTemplateFormatError
from src.exceptions.topic_exceptions import TopicNotFoundError
from src.models import EvaluationCase, Problem
from src.schemas.problem import (
    CreateProblemRequest,
    PatchProblemRequest,
    ProblemResponse,
    ProblemsResponse,
)
from src.schemas.test_case import TestCaseResponse
from src.services import problem_parser, problem_services

router = APIRouter(prefix="/problems", tags=["problems"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get("", response_model=list[ProblemsResponse])
def get_problems(session: DbSession) -> Sequence[Problem]:
    return problem_services.get_all(session)


@router.get(
    "/{problem_id}",
    response_model=ProblemResponse,
    responses={404: {"description": "Problem not found"}},
)
def get_problem(problem_id: int, session: DbSession) -> Problem:
    try:
        problem = problem_services.get_one(problem_id, session)
    except ProblemNotFoundError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(e))

    return problem


@router.get(
    "/{problem_id}/test-cases",
    response_model=list[TestCaseResponse],
    responses={404: {"description": "Problem not found"}},
)
def get_test_cases(problem_id: int, session: DbSession) -> Sequence[EvaluationCase]:
    try:
        result = problem_services.get_test_cases(problem_id, session)
    except ProblemNotFoundError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(e))

    return result


@router.post(
    "",
    response_model=ProblemResponse,
    responses={409: {"description": "Conflict error"}},
)
def add_problem(
    request: CreateProblemRequest, session: DbSession, admin: CurrentAdmin
) -> Problem:
    try:
        result = problem_services.insert_one(**request.model_dump(), session=session)
        session.commit()
    except ProblemConflictError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(e))

    return result


@router.patch(
    "/{problem_id}",
    response_model=ProblemResponse,
    responses={
        404: {"description": "Problem not found"},
        409: {"description": "Conflict error"},
    },
)
def update_problem(
    problem_id: int,
    request: PatchProblemRequest,
    session: DbSession,
    admin: CurrentAdmin,
) -> Problem:
    try:
        result = problem_services.update_one(
            id=problem_id, **request.model_dump(), session=session
        )
        session.commit()
    except ProblemNotFoundError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(e))
    except ProblemConflictError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(e))
    return result


@router.delete("/{problem_id}", responses={404: {"description": "Problem not found"}})
def delete_problem(
    problem_id: int, session: DbSession, admin: CurrentAdmin
) -> Response:
    try:
        problem_services.delete_one(problem_id, session)
        session.commit()
    except ProblemNotFoundError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(e))

    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/files",
    responses={
        415: {"description": "Uploaded file is not a .R file"},
        413: {"description": "Uplaoded file is larger than 15 KB"},
        422: {
            "description": (
                "Uploaded file is not UTF-8 encoded OR "
                "does not follow proper problem template format OR "
                "values provided in the problem template have a wrong type (e.g., str instead of int)"
            )
        },
        404: {"description": "Topic name provided not found in database"},
        409: {
            "description": (
                "Problem cannot be inserted into database due to a conflicting value OR "
                "one of the test cases cannot be inserted due to a conflicting value"
            )
        },
    },
)
def upload_file(
    file: UploadFile, session: DbSession, admin: CurrentAdmin
) -> dict[str, str]:
    MAX_BYTES = 15 * 1024  # 15 KB
    if file.filename is None or not (file.filename).lower().endswith(".r"):
        raise HTTPException(
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, detail="Only .R files are accepted"
        )

    data: bytes = file.file.read(MAX_BYTES + 1)

    if len(data) > MAX_BYTES:
        raise HTTPException(
            status.HTTP_413_CONTENT_TOO_LARGE, detail="File too large (> 15 KB)"
        )
    try:
        text = data.decode()
    except UnicodeDecodeError as e:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT, detail="File must be UTF-8 text"
        ) from e

    try:
        parser_output = problem_parser.parse_problem(text)
    except InvalidProblemTemplateFormatError as e:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Formatting issue in problem template file",
        ) from e
    except ValidationError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(e))

    try:
        problem_parser.write_parser_output_to_db(parser_output, session)
    except TopicNotFoundError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=str(e))
    except ProblemConflictError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(e))
    except EvaluationCaseConflictError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(e))

    session.commit()
    return {"message": "Problem file processed successfully"}
