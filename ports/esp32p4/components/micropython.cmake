# Top-level user C module list for the ESP32-P4 port.
#
# The display stack is per-board: lvgl_p4 (Waveshare 4.3-C) and lvgl_tab5
# (M5Stack Tab5) both register the `udisplay` and `lvgl` modules, so
# including both in one build would collide on those names -- exactly one
# of them is selected here, keyed on MICROPY_BOARD. tools/build.sh passes
# -D MICROPY_BOARD=<board> to idf.py, so it is a CMake cache variable and
# is in scope when usermod.cmake includes this file (same configure run).
#
# camera_p4 stays on the Waveshare branch: the Tab5's camera (SC202CS
# MIPI-CSI) is a later phase, and the p4camera ESP-IDF component -- with its
# managed espressif/esp_video dependency -- only enters the build through
# EXTRA_COMPONENT_DIRS, which env.sh leaves empty for a Tab5 build.
if(MICROPY_BOARD STREQUAL "M5STACK_TAB5")
    include(${CMAKE_CURRENT_LIST_DIR}/tab5board/micropython.cmake)
    include(${CMAKE_CURRENT_LIST_DIR}/lvgl_tab5/micropython.cmake)
else()
    include(${CMAKE_CURRENT_LIST_DIR}/p4board/micropython.cmake)
    include(${CMAKE_CURRENT_LIST_DIR}/lvgl_p4/micropython.cmake)
    include(${CMAKE_CURRENT_LIST_DIR}/camera_p4/micropython.cmake)
endif()
# Board-neutral: the Bitcoin secp256k1 binding and the hashlib replacement
# are the same on every board.
include(${CMAKE_CURRENT_LIST_DIR}/secp256k1.cmake)
include(${CMAKE_CURRENT_LIST_DIR}/uhashlib/micropython.cmake)