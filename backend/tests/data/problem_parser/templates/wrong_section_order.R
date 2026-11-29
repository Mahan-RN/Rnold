#@ Problem
# topic_name: Test Topic
# sort_order: 10
# title: Wrong Section Order
# difficulty: 1

#@ Preamble
# Problem Template for Rnold
# Install `testthat` package if you don't already have it
# install.packages("testthat")
# Note: all lines in the preamble section will be ignored by Rnold

#@ Test Case
# sort_order: 10
# begin_test_case
testthat::expect_true(TRUE)
#end_test_case
