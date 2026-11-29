#@ Preamble
# Problem Template for Rnold
# Install `testthat` package if you don't already have it
# install.packages("testthat")
# Note: all lines in the preamble section will be ignored by Rnold

#@ Problem
# topic_name: Test Topic
# sort_order: 10
# title: Sum of Two Numbers
# difficulty: 2

"--begin_description
You are given two numbers `num1` and `num2`.
    Return their **sum**.
--end_description"

# begin_starter_code
SumTwo <- function(num1, num2) {
    
    return(...)
}
# end_starter_code

#@ Test Case
# sort_order: 10
# begin_test_case
testthat::expect_equal(SumTwo(0, 0), 0)
#end_test_case

#@ Test Case
# sort_order: 20
# begin_test_case
result <- SumTwo(1, 2)
testthat::expect_equal(result, 3)   
#end_test_case
