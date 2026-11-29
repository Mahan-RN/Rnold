import logging
from pathlib import Path

import pytest
from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.exceptions.problem_parser_exceptions import (
    InvalidDataDirectoryError,
    InvalidPathError,
    InvalidProblemTemplateFormatError,
)
from src.exceptions.topic_exceptions import TopicNotFoundError
from src.models import Difficulty, EvaluationCase, Problem, Topic
from src.schemas.problem_parser import ParsedProblem, ParsedTestCase
from src.services import problem_parser
from src.services.problem_parser import ParserOutput
from tests.factory_types import EvaluationCaseMaker, ProblemMaker, TopicMaker

DATA_DIR = Path(__file__).parent.parent / "data" / "problem_parser"
TEMPLATES_DIR = DATA_DIR / "templates"


def read_template(name: str) -> str:
    return (TEMPLATES_DIR / name).read_text()


def make_parser_output(
    *,
    topic_name: str = "Test Topic",
    sort_order: int = 10,
    title: str = "problem 1",
    description: str = "description 1\n",
    difficulty: Difficulty = Difficulty.EASY,
    starter_code: str = "starter code\n",
    test_cases: list[tuple[int, str]] | None = None,
) -> ParserOutput:
    cases = [(10, "test code 1\n")] if test_cases is None else test_cases
    return {
        "problem": ParsedProblem(
            topic_name=topic_name,
            sort_order=sort_order,
            title=title,
            description=description,
            difficulty=difficulty,
            starter_code=starter_code,
        ),
        "test_cases": [
            ParsedTestCase(sort_order=case_sort_order, code=code)
            for case_sort_order, code in cases
        ],
    }


@pytest.fixture()
def topics(make_topic: TopicMaker) -> list[Topic]:
    """The two topics referenced by the templates in tests/data/problem_parser."""
    return [
        make_topic(name="Test Topic"),
        make_topic(name="Other Topic", sort_order=20),
    ]


class TestParseProblem:
    def test_problem_metadata(self) -> None:
        problem = problem_parser.parse_problem(read_template("valid.R"))["problem"]

        assert problem.topic_name == "Test Topic"
        assert problem.sort_order == 10
        assert problem.title == "Sum of Two Numbers"
        assert problem.difficulty == Difficulty.MEDIUM

    def test_description_lines_are_stripped(self) -> None:
        problem = problem_parser.parse_problem(read_template("valid.R"))["problem"]

        assert problem.description == (
            "You are given two numbers `num1` and `num2`.\nReturn their **sum**.\n"
        )

    def test_starter_code_keeps_indentation_and_drops_trailing_whitespace(
        self,
    ) -> None:
        problem = problem_parser.parse_problem(read_template("valid.R"))["problem"]

        assert problem.starter_code == (
            "SumTwo <- function(num1, num2) {\n\n    return(...)\n}\n"
        )

    def test_multiple_test_cases(self) -> None:
        test_cases = problem_parser.parse_problem(read_template("valid.R"))[
            "test_cases"
        ]

        assert [case.sort_order for case in test_cases] == [10, 20]
        assert test_cases[0].code == "testthat::expect_equal(SumTwo(0, 0), 0)\n"
        # Multi-line test case, with trailing whitespace dropped.
        assert test_cases[1].code == (
            "result <- SumTwo(1, 2)\ntestthat::expect_equal(result, 3)\n"
        )

    def test_single_test_case(self) -> None:
        output = problem_parser.parse_problem(read_template("single_test_case.R"))

        assert output["problem"].difficulty == Difficulty.EASY
        assert len(output["test_cases"]) == 1
        assert (
            output["test_cases"][0].code == "testthat::expect_equal(Identity(1), 1)\n"
        )

    def test_ignores_lines_outside_marked_blocks(self) -> None:
        output = problem_parser.parse_problem(read_template("ignored_lines.R"))
        problem = output["problem"]

        assert problem.difficulty == Difficulty.HARD
        assert problem.description == "Only this line is the description.\n"
        assert problem.starter_code == (
            "Ignored <- function() {\n    return(NULL)\n}\n"
        )
        assert output["test_cases"][0].code == "testthat::expect_null(Ignored())\n"

    @pytest.mark.parametrize(
        "path",
        sorted((Path(__file__).parents[2] / "data" / "problems").glob("*/*.R")),
        ids=lambda path: f"{path.parent.name}/{path.name}",
    )
    def test_parses_real_problem_templates(self, path: Path) -> None:
        output = problem_parser.parse_problem(path.read_text())

        assert output["problem"].title != ""
        assert len(output["test_cases"]) > 0

    def test_metadata_key_inside_body_is_not_metadata(self) -> None:
        problem = problem_parser.parse_problem(read_template("metadata_key_in_body.R"))[
            "problem"
        ]

        assert problem.title == "Metadata Key In Body"
        assert problem.description == "Rate the difficulty: from 1 to 3.\n"
        assert 'list(title: "value")' in problem.starter_code


