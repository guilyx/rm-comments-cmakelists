# Every case below was checked against `cmake -P` (3.28).
message("hash in a string: #1") # trailing comment
message(foo#this-is-a-comment
)
message(escaped\#hash)
message("escaped \"quote\" then #hash")
message([==[bracket arg ]] # ]=] still inside]==])
message(x [[y#z]])
message(semi;[[not-a-bracket-arg]] # <- so this IS a comment
)
message("continued \
line # still a string")
# a line comment ending in a backslash does not continue \
message(after-line-comment)
#[[ a bracket comment
message(hidden) ]]
message(after-bracket-comment)
#[=[ level one ]] message(still-hidden) ]=]
#[ not a bracket comment message(hidden-too)
#  [[ space before the bracket: a line comment
set(SRCS
    a.c   # first file
    # whole-line comment inside a call
    b.c)
message(${SRCS})

message(end)
