#@ Preamble
# Problem Template for Rnold
# Install `testthat` package if you don't already have it
# install.packages("testthat")
# Note: all lines in the preamble section will be ignored by Rnold

#@ Problem
# topic_name: Other Topic
# sort_order: 20
# title: Other Topic Problem
# difficulty: 1

"--begin_description
A problem with exactly one test case.
--end_description"

# begin_starter_code
Identity <- function(x) {
    return(x)
}
# end_starter_code

#@ Test Case
# sort_order: 10
# begin_test_case
testthat::expect_equal(Identity(1), 1)
#end_test_case
