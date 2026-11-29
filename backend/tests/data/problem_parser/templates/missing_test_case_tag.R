#@ Preamble
# Problem Template for Rnold
# Install `testthat` package if you don't already have it
# install.packages("testthat")
# Note: all lines in the preamble section will be ignored by Rnold

#@ Problem
# topic_name: Test Topic
# sort_order: 10
# title: Missing Test Case Tag
# difficulty: 1

"--begin_description
Description.
--end_description"

# begin_starter_code
F <- function() {}
# end_starter_code

#@ Test Case
# sort_order: 10
# begin_test_case
testthat::expect_null(F())
#end_test_case

#@ Example
# sort_order: 20
# begin_test_case
testthat::expect_null(F())
#end_test_case
