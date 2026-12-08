idf_component_register(
    SRCS "p4camera.c"
    INCLUDE_DIRS "."
    REQUIRES esp_video esp_driver_i2c esp_timer k_quirc
)

# Board-conditional camera: the Tab5 does not build p4board, so its SCCB bus
# comes from tab5board instead (see the board-conditional extern in
# p4camera.c). MICROPY_BOARD is a CMake cache variable passed by
# tools/build.sh (-D MICROPY_BOARD=<board>) and is in scope here exactly as
# in components/micropython.cmake -- same configure run.
if(MICROPY_BOARD STREQUAL "M5STACK_TAB5")
    target_compile_definitions(${COMPONENT_LIB} PRIVATE P4CAM_BOARD_TAB5=1)
endif()