class TestParseProblemInvalidTemplate:
    @pytest.mark.parametrize(
        "template",
        [
            "too_few_sections.R",
            "missing_preamble.R",
            "missing_problem.R",
            "wrong_section_order.R",
            "missing_test_case_tag.R",
            "no_test_cases.R",
            "empty_test_case_code.R",
            "missing_metadata_key.R",
            "missing_metadata_key_in_body.R",
        ],
    )
    def test_raises_format_error(self, template: str) -> None:
        with pytest.raises(InvalidProblemTemplateFormatError):
            problem_parser.parse_problem(read_template(template))

    def test_empty_text(self) -> None:
        with pytest.raises(InvalidProblemTemplateFormatError):
            problem_parser.parse_problem("")

    @pytest.mark.parametrize(
        "template",
        [
            "invalid_difficulty.R",
            "non_numeric_difficulty.R",
            "non_numeric_sort_order.R",
            "non_numeric_test_case_sort_order.R",
        ],
    )
    def test_raises_validation_error(self, template: str) -> None:
        with pytest.raises(ValidationError):
            problem_parser.parse_problem(read_template(template))


@pytest.mark.usefixtures("topics")
class TestWriteParserOutputToDb:
    def test_inserts_new_problem_and_test_cases(self, db_session: Session) -> None:
        output = problem_parser.parse_problem(read_template("valid.R"))

        problem_parser.write_parser_output_to_db(output, db_session)

        problem = db_session.scalars(select(Problem)).one()
        assert problem.topic_id == 1
        assert problem.sort_order == 10
        assert problem.title == "Sum of Two Numbers"
        assert problem.difficulty == Difficulty.MEDIUM
        assert problem.description == output["problem"].description
        assert problem.starter_code == output["problem"].starter_code
        cases = db_session.scalars(
            select(EvaluationCase).order_by(EvaluationCase.sort_order)
        ).all()
        assert [(case.problem_id, case.sort_order) for case in cases] == [
            (1, 10),
            (1, 20),
        ]
        assert [case.code for case in cases] == [
            case.code for case in output["test_cases"]
        ]

    def test_resolves_topic_by_name(self, db_session: Session) -> None:
        output = make_parser_output(topic_name="Other Topic")

        problem_parser.write_parser_output_to_db(output, db_session)

        assert db_session.scalars(select(Problem)).one().topic_id == 2

    def test_unknown_topic(self, db_session: Session) -> None:
        output = make_parser_output(topic_name="Unknown Topic")

        with pytest.raises(TopicNotFoundError):
            problem_parser.write_parser_output_to_db(output, db_session)

    def test_no_test_cases(self, db_session: Session) -> None:
        output = make_parser_output(test_cases=[])

        problem_parser.write_parser_output_to_db(output, db_session)

        assert len(db_session.scalars(select(Problem)).all()) == 1
        assert len(db_session.scalars(select(EvaluationCase)).all()) == 0

    def test_updates_existing_problem_by_title(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem(title="problem 1")
        output = make_parser_output(
            topic_name="Other Topic",
            sort_order=50,
            title="problem 1",
            description="new description\n",
            difficulty=Difficulty.HARD,
            starter_code="new code\n",
        )

        problem_parser.write_parser_output_to_db(output, db_session)

        problem = db_session.scalars(select(Problem)).one()
        assert problem.id == 1
        assert problem.topic_id == 2
        assert problem.sort_order == 50
        assert problem.description == "new description\n"
        assert problem.difficulty == Difficulty.HARD
        assert problem.starter_code == "new code\n"

    def test_does_not_touch_other_problems(
        self, make_problem: ProblemMaker, db_session: Session
    ) -> None:
        make_problem(title="existing problem")

        problem_parser.write_parser_output_to_db(
            make_parser_output(title="new problem"), db_session
        )

        problems = db_session.scalars(select(Problem).order_by(Problem.id)).all()
        assert [problem.title for problem in problems] == [
            "existing problem",
            "new problem",
        ]
        assert problems[0].description == "description 1"

    def test_updates_existing_test_case_by_sort_order(
        self,
        make_problem: ProblemMaker,
        make_evaluation_case: EvaluationCaseMaker,
        db_session: Session,
    ) -> None:
        make_problem(title="problem 1")
        make_evaluation_case(sort_order=10, code="old code")
        output = make_parser_output(test_cases=[(10, "new code\n"), (20, "added\n")])

        problem_parser.write_parser_output_to_db(output, db_session)

        cases = db_session.scalars(
            select(EvaluationCase).order_by(EvaluationCase.sort_order)
        ).all()
        assert [(case.id, case.sort_order, case.code) for case in cases] == [
            (1, 10, "new code\n"),
            (2, 20, "added\n"),
        ]

    def test_is_idempotent(self, db_session: Session) -> None:
        output = problem_parser.parse_problem(read_template("valid.R"))

        problem_parser.write_parser_output_to_db(output, db_session)
        problem_parser.write_parser_output_to_db(output, db_session)

        assert len(db_session.scalars(select(Problem)).all()) == 1
        assert len(db_session.scalars(select(EvaluationCase)).all()) == 2


class TestLoadProblemData:
    @pytest.mark.usefixtures("topics")
    def test_loads_all_problems(self, db_session: Session) -> None:
        problem_parser.load_problem_data(db_session, DATA_DIR / "valid_directory")

        problems = db_session.scalars(select(Problem)).all()
        assert {(problem.topic_id, problem.title) for problem in problems} == {
            (1, "Sum of Two Numbers"),
            (1, "Single Test Case"),  # lower-case .r extension is accepted
            (2, "Other Topic Problem"),
        }
        assert len(db_session.scalars(select(EvaluationCase)).all()) == 4

    @pytest.mark.usefixtures("topics")
    def test_ignores_non_template_files(self, db_session: Session) -> None:
        # valid_directory also holds a top-level .R file, a .txt file and a
        # nested .R file, all with invalid content. Parsing any of them would
        # raise, so a successful load shows they were skipped.
        problem_parser.load_problem_data(db_session, DATA_DIR / "valid_directory")

        assert len(db_session.scalars(select(Problem)).all()) == 3

    @pytest.mark.usefixtures("topics")
    def test_commits(self, db_session: Session) -> None:
        problem_parser.load_problem_data(db_session, DATA_DIR / "valid_directory")
        db_session.rollback()

        assert len(db_session.scalars(select(Problem)).all()) == 3

    @pytest.mark.usefixtures("topics")
    def test_reload_is_idempotent(self, db_session: Session) -> None:
        problem_parser.load_problem_data(db_session, DATA_DIR / "valid_directory")
        problem_parser.load_problem_data(db_session, DATA_DIR / "valid_directory")

        assert len(db_session.scalars(select(Problem)).all()) == 3
        assert len(db_session.scalars(select(EvaluationCase)).all()) == 4

    def test_empty_directory(self, tmp_path: Path, db_session: Session) -> None:
        problem_parser.load_problem_data(db_session, tmp_path)

        assert len(db_session.scalars(select(Problem)).all()) == 0

    def test_nonexistent_path(self, db_session: Session) -> None:
        with pytest.raises(InvalidPathError):
            problem_parser.load_problem_data(db_session, DATA_DIR / "does_not_exist")

    def test_path_is_a_file(self, db_session: Session) -> None:
        with pytest.raises(InvalidDataDirectoryError):
            problem_parser.load_problem_data(db_session, TEMPLATES_DIR / "valid.R")

    def test_missing_topic(self, db_session: Session) -> None:
        with pytest.raises(TopicNotFoundError):
            problem_parser.load_problem_data(db_session, DATA_DIR / "valid_directory")

    def test_invalid_template_logs_and_raises(
        self, caplog: pytest.LogCaptureFixture, db_session: Session
    ) -> None:
        with (
            caplog.at_level(logging.WARNING, logger=problem_parser.__name__),
            pytest.raises(InvalidProblemTemplateFormatError),
        ):
            problem_parser.load_problem_data(
                db_session, DATA_DIR / "invalid_template_directory"
            )

        assert "1_Missing_Problem.R" in caplog.text
        assert "invalid problem template" in caplog.text

    def test_invalid_type_logs_and_raises(
        self, caplog: pytest.LogCaptureFixture, db_session: Session
    ) -> None:
        with (
            caplog.at_level(logging.WARNING, logger=problem_parser.__name__),
            pytest.raises(ValidationError),
        ):
            problem_parser.load_problem_data(
                db_session, DATA_DIR / "invalid_type_directory"
            )

        assert "1_Invalid_Difficulty.R" in caplog.text
        assert "type error" in caplog.text
