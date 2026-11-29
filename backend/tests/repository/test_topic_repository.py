from typing import TypedDict

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.exceptions.repository_exceptions import ConflictError, NotFoundError
from src.models import EvaluationCase, Problem, Submission
from src.repository import topic_respository
from tests.factory_types import (
    EvaluationCaseMaker,
    ProblemMaker,
    SubmissionMaker,
    TopicMaker,
    UserMaker,
)


class TopicData(TypedDict):
    name: str
    description: str
    sort_order: int


class TestGetOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            topic_respository.get_one(1, db_session)

    def test_no_match_with_existing_rows(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic()
        with pytest.raises(NotFoundError):
            topic_respository.get_one(2, db_session)

    def test_match(self, make_topic: TopicMaker, db_session: Session) -> None:
        make_topic()
        make_topic(name="topic 2", description="description 2", sort_order=20)

        result = topic_respository.get_one(2, db_session)

        assert result.id == 2
        assert result.name == "topic 2"
        assert result.description == "description 2"
        assert result.sort_order == 20


class TestGetByName:
    def test_no_match_empty(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            topic_respository.get_by_name("topic 1", db_session)

    def test_no_match(self, make_topic: TopicMaker, db_session: Session) -> None:
        make_topic()
        make_topic(name="topic 2", sort_order=20)

        with pytest.raises(NotFoundError):
            topic_respository.get_by_name("topic x", db_session)

    def test_case_sensitive(self, make_topic: TopicMaker, db_session: Session) -> None:
        make_topic()

        with pytest.raises(NotFoundError):
            topic_respository.get_by_name("Topic 1", db_session)

    def test_match(self, make_topic: TopicMaker, db_session: Session) -> None:
        make_topic()
        make_topic(name="topic 2", sort_order=20)

        result = topic_respository.get_by_name("topic 2", db_session)

        assert result.id == 2
        assert result.name == "topic 2"


class TestGetAll:
    def test_empty(self, db_session: Session) -> None:
        assert len(topic_respository.get_all(db_session)) == 0

    def test_multiple(self, make_topic: TopicMaker, db_session: Session) -> None:
        make_topic()
        make_topic(name="topic 2", sort_order=20)

        result = topic_respository.get_all(db_session)

        assert len(result) == 2
        assert {topic.name for topic in result} == {"topic 1", "topic 2"}

    def test_ordered_by_sort_order(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic(sort_order=30)
        make_topic(name="topic 2", sort_order=10)
        make_topic(name="topic 3", sort_order=20)

        result = topic_respository.get_all(db_session)

        assert [topic.sort_order for topic in result] == [10, 20, 30]
        assert [topic.id for topic in result] == [2, 3, 1]


class TestInsertOne:
    def setup_method(self) -> None:
        self.topic_1: TopicData = {
            "name": "topic 1",
            "description": "description 1",
            "sort_order": 10,
        }
        self.topic_2: TopicData = {
            "name": "topic 2",
            "description": "description 2",
            "sort_order": 20,
        }

    def test_insert_one(self, db_session: Session) -> None:
        result = topic_respository.insert_one(**self.topic_1, session=db_session)

        assert result.id == 1
        assert result.name == "topic 1"
        assert result.description == "description 1"
        assert result.sort_order == 10
        assert len(result.problems) == 0
        assert topic_respository.get_one(1, db_session) is result

    def test_insert_multiple(self, db_session: Session) -> None:
        first = topic_respository.insert_one(**self.topic_1, session=db_session)
        second = topic_respository.insert_one(**self.topic_2, session=db_session)

        assert first.id == 1
        assert second.id == 2
        assert second.name == "topic 2"
        assert second.description == "description 2"
        assert second.sort_order == 20
        assert len(topic_respository.get_all(db_session)) == 2

    def test_duplicate_description_allowed(self, db_session: Session) -> None:
        # Only name and sort_order are unique.
        self.topic_2["description"] = self.topic_1["description"]
        topic_respository.insert_one(**self.topic_1, session=db_session)
        result = topic_respository.insert_one(**self.topic_2, session=db_session)

        assert result.description == "description 1"

    def test_duplicate_name(self, db_session: Session) -> None:
        topic_respository.insert_one(**self.topic_1, session=db_session)
        self.topic_2["name"] = self.topic_1["name"]

        with pytest.raises(ConflictError):
            topic_respository.insert_one(**self.topic_2, session=db_session)

    def test_duplicate_sort_order(self, db_session: Session) -> None:
        topic_respository.insert_one(**self.topic_1, session=db_session)
        self.topic_2["sort_order"] = self.topic_1["sort_order"]

        with pytest.raises(ConflictError):
            topic_respository.insert_one(**self.topic_2, session=db_session)


class TestUpdateOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            topic_respository.update_one(id=1, session=db_session)

    def test_no_match_with_existing_rows(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic()
        with pytest.raises(NotFoundError):
            topic_respository.update_one(id=2, name="new", session=db_session)

    def test_no_fields_is_noop(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic()

        result = topic_respository.update_one(id=1, session=db_session)

        assert result.id == 1
        assert result.name == "topic 1"
        assert result.description == "description 1"
        assert result.sort_order == 10

    def test_match_name(self, make_topic: TopicMaker, db_session: Session) -> None:
        make_topic()

        result = topic_respository.update_one(id=1, name="new name", session=db_session)

        assert result.id == 1
        assert result.name == "new name"
        assert result.description == "description 1"
        assert result.sort_order == 10

    def test_match_name_unchanged(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        # Re-setting a topic's own name must not trip the unique constraint.
        make_topic()

        result = topic_respository.update_one(id=1, name="topic 1", session=db_session)

        assert result.name == "topic 1"

    def test_match_description(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic()

        result = topic_respository.update_one(
            id=1, description="new description", session=db_session
        )

        assert result.id == 1
        assert result.name == "topic 1"
        assert result.description == "new description"
        assert result.sort_order == 10

    def test_match_description_empty_string(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        # "" is falsy but not None, so it must still be applied.
        make_topic()

        result = topic_respository.update_one(id=1, description="", session=db_session)

        assert result.description == ""

    def test_match_sort_order(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic()

        result = topic_respository.update_one(id=1, sort_order=20, session=db_session)

        assert result.id == 1
        assert result.name == "topic 1"
        assert result.description == "description 1"
        assert result.sort_order == 20

    def test_match_sort_order_zero(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        # 0 is falsy but not None, so it must still be applied.
        make_topic()

        result = topic_respository.update_one(id=1, sort_order=0, session=db_session)

        assert result.sort_order == 0

    def test_match_sort_order_unchanged(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        # Re-setting a topic's own sort_order must not trip the unique constraint.
        make_topic()

        result = topic_respository.update_one(id=1, sort_order=10, session=db_session)

        assert result.sort_order == 10

    def test_match_all(self, make_topic: TopicMaker, db_session: Session) -> None:
        make_topic()

        result = topic_respository.update_one(
            id=1,
            name="new name",
            description="new description",
            sort_order=20,
            session=db_session,
        )

        assert result.id == 1
        assert result.name == "new name"
        assert result.description == "new description"
        assert result.sort_order == 20

    def test_only_updates_target(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic()
        make_topic(name="topic 2", sort_order=20)

        topic_respository.update_one(id=1, description="new", session=db_session)

        untouched = topic_respository.get_one(2, db_session)
        assert untouched.name == "topic 2"
        assert untouched.description == "description 1"
        assert untouched.sort_order == 20

    def test_duplicate_name(self, make_topic: TopicMaker, db_session: Session) -> None:
        make_topic()
        make_topic(name="topic 2", sort_order=20)

        with pytest.raises(ConflictError):
            topic_respository.update_one(id=2, name="topic 1", session=db_session)

    def test_duplicate_sort_order(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic()
        make_topic(name="topic 2", sort_order=20)

        with pytest.raises(ConflictError):
            topic_respository.update_one(id=2, sort_order=10, session=db_session)


class TestDeleteOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(NotFoundError):
            topic_respository.delete_one(1, db_session)

    def test_no_match_with_existing_rows(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic()

        with pytest.raises(NotFoundError):
            topic_respository.delete_one(2, db_session)
        assert len(topic_respository.get_all(db_session)) == 1

    def test_match(self, make_topic: TopicMaker, db_session: Session) -> None:
        make_topic()

        topic_respository.delete_one(1, db_session)

        with pytest.raises(NotFoundError):
            topic_respository.get_one(1, db_session)
        assert len(topic_respository.get_all(db_session)) == 0

    def test_only_deletes_target(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic()
        make_topic(name="topic 2", sort_order=20)

        topic_respository.delete_one(1, db_session)

        remaining = topic_respository.get_all(db_session)
        assert [topic.id for topic in remaining] == [2]

    def test_twice_raises(self, make_topic: TopicMaker, db_session: Session) -> None:
        make_topic()
        topic_respository.delete_one(1, db_session)

        with pytest.raises(NotFoundError):
            topic_respository.delete_one(1, db_session)

    def test_frees_unique_values(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        # A deleted topic's name and sort_order can be reused.
        make_topic()
        topic_respository.delete_one(1, db_session)

        result = topic_respository.insert_one(
            name="topic 1",
            description="description 1",
            sort_order=10,
            session=db_session,
        )

        assert result.name == "topic 1"
        assert result.sort_order == 10


class TestDeleteOneCascade:
    def test_deletes_problems(
        self, make_topic: TopicMaker, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_topic()
        make_problem()
        make_problem(title="problem 2")

        topic_respository.delete_one(1, db_session)

        assert len(db_session.scalars(select(Problem)).all()) == 0

    def test_deletes_problems_not_loaded_in_session(
        self, make_topic: TopicMaker, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        # With passive_deletes=True the ORM does not load the children, so the
        # database's ON DELETE CASCADE must do the work.
        make_topic()
        make_problem()
        db_session.expunge_all()

        topic_respository.delete_one(1, db_session)

        assert len(db_session.scalars(select(Problem)).all()) == 0

    def test_only_deletes_problems_of_target(
        self, make_topic: TopicMaker, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_topic()
        make_topic(name="topic 2", sort_order=20)
        make_problem(topic_id=1)
        make_problem(topic_id=2, title="problem 2")

        topic_respository.delete_one(1, db_session)

        remaining = db_session.scalars(select(Problem)).all()
        assert [problem.topic_id for problem in remaining] == [2]

    def test_deletes_evaluation_cases_and_submissions(
        self,
        make_topic: TopicMaker,
        make_problem: ProblemMaker,
        make_evaluation_case: EvaluationCaseMaker,
        make_user: UserMaker,
        make_submission: SubmissionMaker,
        db_session: Session,
    ) -> None:
        make_topic()
        make_topic(name="topic 2", sort_order=20)
        make_problem(topic_id=1)
        make_problem(topic_id=2, title="problem 2")
        make_user()
        make_evaluation_case(problem_id=1)
        make_evaluation_case(problem_id=2)
        make_submission(problem_id=1)
        make_submission(problem_id=2)

        topic_respository.delete_one(1, db_session)

        cases = db_session.scalars(select(EvaluationCase)).all()
        submissions = db_session.scalars(select(Submission)).all()
        assert [case.problem_id for case in cases] == [2]
        assert [submission.problem_id for submission in submissions] == [2]
