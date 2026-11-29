from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine
from sqlalchemy.engine.interfaces import DBAPIConnection
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import ConnectionPoolEntry, StaticPool

from src.database import Base, get_db
from src.dependency import get_current_user
from src.main import app
from src.models import (
    Difficulty,
    EvaluationCase,
    Problem,
    Role,
    Submission,
    Topic,
    User,
)
from tests.factory_types import (
    EvaluationCaseMaker,
    OverrideGetDBMaker,
    ProblemMaker,
    SubmissionMaker,
    TopicMaker,
    UserMaker,
)


@event.listens_for(Engine, "connect")
def set_sqlite_pragma(
    dbapi_connection: DBAPIConnection, connection_record: ConnectionPoolEntry
) -> None:
    # the sqlite3 driver will not set PRAGMA foreign_keys
    # if autocommit=False; set to True temporarily
    ac = dbapi_connection.autocommit
    dbapi_connection.autocommit = True

    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()

    # restore previous autocommit setting
    dbapi_connection.autocommit = ac


test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    bind=test_engine, autoflush=False, expire_on_commit=False
)


@pytest.fixture()
def db_session() -> Generator[Session]:
    Base.metadata.create_all(bind=test_engine)
    session = TestingSessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=test_engine)


@pytest.fixture()
def unauth_client(db_session: Session) -> Generator[TestClient]:
    app.dependency_overrides[get_db] = _make_override_get_db(db_session)
    # Persist seeded data so tests can roll back to verify a router committed
    db_session.commit()
    test_client = TestClient(app)
    yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_user_client(current_user: User, db_session: Session) -> Generator[TestClient]:
    app.dependency_overrides[get_db] = _make_override_get_db(db_session)
    # Persist seeded data so tests can roll back to verify a router committed
    db_session.commit()
    app.dependency_overrides[get_current_user] = lambda: current_user
    test_client = TestClient(app)
    yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def auth_admin_client(
    current_admin: User, db_session: Session
) -> Generator[TestClient]:
    app.dependency_overrides[get_db] = _make_override_get_db(db_session)
    # Persist seeded data so tests can roll back to verify a router committed
    db_session.commit()
    app.dependency_overrides[get_current_user] = lambda: current_admin
    test_client = TestClient(app)
    yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def current_user(make_user: UserMaker) -> User:
    return make_user()


@pytest.fixture()
def current_admin(make_user: UserMaker) -> User:
    return make_user(role=Role.ADMIN)


def _make_override_get_db(session: Session) -> OverrideGetDBMaker:
    def _make() -> Generator[Session]:
        yield session

    return _make


### Factories


@pytest.fixture()
def make_topic(db_session: Session) -> TopicMaker:
    def _make(
        name: str = "topic 1", description: str = "description 1", sort_order: int = 10
    ) -> Topic:
        topic = Topic(name, description, sort_order)
        db_session.add(topic)
        db_session.flush()
        return topic

    return _make


@pytest.fixture()
def make_problem(db_session: Session) -> ProblemMaker:
    def _make(
        topic_id: int = 1,
        sort_order: int = 10,
        title: str = "problem 1",
        description: str = "description 1",
        difficulty: Difficulty = Difficulty.EASY,
        starter_code: str = "some code",
    ) -> Problem:
        problem = Problem(
            topic_id, sort_order, title, description, difficulty, starter_code
        )
        db_session.add(problem)
        db_session.flush()
        return problem

    return _make


@pytest.fixture()
def make_evaluation_case(db_session: Session) -> EvaluationCaseMaker:
    def _make(
        problem_id: int = 1, code: str = "some code", sort_order: int = 10
    ) -> EvaluationCase:
        evaluation_case = EvaluationCase(problem_id, code, sort_order)
        db_session.add(evaluation_case)
        db_session.flush()
        return evaluation_case

    return _make


@pytest.fixture()
def make_user(db_session: Session) -> UserMaker:
    def _make(
        github_id: int = -1,
        github_email: str = "user1@email.com",
        username: str = "user 1",
        role: Role = Role.USER,
    ) -> User:
        user = User(github_id, github_email, username, role)
        db_session.add(user)
        db_session.flush()
        return user

    return _make


@pytest.fixture()
def make_submission(db_session: Session) -> SubmissionMaker:
    def _make(
        user_id: int = -1, problem_id: int = 1, accepted: bool = True
    ) -> Submission:
        submission = Submission(user_id, problem_id, accepted)
        db_session.add(submission)
        db_session.flush()
        return submission

    return _make
