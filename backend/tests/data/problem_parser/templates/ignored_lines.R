#@ Preamble
# Problem Template for Rnold
# Install `testthat` package if you don't already have it
# install.packages("testthat")
# Note: all lines in the preamble section will be ignored by Rnold

#@ Problem
# topic_name: Test Topic
# sort_order: 30
# title: Ignored Lines
# difficulty: 3
# this comment is not a metadata key and is ignored

"--begin_description
Only this line is the description.
--end_description"

# begin_starter_code
Ignored <- function() {
    return(NULL)
}
# end_starter_code

# anything after end_starter_code is ignored
Extra <- function() {}

#@ Test Case
# sort_order: 10
# begin_test_case
testthat::expect_null(Ignored())
#end_test_case
not part of the test case
