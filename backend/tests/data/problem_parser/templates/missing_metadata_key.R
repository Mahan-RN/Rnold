#@ Preamble
# Problem Template for Rnold
# Install `testthat` package if you don't already have it
# install.packages("testthat")
# Note: all lines in the preamble section will be ignored by Rnold

#@ Problem
# topic_name: Test Topic
# sort_order: 20
# title: Missing Metadata Key

"--begin_description
The difficulty key is missing from the metadata.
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
