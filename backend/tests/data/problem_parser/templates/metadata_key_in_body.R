#@ Preamble
# Problem Template for Rnold
# Install `testthat` package if you don't already have it
# install.packages("testthat")
# Note: all lines in the preamble section will be ignored by Rnold

#@ Problem
# topic_name: Test Topic
# sort_order: 40
# title: Metadata Key In Body
# difficulty: 1

"--begin_description
Rate the difficulty: from 1 to 3.
--end_description"

# begin_starter_code
Config <- function() {
    list(title: "value")
}
# end_starter_code

#@ Test Case
# sort_order: 10
# begin_test_case
testthat::expect_true(is.list(Config()))
#end_test_case
