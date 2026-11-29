from collections.abc import Generator
from typing import Protocol

from sqlalchemy.orm import Session

from src.models import (
    Difficulty,
    EvaluationCase,
    Problem,
    Role,
    Submission,
    Topic,
    User,
)


class OverrideGetDBMaker(Protocol):
    def __call__(self) -> Generator[Session]: ...


class TopicMaker(Protocol):
    def __call__(
        self, name: str = ..., description: str = ..., sort_order: int = ...
    ) -> Topic: ...


class ProblemMaker(Protocol):
    def __call__(
        self,
        topic_id: int = ...,
        sort_order: int = ...,
        title: str = ...,
        description: str = ...,
        difficulty: Difficulty = ...,
        starter_code: str = ...,
    ) -> Problem: ...


class UserMaker(Protocol):
    def __call__(
        self,
        github_id: int = ...,
        github_email: str = ...,
        username: str = ...,
        role: Role = ...,
    ) -> User: ...


class EvaluationCaseMaker(Protocol):
    def __call__(
        self,
        problem_id: int = ...,
        code: str = ...,
        sort_order: int = ...,
    ) -> EvaluationCase: ...


class SubmissionMaker(Protocol):
    def __call__(
        self, user_id: int = ..., problem_id: int = ..., accepted: bool = ...
    ) -> Submission: ...
