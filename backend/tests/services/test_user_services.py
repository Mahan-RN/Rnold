from datetime import datetime
from typing import TypedDict

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.exceptions.user_exceptions import (
    LastAdminDeletionError,
    UserConflictError,
    UserNotFoundError,
)
from src.models import Problem, Role, Submission
from src.services import user_services
from tests.factory_types import (
    ProblemMaker,
    SubmissionMaker,
    TopicMaker,
    UserMaker,
)


class UserData(TypedDict):
    github_id: int
    github_email: str
    username: str
    role: Role


class TestGetOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(UserNotFoundError):
            user_services.get_one(-1, db_session)

    def test_no_match_with_existing_rows(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user()
        with pytest.raises(UserNotFoundError):
            user_services.get_one(-2, db_session)

    def test_match(self, make_user: UserMaker, db_session: Session) -> None:
        make_user()
        make_user(
            github_id=-2,
            github_email="user2@email.com",
            username="user 2",
            role=Role.ADMIN,
        )

        result = user_services.get_one(-2, db_session)

        assert result.github_id == -2
        assert result.github_email == "user2@email.com"
        assert result.username == "user 2"
        assert result.role == Role.ADMIN


class TestGetAll:
    def test_empty(self, db_session: Session) -> None:
        assert len(user_services.get_all(db_session)) == 0

    def test_multiple(self, make_user: UserMaker, db_session: Session) -> None:
        make_user()
        make_user(github_id=-2, username="user 2")

        result = user_services.get_all(db_session)

        assert len(result) == 2
        assert {user.github_id for user in result} == {-1, -2}

    def test_ordered_by_username(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user(github_id=-1, username="charlie")
        make_user(github_id=-2, username="alice")
        make_user(github_id=-3, username="bob")

        result = user_services.get_all(db_session)

        assert [user.username for user in result] == ["alice", "bob", "charlie"]
        assert [user.github_id for user in result] == [-2, -3, -1]


class TestInsertOne:
    def setup_method(self) -> None:
        self.user_1: UserData = {
            "github_id": -1,
            "github_email": "user1@email.com",
            "username": "user 1",
            "role": Role.USER,
        }
        self.user_2: UserData = {
            "github_id": -2,
            "github_email": "user2@email.com",
            "username": "user 2",
            "role": Role.USER,
        }
        self.admin_1: UserData = {
            "github_id": -3,
            "github_email": "admin1@email.com",
            "username": "admin 1",
            "role": Role.ADMIN,
        }

    def test_insert_user(self, db_session: Session) -> None:
        result = user_services.insert_one(**self.user_1, session=db_session)

        assert result.github_id == -1
        assert result.github_email == "user1@email.com"
        assert result.username == "user 1"
        assert result.role == Role.USER
        assert len(result.submissions) == 0
        assert isinstance(result.created_at, datetime)
        assert isinstance(result.last_login, datetime)
        assert user_services.get_one(-1, db_session) is result

    def test_insert_admin(self, db_session: Session) -> None:
        result = user_services.insert_one(**self.admin_1, session=db_session)

        assert result.github_id == -3
        assert result.github_email == "admin1@email.com"
        assert result.username == "admin 1"
        assert result.role == Role.ADMIN

    def test_default_role_is_user(self, db_session: Session) -> None:
        result = user_services.insert_one(
            github_id=-1,
            github_email="user1@email.com",
            username="user 1",
            session=db_session,
        )

        assert result.role == Role.USER

    def test_insert_multiple(self, db_session: Session) -> None:
        user_services.insert_one(**self.user_1, session=db_session)
        user_services.insert_one(**self.user_2, session=db_session)
        user_services.insert_one(**self.admin_1, session=db_session)

        result = user_services.get_all(db_session)

        assert {user.github_id for user in result} == {-1, -2, -3}

    def test_duplicate_email_and_username_allowed(self, db_session: Session) -> None:
        # Only github_id is unique.
        self.user_2["github_email"] = self.user_1["github_email"]
        self.user_2["username"] = self.user_1["username"]
        user_services.insert_one(**self.user_1, session=db_session)
        result = user_services.insert_one(**self.user_2, session=db_session)

        assert result.github_id == -2
        assert len(user_services.get_all(db_session)) == 2

    def test_duplicate_github_id(self, db_session: Session) -> None:
        user_services.insert_one(**self.user_1, session=db_session)
        self.user_2["github_id"] = self.user_1["github_id"]

        with pytest.raises(UserConflictError):
            user_services.insert_one(**self.user_2, session=db_session)


class TestUpdateOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(UserNotFoundError):
            user_services.update_one(-1, db_session)

    def test_no_match_with_existing_rows(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user()
        with pytest.raises(UserNotFoundError):
            user_services.update_one(-2, db_session, username="new")

    def test_no_fields_is_noop(self, make_user: UserMaker, db_session: Session) -> None:
        make_user()

        result = user_services.update_one(-1, db_session)

        assert result.github_id == -1
        assert result.github_email == "user1@email.com"
        assert result.username == "user 1"
        assert result.role == Role.USER

    def test_match_username(self, make_user: UserMaker, db_session: Session) -> None:
        make_user()

        result = user_services.update_one(-1, db_session, username="new name")

        assert result.github_id == -1
        assert result.github_email == "user1@email.com"
        assert result.username == "new name"
        assert result.role == Role.USER

    def test_match_username_empty_string(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        # "" is falsy but not None, so it must still be applied.
        make_user()

        result = user_services.update_one(-1, db_session, username="")

        assert result.username == ""

    def test_match_role_promote(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user()

        result = user_services.update_one(-1, db_session, role=Role.ADMIN)

        assert result.github_id == -1
        assert result.github_email == "user1@email.com"
        assert result.username == "user 1"
        assert result.role == Role.ADMIN

    def test_match_role_demote(self, make_user: UserMaker, db_session: Session) -> None:
        make_user(role=Role.ADMIN)
        make_user(github_id=-2, username="admin 2", role=Role.ADMIN)

        result = user_services.update_one(-1, db_session, role=Role.USER)

        assert result.role == Role.USER

    def test_match_all(self, make_user: UserMaker, db_session: Session) -> None:
        make_user()

        result = user_services.update_one(
            github_id=-1, session=db_session, username="new name", role=Role.ADMIN
        )

        assert result.github_id == -1
        assert result.github_email == "user1@email.com"
        assert result.username == "new name"
        assert result.role == Role.ADMIN

    def test_only_updates_target(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user()
        make_user(github_id=-2, username="user 2")

        user_services.update_one(-1, db_session, username="new", role=Role.ADMIN)

        untouched = user_services.get_one(-2, db_session)
        assert untouched.username == "user 2"
        assert untouched.role == Role.USER


class TestDeleteOne:
    def test_no_match(self, db_session: Session) -> None:
        with pytest.raises(UserNotFoundError):
            user_services.delete_one(-1, db_session)

    def test_no_match_with_existing_rows(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user()

        with pytest.raises(UserNotFoundError):
            user_services.delete_one(-2, db_session)
        assert len(user_services.get_all(db_session)) == 1

    def test_match(self, make_user: UserMaker, db_session: Session) -> None:
        make_user()

        user_services.delete_one(-1, db_session)

        with pytest.raises(UserNotFoundError):
            user_services.get_one(-1, db_session)
        assert len(user_services.get_all(db_session)) == 0

    def test_only_deletes_target(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user()
        make_user(github_id=-2, username="user 2")

        user_services.delete_one(-1, db_session)

        remaining = user_services.get_all(db_session)
        assert [user.github_id for user in remaining] == [-2]

    def test_twice_raises(self, make_user: UserMaker, db_session: Session) -> None:
        make_user()
        user_services.delete_one(-1, db_session)

        with pytest.raises(UserNotFoundError):
            user_services.delete_one(-1, db_session)

    def test_cascades_to_submissions(
        self,
        make_user: UserMaker,
        make_topic: TopicMaker,
        make_problem: ProblemMaker,
        make_submission: SubmissionMaker,
        db_session: Session,
    ) -> None:
        make_user()
        make_user(github_id=-2, username="user 2")
        make_topic()
        make_problem()
        make_submission(user_id=-1)
        make_submission(user_id=-1, accepted=False)
        make_submission(user_id=-2)

        user_services.delete_one(-1, db_session)

        remaining = db_session.scalars(select(Submission)).all()
        assert [submission.user_id for submission in remaining] == [-2]

    def test_does_not_delete_problems(
        self,
        make_user: UserMaker,
        make_topic: TopicMaker,
        make_problem: ProblemMaker,
        make_submission: SubmissionMaker,
        db_session: Session,
    ) -> None:
        make_user()
        make_topic()
        problem = make_problem()
        make_submission()

        user_services.delete_one(-1, db_session)

        assert db_session.get(Problem, 1) is problem


class TestDeleteOneLastAdmin:
    def test_only_admin(self, make_user: UserMaker, db_session: Session) -> None:
        make_user(role=Role.ADMIN)

        with pytest.raises(LastAdminDeletionError):
            user_services.delete_one(-1, db_session)
        assert user_services.get_one(-1, db_session).role == Role.ADMIN

    def test_only_admin_with_other_users(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user(role=Role.ADMIN)
        make_user(github_id=-2, username="user 2")
        make_user(github_id=-3, username="user 3")

        with pytest.raises(LastAdminDeletionError):
            user_services.delete_one(-1, db_session)
        assert len(user_services.get_all(db_session)) == 3

    def test_one_of_multiple_admins(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user(role=Role.ADMIN)
        make_user(github_id=-2, username="admin 2", role=Role.ADMIN)

        user_services.delete_one(-1, db_session)

        remaining = user_services.get_all(db_session)
        assert [user.github_id for user in remaining] == [-2]

    def test_admins_until_last(self, make_user: UserMaker, db_session: Session) -> None:
        make_user(role=Role.ADMIN)
        make_user(github_id=-2, username="admin 2", role=Role.ADMIN)
        user_services.delete_one(-1, db_session)

        with pytest.raises(LastAdminDeletionError):
            user_services.delete_one(-2, db_session)

    def test_user_when_no_admins(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user()

        user_services.delete_one(-1, db_session)

        assert len(user_services.get_all(db_session)) == 0

    def test_user_when_one_admin(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user(role=Role.ADMIN)
        make_user(github_id=-2, username="user 2")

        user_services.delete_one(-2, db_session)

        remaining = user_services.get_all(db_session)
        assert [user.github_id for user in remaining] == [-1]

    def test_demoted_admin_not_counted(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user(role=Role.ADMIN)
        make_user(github_id=-2, username="admin 2", role=Role.ADMIN)
        user_services.update_one(-2, db_session, role=Role.USER)

        with pytest.raises(LastAdminDeletionError):
            user_services.delete_one(-1, db_session)


class TestUpdateOneLastAdmin:
    def test_demote_only_admin(self, make_user: UserMaker, db_session: Session) -> None:
        make_user(role=Role.ADMIN)
        make_user(github_id=-2, username="user 2")

        with pytest.raises(LastAdminDeletionError):
            user_services.update_one(-1, db_session, role=Role.USER)
        assert user_services.get_one(-1, db_session).role == Role.ADMIN

    def test_keep_only_admin_as_admin(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user(role=Role.ADMIN)

        result = user_services.update_one(-1, db_session, role=Role.ADMIN)

        assert result.role == Role.ADMIN

    def test_rename_only_admin(self, make_user: UserMaker, db_session: Session) -> None:
        make_user(role=Role.ADMIN)

        result = user_services.update_one(-1, db_session, username="renamed")

        assert result.username == "renamed"
        assert result.role == Role.ADMIN

    def test_demote_user_when_one_admin(
        self, make_user: UserMaker, db_session: Session
    ) -> None:
        make_user(role=Role.ADMIN)
        make_user(github_id=-2, username="user 2")

        result = user_services.update_one(-2, db_session, role=Role.USER)

        assert result.role == Role.USER
