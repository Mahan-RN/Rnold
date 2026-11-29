from typing import TypedDict

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.exceptions.repository_exceptions import ConflictError, NotFoundError
from src.models import Difficulty, EvaluationCase, Submission, Topic
from src.repository import problem_repository
from tests.factory_types import (
    EvaluationCaseMaker,
    ProblemMaker,
    SubmissionMaker,
    TopicMaker,
    UserMaker,
)


class ProblemData(TypedDict):
    topic_id: int
    sort_order: int
    title: str
    description: str
    difficulty: Difficulty
    starter_code: str


@pytest.fixture(autouse=True)
def topics(make_topic: TopicMaker) -> list[Topic]:
    """Two topics (IDs 1 and 2) to attach problems to."""
    return [make_topic(), make_topic(name="topic 2", sort_order=20)]


class TestGetOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            problem_repository.get_one(1, db_session)

    def test_no_match_with_existing_rows(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()
        with pytest.raises(NotFoundError):
            problem_repository.get_one(2, db_session)

    def test_match(self, make_problem: ProblemMaker, db_session: Session) -> None:
        make_problem()
        make_problem(title="problem 2", topic_id=2, difficulty=Difficulty.HARD)

        result = problem_repository.get_one(2, db_session)

        assert result.id == 2
        assert result.topic_id == 2
        assert result.title == "problem 2"
        assert result.difficulty == Difficulty.HARD


class TestGetByTitle:
    def test_no_match_empty(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            problem_repository.get_by_title("problem 1", db_session)

    def test_no_match(self, make_problem: ProblemMaker, db_session: Session) -> None:
        make_problem()
        make_problem(title="problem 2")

        with pytest.raises(NotFoundError):
            problem_repository.get_by_title("problem 3", db_session)

    def test_case_sensitive(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()

        with pytest.raises(NotFoundError):
            problem_repository.get_by_title("Problem 1", db_session)

    def test_match(self, make_problem: ProblemMaker, db_session: Session) -> None:
        make_problem()
        make_problem(title="problem 2")

        result = problem_repository.get_by_title("problem 2", db_session)

        assert result.id == 2
        assert result.title == "problem 2"


class TestGetTestCases:
    def test_problem_not_found(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            problem_repository.get_test_cases(1, db_session)

    def test_problem_not_found_with_existing_rows(
        self,
        make_problem: ProblemMaker,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_problem()
        make_evaluation_case()

        with pytest.raises(NotFoundError):
            problem_repository.get_test_cases(2, db_session)

    def test_no_test_cases(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()
        assert len(problem_repository.get_test_cases(1, db_session)) == 0

    def test_filters_by_problem(
        self,
        make_problem: ProblemMaker,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_problem()
        make_problem(title="problem 2")
        make_evaluation_case(problem_id=1)
        make_evaluation_case(problem_id=2)
        make_evaluation_case(problem_id=2, sort_order=20)

        result = problem_repository.get_test_cases(2, db_session)

        assert [case.id for case in result] == [2, 3]
        assert all(case.problem_id == 2 for case in result)

    def test_ordered_by_sort_order(
        self,
        make_problem: ProblemMaker,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_problem()
        make_evaluation_case(sort_order=30)
        make_evaluation_case(sort_order=10)
        make_evaluation_case(sort_order=20)

        result = problem_repository.get_test_cases(1, db_session)

        assert [case.sort_order for case in result] == [10, 20, 30]
        assert [case.id for case in result] == [2, 3, 1]


class TestGetAll:
    def test_empty(self, db_session: Session) -> None:
        assert len(problem_repository.get_all(db_session)) == 0

    def test_multiple(self, make_problem: ProblemMaker, db_session: Session) -> None:
        make_problem()
        make_problem(title="problem 2", topic_id=2)

        result = problem_repository.get_all(db_session)

        assert len(result) == 2
        assert {problem.title for problem in result} == {"problem 1", "problem 2"}

    def test_ordered_by_sort_order(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem(sort_order=30)
        make_problem(title="problem 2", sort_order=10)
        make_problem(title="problem 3", sort_order=20)

        result = problem_repository.get_all(db_session)

        assert [problem.sort_order for problem in result] == [10, 20, 30]
        assert [problem.id for problem in result] == [2, 3, 1]


class TestInsertOne:
    def setup_method(self) -> None:
        self.problem_1: ProblemData = {
            "topic_id": 1,
            "sort_order": 10,
            "title": "problem 1",
            "description": "description 1",
            "difficulty": Difficulty.EASY,
            "starter_code": "some code",
        }
        self.problem_2: ProblemData = {
            "topic_id": 2,
            "sort_order": 20,
            "title": "problem 2",
            "description": "description 2",
            "difficulty": Difficulty.MEDIUM,
            "starter_code": "some more code",
        }

    def test_insert_one(self, db_session: Session) -> None:
        result = problem_repository.insert_one(**self.problem_1, session=db_session)

        assert result.id == 1
        assert result.topic_id == 1
        assert result.sort_order == 10
        assert result.title == "problem 1"
        assert result.description == "description 1"
        assert result.difficulty == Difficulty.EASY
        assert result.starter_code == "some code"
        assert len(result.evaluation_cases) == 0
        assert len(result.submissions) == 0
        assert problem_repository.get_one(1, db_session) is result

    def test_insert_multiple(self, db_session: Session) -> None:
        first = problem_repository.insert_one(**self.problem_1, session=db_session)
        second = problem_repository.insert_one(**self.problem_2, session=db_session)

        assert first.id == 1
        assert second.id == 2
        assert second.topic_id == 2
        assert second.sort_order == 20
        assert second.title == "problem 2"
        assert second.difficulty == Difficulty.MEDIUM
        assert len(problem_repository.get_all(db_session)) == 2

    def test_resolves_topic_relationship(
        self, topics: list[Topic], db_session: Session
    ) -> None:
        result = problem_repository.insert_one(**self.problem_1, session=db_session)

        assert result.topic is topics[0]

    def test_same_sort_order_allowed(self, db_session: Session) -> None:
        # sort_order is not unique, only title is.
        self.problem_2["sort_order"] = self.problem_1["sort_order"]
        problem_repository.insert_one(**self.problem_1, session=db_session)
        result = problem_repository.insert_one(**self.problem_2, session=db_session)

        assert result.sort_order == 10

    def test_duplicate_title(self, db_session: Session) -> None:
        problem_repository.insert_one(**self.problem_1, session=db_session)
        self.problem_2["title"] = self.problem_1["title"]

        with pytest.raises(ConflictError):
            problem_repository.insert_one(**self.problem_2, session=db_session)

    def test_nonexistent_topic(self, db_session: Session) -> None:
        self.problem_1["topic_id"] = 999

        with pytest.raises(ConflictError):
            problem_repository.insert_one(**self.problem_1, session=db_session)


class TestUpdateOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            problem_repository.update_one(id=1, session=db_session)

    def test_no_match_with_existing_rows(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()
        with pytest.raises(NotFoundError):
            problem_repository.update_one(id=2, title="new", session=db_session)

    def test_no_fields_is_noop(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()

        result = problem_repository.update_one(id=1, session=db_session)

        assert result.id == 1
        assert result.topic_id == 1
        assert result.sort_order == 10
        assert result.title == "problem 1"
        assert result.description == "description 1"
        assert result.difficulty == Difficulty.EASY
        assert result.starter_code == "some code"

    def test_match_topic_id(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()

        result = problem_repository.update_one(id=1, topic_id=2, session=db_session)

        assert result.id == 1
        assert result.topic_id == 2
        assert result.sort_order == 10
        assert result.title == "problem 1"
        assert result.description == "description 1"
        assert result.difficulty == Difficulty.EASY
        assert result.starter_code == "some code"

    def test_match_sort_order(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()

        result = problem_repository.update_one(id=1, sort_order=20, session=db_session)

        assert result.id == 1
        assert result.topic_id == 1
        assert result.sort_order == 20
        assert result.title == "problem 1"
        assert result.description == "description 1"
        assert result.difficulty == Difficulty.EASY
        assert result.starter_code == "some code"

    def test_match_sort_order_zero(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        # 0 is falsy but not None, so it must still be applied.
        make_problem()

        result = problem_repository.update_one(id=1, sort_order=0, session=db_session)

        assert result.sort_order == 0

    def test_match_title(self, make_problem: ProblemMaker, db_session: Session) -> None:
        make_problem()

        result = problem_repository.update_one(
            id=1, title="problem x", session=db_session
        )

        assert result.id == 1
        assert result.topic_id == 1
        assert result.sort_order == 10
        assert result.title == "problem x"
        assert result.description == "description 1"
        assert result.difficulty == Difficulty.EASY
        assert result.starter_code == "some code"

    def test_match_title_unchanged(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        # Re-setting a problem's own title must not trip the unique constraint.
        make_problem()

        result = problem_repository.update_one(
            id=1, title="problem 1", session=db_session
        )

        assert result.title == "problem 1"

    def test_match_description(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()

        result = problem_repository.update_one(
            id=1, description="new description", session=db_session
        )

        assert result.id == 1
        assert result.topic_id == 1
        assert result.sort_order == 10
        assert result.title == "problem 1"
        assert result.description == "new description"
        assert result.difficulty == Difficulty.EASY
        assert result.starter_code == "some code"

    def test_match_description_empty_string(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        # "" is falsy but not None, so it must still be applied.
        make_problem()

        result = problem_repository.update_one(id=1, description="", session=db_session)

        assert result.description == ""

    def test_match_difficulty(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()

        result = problem_repository.update_one(
            id=1, difficulty=Difficulty.HARD, session=db_session
        )

        assert result.id == 1
        assert result.topic_id == 1
        assert result.sort_order == 10
        assert result.title == "problem 1"
        assert result.description == "description 1"
        assert result.difficulty == Difficulty.HARD
        assert result.starter_code == "some code"

    def test_match_starter_code(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()

        result = problem_repository.update_one(
            id=1, starter_code="new code", session=db_session
        )

        assert result.id == 1
        assert result.topic_id == 1
        assert result.sort_order == 10
        assert result.title == "problem 1"
        assert result.description == "description 1"
        assert result.difficulty == Difficulty.EASY
        assert result.starter_code == "new code"

    def test_match_starter_code_empty_string(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        # "" is falsy but not None, so it must still be applied.
        make_problem()

        result = problem_repository.update_one(
            id=1, starter_code="", session=db_session
        )

        assert result.starter_code == ""

    def test_match_all(self, make_problem: ProblemMaker, db_session: Session) -> None:
        make_problem()

        result = problem_repository.update_one(
            id=1,
            topic_id=2,
            sort_order=20,
            title="problem x",
            description="new description",
            difficulty=Difficulty.HARD,
            starter_code="new code",
            session=db_session,
        )

        assert result.id == 1
        assert result.topic_id == 2
        assert result.sort_order == 20
        assert result.title == "problem x"
        assert result.description == "new description"
        assert result.difficulty == Difficulty.HARD
        assert result.starter_code == "new code"

    def test_only_updates_target(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()
        make_problem(title="problem 2")

        problem_repository.update_one(id=1, description="new", session=db_session)

        untouched = problem_repository.get_one(2, db_session)
        assert untouched.title == "problem 2"
        assert untouched.description == "description 1"

    def test_duplicate_title(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()
        make_problem(title="problem 2")

        with pytest.raises(ConflictError):
            problem_repository.update_one(id=1, title="problem 2", session=db_session)

    def test_nonexistent_topic(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()

        with pytest.raises(ConflictError):
            problem_repository.update_one(id=1, topic_id=999, session=db_session)


class TestDeleteOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            problem_repository.delete_one(1, db_session)

    def test_no_match_with_existing_rows(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()

        with pytest.raises(NotFoundError):
            problem_repository.delete_one(2, db_session)
        assert len(problem_repository.get_all(db_session)) == 1

    def test_match(self, make_problem: ProblemMaker, db_session: Session) -> None:
        make_problem()

        problem_repository.delete_one(1, db_session)

        with pytest.raises(NotFoundError):
            problem_repository.get_one(1, db_session)
        assert len(problem_repository.get_all(db_session)) == 0

    def test_only_deletes_target(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()
        make_problem(title="problem 2")

        problem_repository.delete_one(1, db_session)

        remaining = problem_repository.get_all(db_session)
        assert [problem.id for problem in remaining] == [2]

    def test_twice_raises(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()
        problem_repository.delete_one(1, db_session)

        with pytest.raises(NotFoundError):
            problem_repository.delete_one(1, db_session)

    def test_does_not_delete_topic(
        self, topics: list[Topic], make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem()

        problem_repository.delete_one(1, db_session)

        assert db_session.get(Topic, 1) is topics[0]

    def test_cascades_to_evaluation_cases(
        self,
        make_problem: ProblemMaker,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_problem()
        make_problem(title="problem 2")
        make_evaluation_case(problem_id=1)
        make_evaluation_case(problem_id=1, sort_order=20)
        make_evaluation_case(problem_id=2)

        problem_repository.delete_one(1, db_session)

        remaining = db_session.scalars(select(EvaluationCase)).all()
        assert [case.problem_id for case in remaining] == [2]

    def test_cascades_to_submissions(
        self,
        make_user: UserMaker,
        make_problem: ProblemMaker,
        make_submission: SubmissionMaker,
        db_session: Session,
    ) -> None:
        make_user()
        make_problem()
        make_problem(title="problem 2")
        make_submission(problem_id=1)
        make_submission(problem_id=1, accepted=False)
        make_submission(problem_id=2)

        problem_repository.delete_one(1, db_session)

        remaining = db_session.scalars(select(Submission)).all()
        assert [submission.problem_id for submission in remaining] == [2]
