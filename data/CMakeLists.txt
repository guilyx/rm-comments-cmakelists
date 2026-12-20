# Some comments
cmake_minimum_required(VERSION 3.16)

project(hello) # trailing comment
set(REPO_URL "https://example.com/hello#readme") # kept

#[[ A bracket comment
    can span several lines. ]]
add_subdirectory(libhello)

set(SRCS
    main.c   # the entry point
    # util.c is not ready yet
    )
add_executable(main ${SRCS})
file(WRITE notes.txt [=[ step #1: build ]=])

# Lier l'exécutable à sa bibliothèque
target_link_libraries(main hello)
