#@ Introduction
# the first section is not tagged as the preamble

#@ Problem
# topic_name: Test Topic
# sort_order: 10
# title: Missing Preamble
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
