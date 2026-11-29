import json
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.exceptions.topic_exceptions import TopicConflictError
from src.exceptions.topic_parser_exceptions import InvalidTopicTemplateFormatError
from src.models import Problem, Topic
from src.services import topic_parser
from tests.factory_types import ProblemMaker, TopicMaker

DATA_DIR = Path(__file__).parent.parent / "data" / "topic_parser"
REAL_TOPICS_FILE = Path(__file__).parents[2] / "data" / "topics" / "topics.json"


def all_topics(session: Session) -> list[Topic]:
    return list(session.scalars(select(Topic).order_by(Topic.id)))


class TestLoadTopicData:
    def test_inserts_all_topics(self, db_session: Session) -> None:
        topic_parser.load_topic_data(db_session, DATA_DIR / "valid.json")

        topics = all_topics(db_session)
        assert [(topic.id, topic.name, topic.sort_order) for topic in topics] == [
            (1, "Test Topic", 10),
            (2, "Other Topic", 20),
        ]
        assert topics[0].description == "Description of the test topic."
        assert topics[1].description == "Description of the other topic."

    def test_empty_list(self, db_session: Session) -> None:
        topic_parser.load_topic_data(db_session, DATA_DIR / "empty_list.json")

        assert len(all_topics(db_session)) == 0

    def test_commits(self, db_session: Session) -> None:
        topic_parser.load_topic_data(db_session, DATA_DIR / "valid.json")
        db_session.rollback()

        assert len(all_topics(db_session)) == 2

    def test_reload_is_idempotent(self, db_session: Session) -> None:
        topic_parser.load_topic_data(db_session, DATA_DIR / "valid.json")
        topic_parser.load_topic_data(db_session, DATA_DIR / "valid.json")

        topics = all_topics(db_session)
        assert [(topic.id, topic.name) for topic in topics] == [
            (1, "Test Topic"),
            (2, "Other Topic"),
        ]

    def test_loads_real_topics_file(self, db_session: Session) -> None:
        topic_parser.load_topic_data(db_session, REAL_TOPICS_FILE)

        expected = json.loads(REAL_TOPICS_FILE.read_text())
        topics = all_topics(db_session)
        assert [(topic.name, topic.sort_order) for topic in topics] == [
            (entry["name"], entry["sort_order"]) for entry in expected
        ]


class TestLoadTopicDataUpdates:
    def test_updates_existing_topics_by_name(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic(name="Test Topic", description="old", sort_order=10)
        make_topic(name="Other Topic", description="old", sort_order=20)

        topic_parser.load_topic_data(db_session, DATA_DIR / "updated.json")

        topics = all_topics(db_session)
        assert [
            (topic.id, topic.name, topic.description, topic.sort_order)
            for topic in topics
        ] == [
            (1, "Test Topic", "Updated description of the test topic.", 30),
            (2, "Other Topic", "Updated description of the other topic.", 40),
        ]

    def test_inserts_missing_and_updates_existing(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic(name="Test Topic", description="old", sort_order=10)

        topic_parser.load_topic_data(db_session, DATA_DIR / "valid.json")

        topics = all_topics(db_session)
        assert [(topic.id, topic.name, topic.description) for topic in topics] == [
            (1, "Test Topic", "Description of the test topic."),
            (2, "Other Topic", "Description of the other topic."),
        ]

    def test_keeps_topics_not_in_file(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic(name="Unlisted Topic", sort_order=99)

        topic_parser.load_topic_data(db_session, DATA_DIR / "valid.json")

        assert [topic.name for topic in all_topics(db_session)] == [
            "Unlisted Topic",
            "Test Topic",
            "Other Topic",
        ]

    def test_keeps_problems_of_updated_topic(
        self, make_topic: TopicMaker, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_topic(name="Test Topic", sort_order=10)
        make_problem(topic_id=1)

        topic_parser.load_topic_data(db_session, DATA_DIR / "updated.json")

        problem = db_session.scalars(select(Problem)).one()
        assert problem.topic_id == 1

    @pytest.mark.xfail(
        strict=True,
        raises=TopicConflictError,
        reason="Topics are updated one at a time and sort_order is unique, so "
        "swapping two existing topics' sort_order conflicts on the first update.",
    )
    def test_reorders_existing_topics(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic(name="Test Topic", sort_order=10)
        make_topic(name="Other Topic", sort_order=20)

        topic_parser.load_topic_data(db_session, DATA_DIR / "reordered.json")

        topics = all_topics(db_session)
        assert [(topic.name, topic.sort_order) for topic in topics] == [
            ("Test Topic", 20),
            ("Other Topic", 10),
        ]


class TestLoadTopicDataInvalidFile:
    @pytest.mark.parametrize(
        "file",
        [
            "not_a_list.json",
            "missing_field.json",
            "wrong_type.json",
            "non_object_entry.json",
            "null_entry.json",
        ],
    )
    def test_raises_format_error(self, file: str, db_session: Session) -> None:
        with pytest.raises(InvalidTopicTemplateFormatError):
            topic_parser.load_topic_data(db_session, DATA_DIR / file)
        assert len(all_topics(db_session)) == 0

    def test_duplicate_sort_order_in_file(self, db_session: Session) -> None:
        with pytest.raises(TopicConflictError):
            topic_parser.load_topic_data(
                db_session, DATA_DIR / "duplicate_sort_order.json"
            )

    def test_sort_order_taken_by_other_topic(
        self, make_topic: TopicMaker, db_session: Session
    ) -> None:
        make_topic(name="Unlisted Topic", sort_order=10)

        with pytest.raises(TopicConflictError):
            topic_parser.load_topic_data(db_session, DATA_DIR / "valid.json")

    def test_invalid_json(self, db_session: Session) -> None:
        with pytest.raises(json.JSONDecodeError):
            topic_parser.load_topic_data(db_session, DATA_DIR / "invalid_json.json")

    def test_missing_file(self, db_session: Session) -> None:
        with pytest.raises(FileNotFoundError):
            topic_parser.load_topic_data(db_session, DATA_DIR / "does_not_exist.json")
