from datetime import datetime, timedelta
from typing import TypedDict

import pytest
from sqlalchemy.orm import Session

from src.exceptions.repository_exceptions import ConflictError, NotFoundError
from src.models import Problem, Submission, User
from src.repository import submission_repository
from tests.factory_types import (
    ProblemMaker,
    SubmissionMaker,
    TopicMaker,
    UserMaker,
)

BASE_TIME = datetime(2026, 1, 1, 12, 0, 0)


class SubmissionData(TypedDict):
    user_id: int
    problem_id: int
    accepted: bool


@pytest.fixture(autouse=True)
def users(make_user: UserMaker) -> list[User]:
    """Two users (github IDs -1 and -2) to attach submissions to."""
    return [
        make_user(),
        make_user(github_id=-2, github_email="user2@email.com", username="user 2"),
    ]


@pytest.fixture(autouse=True)
def problems(make_topic: TopicMaker, make_problem: ProblemMaker) -> list[Problem]:
    """A topic with two problems (IDs 1 and 2) to attach submissions to."""
    make_topic()
    return [make_problem(), make_problem(title="problem 2", sort_order=20)]


def set_created_at(
    submission: Submission, minutes: int, session: Session
) -> Submission:
    """`created_at` is server-generated with second resolution, so pin it to
    make ordering by it deterministic."""
    submission.created_at = BASE_TIME + timedelta(minutes=minutes)
    session.flush()
    return submission


class TestGetOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            submission_repository.get_one(1, db_session)

    def test_no_match_with_existing_rows(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission()
        with pytest.raises(NotFoundError):
            submission_repository.get_one(2, db_session)

    def test_match(self, make_submission: SubmissionMaker, db_session: Session) -> None:
        make_submission()
        make_submission(user_id=-2, problem_id=2, accepted=False)

        result = submission_repository.get_one(2, db_session)

        assert result.id == 2
        assert result.user_id == -2
        assert result.problem_id == 2
        assert result.accepted is False


class TestGetAll:
    def test_empty(self, db_session: Session) -> None:
        assert len(submission_repository.get_all(db_session)) == 0

    def test_multiple(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission()
        make_submission(user_id=-2, problem_id=2)

        result = submission_repository.get_all(db_session)

        assert len(result) == 2
        assert {submission.id for submission in result} == {1, 2}

    def test_ordered_by_created_at_desc(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        set_created_at(make_submission(), 10, db_session)
        set_created_at(make_submission(user_id=-2), 30, db_session)
        set_created_at(make_submission(problem_id=2), 20, db_session)

        result = submission_repository.get_all(db_session)

        assert [submission.id for submission in result] == [2, 3, 1]


class TestGetPerProblemPerUser:
    def test_empty(self, db_session: Session) -> None:
        assert (
            len(submission_repository.get_per_problem_per_user(-1, 1, db_session)) == 0
        )

    def test_filters_by_user_and_problem(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(user_id=-1, problem_id=1)
        make_submission(user_id=-1, problem_id=2)
        make_submission(user_id=-2, problem_id=1)
        make_submission(user_id=-2, problem_id=2)

        for expected_id, (user_id, problem_id) in enumerate(
            [(-1, 1), (-1, 2), (-2, 1), (-2, 2)], start=1
        ):
            result = submission_repository.get_per_problem_per_user(
                user_id, problem_id, db_session
            )
            assert [submission.id for submission in result] == [expected_id]

    def test_no_match_for_user(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(user_id=-1, problem_id=1)

        result = submission_repository.get_per_problem_per_user(-2, 1, db_session)

        assert len(result) == 0

    def test_no_match_for_problem(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(user_id=-1, problem_id=1)

        result = submission_repository.get_per_problem_per_user(-1, 2, db_session)

        assert len(result) == 0

    def test_includes_accepted_and_rejected(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(accepted=False)
        make_submission(accepted=True)

        result = submission_repository.get_per_problem_per_user(-1, 1, db_session)

        assert {submission.accepted for submission in result} == {True, False}

    def test_ordered_by_created_at_desc(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        set_created_at(make_submission(), 10, db_session)
        set_created_at(make_submission(), 30, db_session)
        set_created_at(make_submission(), 20, db_session)

        result = submission_repository.get_per_problem_per_user(-1, 1, db_session)

        assert [submission.id for submission in result] == [2, 3, 1]


class TestGetCompletedProblemsPerUser:
    def test_no_submissions(self, db_session: Session) -> None:
        result = submission_repository.get_completed_problems_per_user(-1, db_session)
        assert len(result) == 0

    def test_only_rejected(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(problem_id=1, accepted=False)
        make_submission(problem_id=2, accepted=False)

        result = submission_repository.get_completed_problems_per_user(-1, db_session)

        assert len(result) == 0

    def test_accepted(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(problem_id=1, accepted=True)
        make_submission(problem_id=2, accepted=False)

        result = submission_repository.get_completed_problems_per_user(-1, db_session)

        assert list(result) == [1]

    def test_multiple_problems(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(problem_id=1, accepted=True)
        make_submission(problem_id=2, accepted=True)

        result = submission_repository.get_completed_problems_per_user(-1, db_session)

        assert sorted(result) == [1, 2]

    def test_distinct_problem_ids(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(problem_id=1, accepted=True)
        make_submission(problem_id=1, accepted=True)
        make_submission(problem_id=1, accepted=False)

        result = submission_repository.get_completed_problems_per_user(-1, db_session)

        assert list(result) == [1]

    def test_ignores_other_users(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(user_id=-2, problem_id=1, accepted=True)
        make_submission(user_id=-1, problem_id=2, accepted=True)

        result = submission_repository.get_completed_problems_per_user(-1, db_session)

        assert list(result) == [2]


class TestGetProblemStatusPerUser:
    def test_no_submissions(self, db_session: Session) -> None:
        assert (
            submission_repository.get_problem_status_per_user(-1, 1, db_session)
            is False
        )

    def test_only_rejected(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(accepted=False)
        make_submission(accepted=False)

        assert (
            submission_repository.get_problem_status_per_user(-1, 1, db_session)
            is False
        )

    def test_accepted(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(accepted=True)

        assert (
            submission_repository.get_problem_status_per_user(-1, 1, db_session) is True
        )

    def test_accepted_after_rejected(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(accepted=False)
        make_submission(accepted=True)
        make_submission(accepted=False)

        assert (
            submission_repository.get_problem_status_per_user(-1, 1, db_session) is True
        )

    def test_ignores_other_users(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(user_id=-2, accepted=True)

        assert (
            submission_repository.get_problem_status_per_user(-1, 1, db_session)
            is False
        )

    def test_ignores_other_problems(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(problem_id=2, accepted=True)

        assert (
            submission_repository.get_problem_status_per_user(-1, 1, db_session)
            is False
        )


class TestInsertOne:
    def setup_method(self) -> None:
        self.submission_1: SubmissionData = {
            "user_id": -1,
            "problem_id": 1,
            "accepted": True,
        }
        self.submission_2: SubmissionData = {
            "user_id": -2,
            "problem_id": 2,
            "accepted": False,
        }

    def test_insert_one(self, db_session: Session) -> None:
        result = submission_repository.insert_one(
            **self.submission_1, session=db_session
        )

        assert result.id == 1
        assert result.user_id == -1
        assert result.problem_id == 1
        assert result.accepted is True
        assert isinstance(result.created_at, datetime)
        assert submission_repository.get_one(1, db_session) is result

    def test_insert_rejected(self, db_session: Session) -> None:
        result = submission_repository.insert_one(
            **self.submission_2, session=db_session
        )

        assert result.accepted is False

    def test_insert_multiple(self, db_session: Session) -> None:
        first = submission_repository.insert_one(
            **self.submission_1, session=db_session
        )
        second = submission_repository.insert_one(
            **self.submission_2, session=db_session
        )

        assert first.id == 1
        assert second.id == 2
        assert len(submission_repository.get_all(db_session)) == 2

    def test_duplicate_submissions_allowed(self, db_session: Session) -> None:
        # No uniqueness on (user_id, problem_id): users may resubmit.
        submission_repository.insert_one(**self.submission_1, session=db_session)
        submission_repository.insert_one(**self.submission_1, session=db_session)

        result = submission_repository.get_per_problem_per_user(-1, 1, db_session)

        assert len(result) == 2

    def test_resolves_relationships(
        self, users: list[User], problems: list[Problem], db_session: Session
    ) -> None:
        result = submission_repository.insert_one(
            **self.submission_1, session=db_session
        )

        assert result.user is users[0]
        assert result.problem is problems[0]

    def test_null_accepted_raises_conflict(self, db_session: Session) -> None:
        with pytest.raises(ConflictError):
            submission_repository.insert_one(
                user_id=-1,
                problem_id=1,
                accepted=None,  # type: ignore[arg-type]
                session=db_session,
            )


class TestDeleteOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            submission_repository.delete_one(1, db_session)

    def test_no_match_with_existing_rows(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission()

        with pytest.raises(NotFoundError):
            submission_repository.delete_one(2, db_session)
        assert len(submission_repository.get_all(db_session)) == 1

    def test_match(self, make_submission: SubmissionMaker, db_session: Session) -> None:
        make_submission()

        submission_repository.delete_one(1, db_session)

        with pytest.raises(NotFoundError):
            submission_repository.get_one(1, db_session)
        assert len(submission_repository.get_all(db_session)) == 0

    def test_only_deletes_target(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission()
        make_submission()

        submission_repository.delete_one(1, db_session)

        remaining = submission_repository.get_all(db_session)
        assert [submission.id for submission in remaining] == [2]

    def test_twice_raises(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission()
        submission_repository.delete_one(1, db_session)

        with pytest.raises(NotFoundError):
            submission_repository.delete_one(1, db_session)

    def test_does_not_delete_user_or_problem(
        self,
        users: list[User],
        problems: list[Problem],
        make_submission: SubmissionMaker,
        db_session: Session,
    ) -> None:
        make_submission()

        submission_repository.delete_one(1, db_session)

        assert db_session.get(User, -1) is users[0]
        assert db_session.get(Problem, 1) is problems[0]


class TestDeleteUserSubmissions:
    def test_no_submissions(self, db_session: Session) -> None:
        submission_repository.delete_user_submissions(-1, db_session)
        assert len(submission_repository.get_all(db_session)) == 0

    def test_unknown_user_is_noop(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission()

        submission_repository.delete_user_submissions(-999, db_session)

        assert len(submission_repository.get_all(db_session)) == 1

    def test_deletes_all_for_user(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(problem_id=1)
        make_submission(problem_id=2, accepted=False)

        submission_repository.delete_user_submissions(-1, db_session)

        assert len(submission_repository.get_all(db_session)) == 0
        with pytest.raises(NotFoundError):
            submission_repository.get_one(1, db_session)

    def test_only_deletes_target_user(
        self, make_submission: SubmissionMaker, db_session: Session
    ) -> None:
        make_submission(user_id=-1)
        make_submission(user_id=-2)
        make_submission(user_id=-1, problem_id=2)

        submission_repository.delete_user_submissions(-1, db_session)

        remaining = submission_repository.get_all(db_session)
        assert [submission.id for submission in remaining] == [2]
        assert remaining[0].user_id == -2

    def test_does_not_delete_user(
        self,
        users: list[User],
        make_submission: SubmissionMaker,
        db_session: Session,
    ) -> None:
        make_submission()

        submission_repository.delete_user_submissions(-1, db_session)

        assert db_session.get(User, -1) is users[0]
