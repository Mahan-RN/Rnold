from typing import TypedDict

import pytest
from sqlalchemy.orm import Session

from src.exceptions.repository_exceptions import ConflictError, NotFoundError
from src.models import Problem
from src.repository import evaluation_case_repository
from tests.factory_types import EvaluationCaseMaker, ProblemMaker, TopicMaker


class EvaluationCaseData(TypedDict):
    problem_id: int
    sort_order: int
    code: str


@pytest.fixture(autouse=True)
def problems(make_topic: TopicMaker, make_problem: ProblemMaker) -> list[Problem]:
    """A topic with two problems (IDs 1 and 2) to attach evaluation cases to."""
    make_topic()
    return [make_problem(), make_problem(title="problem 2", sort_order=20)]


class TestGetOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            evaluation_case_repository.get_one(1, db_session)

    def test_no_match_with_existing_rows(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()
        with pytest.raises(NotFoundError):
            evaluation_case_repository.get_one(2, db_session)

    def test_match(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()
        make_evaluation_case(problem_id=2, code="some other code", sort_order=20)

        result = evaluation_case_repository.get_one(2, db_session)

        assert result.id == 2
        assert result.problem_id == 2
        assert result.sort_order == 20
        assert result.code == "some other code"


class TestGetByUniqueConstraint:
    def test_no_match_empty(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            evaluation_case_repository.get_by_unique_constraint(1, 10, db_session)

    def test_no_match_wrong_problem_id(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()
        with pytest.raises(NotFoundError):
            evaluation_case_repository.get_by_unique_constraint(2, 10, db_session)

    def test_no_match_wrong_sort_order(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()
        with pytest.raises(NotFoundError):
            evaluation_case_repository.get_by_unique_constraint(1, 20, db_session)

    def test_match(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()
        make_evaluation_case(code="some other code", sort_order=20)
        make_evaluation_case(problem_id=2, code="problem 2 code")

        result = evaluation_case_repository.get_by_unique_constraint(1, 20, db_session)

        assert result.id == 2
        assert result.problem_id == 1
        assert result.sort_order == 20
        assert result.code == "some other code"


class TestGetAll:
    def test_empty(self, db_session: Session) -> None:
        assert len(evaluation_case_repository.get_all(db_session)) == 0

    def test_multiple(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()
        make_evaluation_case(problem_id=2)

        result = evaluation_case_repository.get_all(db_session)

        assert len(result) == 2
        assert {case.problem_id for case in result} == {1, 2}
        assert all(case.sort_order == 10 for case in result)

    def test_ordered_by_sort_order(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case(sort_order=30)
        make_evaluation_case(problem_id=2, sort_order=10)
        make_evaluation_case(sort_order=20)

        result = evaluation_case_repository.get_all(db_session)

        assert [case.sort_order for case in result] == [10, 20, 30]
        assert [case.id for case in result] == [2, 3, 1]


class TestInsertOne:
    def setup_method(self) -> None:
        self.evaluation_case_1: EvaluationCaseData = {
            "problem_id": 1,
            "sort_order": 10,
            "code": "some code",
        }
        self.evaluation_case_2: EvaluationCaseData = {
            "problem_id": 2,
            "sort_order": 20,
            "code": "some other code",
        }

    def test_insert_one(self, db_session: Session) -> None:
        result = evaluation_case_repository.insert_one(
            **self.evaluation_case_1, session=db_session
        )

        assert result.id == 1
        assert result.problem_id == 1
        assert result.sort_order == 10
        assert result.code == "some code"
        assert evaluation_case_repository.get_one(1, db_session) is result

    def test_insert_multiple(self, db_session: Session) -> None:
        first = evaluation_case_repository.insert_one(
            **self.evaluation_case_1, session=db_session
        )
        second = evaluation_case_repository.insert_one(
            **self.evaluation_case_2, session=db_session
        )

        assert first.id == 1
        assert second.id == 2
        assert second.problem_id == 2
        assert second.sort_order == 20
        assert second.code == "some other code"
        assert len(evaluation_case_repository.get_all(db_session)) == 2

    def test_resolves_problem_relationship(
        self, problems: list[Problem], db_session: Session
    ) -> None:
        result = evaluation_case_repository.insert_one(
            **self.evaluation_case_1, session=db_session
        )

        assert result.problem is problems[0]

    def test_same_sort_order_different_problems(self, db_session: Session) -> None:
        self.evaluation_case_2["sort_order"] = self.evaluation_case_1["sort_order"]
        evaluation_case_repository.insert_one(
            **self.evaluation_case_1, session=db_session
        )
        result = evaluation_case_repository.insert_one(
            **self.evaluation_case_2, session=db_session
        )

        assert result.problem_id == 2
        assert result.sort_order == 10

    def test_same_problem_different_sort_order(self, db_session: Session) -> None:
        self.evaluation_case_2["problem_id"] = self.evaluation_case_1["problem_id"]
        evaluation_case_repository.insert_one(
            **self.evaluation_case_1, session=db_session
        )
        result = evaluation_case_repository.insert_one(
            **self.evaluation_case_2, session=db_session
        )

        assert result.problem_id == 1
        assert result.sort_order == 20

    def test_duplicate_problem_and_sort_order(self, db_session: Session) -> None:
        evaluation_case_repository.insert_one(
            **self.evaluation_case_1, session=db_session
        )
        self.evaluation_case_2["problem_id"] = self.evaluation_case_1["problem_id"]
        self.evaluation_case_2["sort_order"] = self.evaluation_case_1["sort_order"]

        with pytest.raises(ConflictError):
            evaluation_case_repository.insert_one(
                **self.evaluation_case_2, session=db_session
            )


class TestUpdateOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            evaluation_case_repository.update_one(id=1, session=db_session)

    def test_no_match_with_existing_rows(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()
        with pytest.raises(NotFoundError):
            evaluation_case_repository.update_one(
                id=2, session=db_session, code="new code"
            )

    def test_no_fields_is_noop(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()

        result = evaluation_case_repository.update_one(id=1, session=db_session)

        assert result.id == 1
        assert result.problem_id == 1
        assert result.sort_order == 10
        assert result.code == "some code"

    def test_match_problem_id(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        evaluation_case = make_evaluation_case()

        result = evaluation_case_repository.update_one(
            id=evaluation_case.id, session=db_session, problem_id=2
        )

        assert result.id == 1
        assert result.problem_id == 2
        assert result.sort_order == 10
        assert result.code == "some code"

    def test_match_sort_order(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        evaluation_case = make_evaluation_case()

        result = evaluation_case_repository.update_one(
            id=evaluation_case.id, session=db_session, sort_order=20
        )

        assert result.id == 1
        assert result.problem_id == 1
        assert result.sort_order == 20
        assert result.code == "some code"

    def test_match_sort_order_zero(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        # 0 is falsy but not None, so it must still be applied.
        evaluation_case = make_evaluation_case()

        result = evaluation_case_repository.update_one(
            id=evaluation_case.id, session=db_session, sort_order=0
        )

        assert result.sort_order == 0

    def test_match_code(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        evaluation_case = make_evaluation_case()

        result = evaluation_case_repository.update_one(
            id=evaluation_case.id, session=db_session, code="new code"
        )

        assert result.id == 1
        assert result.problem_id == 1
        assert result.sort_order == 10
        assert result.code == "new code"

    def test_match_code_empty_string(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        # "" is falsy but not None, so it must still be applied.
        evaluation_case = make_evaluation_case()

        result = evaluation_case_repository.update_one(
            id=evaluation_case.id, session=db_session, code=""
        )

        assert result.code == ""

    def test_match_all(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        evaluation_case = make_evaluation_case()

        result = evaluation_case_repository.update_one(
            id=evaluation_case.id,
            session=db_session,
            problem_id=2,
            sort_order=20,
            code="new code",
        )

        assert result.id == 1
        assert result.problem_id == 2
        assert result.sort_order == 20
        assert result.code == "new code"

    def test_only_updates_target(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()
        make_evaluation_case(sort_order=20)

        evaluation_case_repository.update_one(id=1, session=db_session, code="new")

        untouched = evaluation_case_repository.get_one(2, db_session)
        assert untouched.code == "some code"
        assert untouched.sort_order == 20

    def test_duplicate_sort_order(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()
        make_evaluation_case(sort_order=20)

        with pytest.raises(ConflictError):
            evaluation_case_repository.update_one(
                id=2, session=db_session, sort_order=10
            )

    def test_duplicate_problem_id(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()
        make_evaluation_case(problem_id=2)

        with pytest.raises(ConflictError):
            evaluation_case_repository.update_one(
                id=2, session=db_session, problem_id=1
            )


class TestDeleteOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            evaluation_case_repository.delete_one(1, db_session)

    def test_no_match_with_existing_rows(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()

        with pytest.raises(NotFoundError):
            evaluation_case_repository.delete_one(2, db_session)
        assert len(evaluation_case_repository.get_all(db_session)) == 1

    def test_match(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()

        evaluation_case_repository.delete_one(1, db_session)

        with pytest.raises(NotFoundError):
            evaluation_case_repository.get_one(1, db_session)
        assert len(evaluation_case_repository.get_all(db_session)) == 0

    def test_only_deletes_target(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()
        make_evaluation_case(sort_order=20)

        evaluation_case_repository.delete_one(1, db_session)

        remaining = evaluation_case_repository.get_all(db_session)
        assert len(remaining) == 1
        assert remaining[0].id == 2

    def test_twice_raises(
        self,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()
        evaluation_case_repository.delete_one(1, db_session)

        with pytest.raises(NotFoundError):
            evaluation_case_repository.delete_one(1, db_session)

    def test_does_not_delete_problem(
        self,
        problems: list[Problem],
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_evaluation_case()

        evaluation_case_repository.delete_one(1, db_session)

        assert db_session.get(Problem, 1) is problems[0]
