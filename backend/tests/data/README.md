# Test data

Fixture files used by the test suite. Tests locate them relative to their own
file, so they work from any working directory.

> **Whitespace matters.** Some templates rely on trailing spaces and blank lines
> (e.g. `templates/valid.R`). Don't let an editor or formatter strip trailing
> whitespace in this directory.

## `problem_parser/`

Used by [`tests/services/test_problem_parser.py`](../services/test_problem_parser.py).
The files follow the problem template format in
[`backend/data/problems/example_template.R`](../../data/problems/example_template.R).
They reference two topics, `Test Topic` and `Other Topic`, which the tests
create in the database.

### `templates/`: single files passed to `parse_problem`

| File | Purpose |
| --- | --- |
| `valid.R` | Complete problem with two test cases. Checks metadata, description stripping, starter-code indentation, multi-line test cases, and trailing whitespace removal. |
| `single_test_case.R` | Valid problem with exactly one test case. |
| `ignored_lines.R` | Valid problem with extra comments, code after `end_starter_code`, and text after `end_test_case`, all of which are ignored. |
| `metadata_key_in_body.R` | Description and starter code that contain `difficulty:` and `title:`. These must stay in the body and must not be read as metadata. |
| `too_few_sections.R` | Only a preamble. Raises `InvalidProblemTemplateFormatError`. |
| `missing_preamble.R` | First section is not tagged `Preamble`. Raises `InvalidProblemTemplateFormatError`. |
| `missing_problem.R` | Second section is not tagged `Problem`. Raises `InvalidProblemTemplateFormatError`. |
| `wrong_section_order.R` | `Problem` section comes before `Preamble`. Raises `InvalidProblemTemplateFormatError`. |
| `missing_test_case_tag.R` | A later section is not tagged `Test Case`. Raises `InvalidProblemTemplateFormatError`. |
| `no_test_cases.R` | Preamble and problem but no `Test Case` section. Raises `InvalidProblemTemplateFormatError`. |
| `empty_test_case_code.R` | `Test Case` section with nothing between `begin_test_case` and `end_test_case`. Raises `InvalidProblemTemplateFormatError`. |
| `missing_metadata_key.R` | Problem section without a `difficulty:` key. Raises `InvalidProblemTemplateFormatError`. |
| `missing_metadata_key_in_body.R` | No `difficulty:` metadata key, but the description contains `difficulty: 2`. The body line must not fill in the missing key. Raises `InvalidProblemTemplateFormatError`. |
| `invalid_difficulty.R` | `difficulty: 4` is outside the `Difficulty` enum. Raises `ValidationError`. |
| `non_numeric_difficulty.R` | `difficulty: hard`. Raises `ValidationError`. |
| `non_numeric_sort_order.R` | Problem `sort_order: ten`. Raises `ValidationError`. |
| `non_numeric_test_case_sort_order.R` | Test case `sort_order: first`. Raises `ValidationError`. |

### Directories passed to `load_problem_data`

The loader reads `<directory>/<topic folder>/<file>.R`, one level deep.

| Path | Purpose |
| --- | --- |
| `valid_directory/` | Three valid problems across two topic folders (four test cases in total). |
| `valid_directory/Topic1_Test_Topic/1_Sum_of_Two_Numbers.R` | Copy of `templates/valid.R`. |
| `valid_directory/Topic1_Test_Topic/2_Single_Test_Case.r` | Copy of `templates/single_test_case.R` with a lower-case `.r` extension, which is accepted. |
| `valid_directory/Topic2_Other_Topic/1_Other_Topic_Problem.R` | Valid problem in `Other Topic`. |
| `valid_directory/ignored_top_level.R` | Invalid template directly in the root. Must be skipped, since only topic folders are scanned. |
| `valid_directory/Topic1_Test_Topic/ignored_notes.txt` | Invalid template with a non-`.R` extension. Must be skipped. |
| `valid_directory/Topic1_Test_Topic/nested/1_Ignored_Nested.R` | Invalid template two levels deep. Must be skipped. |
| `invalid_template_directory/` | One template with a missing `Problem` tag. Loading logs a warning and raises `InvalidProblemTemplateFormatError`. |
| `invalid_type_directory/` | One template with an out-of-range difficulty. Loading logs a warning and raises `ValidationError`. |
