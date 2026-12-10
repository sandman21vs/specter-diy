# Top-level user C module list for the ESP32-P4 port.
#
# The display stack is per-board: lvgl_p4 (Waveshare 4.3-C) and lvgl_tab5
# (M5Stack Tab5) both register the `udisplay` and `lvgl` modules, so
# including both in one build would collide on those names -- exactly one
# of them is selected here, keyed on MICROPY_BOARD. tools/build.sh passes
# -D MICROPY_BOARD=<board> to idf.py, so it is a CMake cache variable and
# is in scope when usermod.cmake includes this file (same configure run).
#
# camera_p4 is on both branches: the p4camera ESP-IDF component -- with its
# managed espressif/esp_video dependency -- enters the build through
# EXTRA_COMPONENT_DIRS on every board (env.sh), and compiles per board via
# P4CAM_BOARD_TAB5 (idf_components/p4camera/CMakeLists.txt): Waveshare gets
# OV5647/SC2336, the Tab5 its SC202CS. The usermod binding itself is
# board-neutral.
if(MICROPY_BOARD STREQUAL "M5STACK_TAB5")
    include(${CMAKE_CURRENT_LIST_DIR}/tab5board/micropython.cmake)
    include(${CMAKE_CURRENT_LIST_DIR}/lvgl_tab5/micropython.cmake)
    include(${CMAKE_CURRENT_LIST_DIR}/camera_p4/micropython.cmake)
else()
    include(${CMAKE_CURRENT_LIST_DIR}/p4board/micropython.cmake)
    include(${CMAKE_CURRENT_LIST_DIR}/lvgl_p4/micropython.cmake)
    include(${CMAKE_CURRENT_LIST_DIR}/camera_p4/micropython.cmake)
endif()
# Board-neutral: the Bitcoin secp256k1 binding and the hashlib replacement
# are the same on every board.
include(${CMAKE_CURRENT_LIST_DIR}/secp256k1.cmake)
include(${CMAKE_CURRENT_LIST_DIR}/uhashlib/micropython.cmake)