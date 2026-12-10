# MicroPython user C module: LVGL 9.3 and the `udisplay` module for the
# M5Stack Tab5.
#
# Reuses two things from the f469-disco bundle instead of recreating them:
#
#   * lvgl/          -- vendored LVGL v9.3.0 (the miketlk/lvgl fork with the
#                       extended QR code the Specter app uses)
#   * lv_mpy.c       -- the MicroPython LVGL binding, already GENERATED. It is
#                       47 thousand lines produced by lv_binding_micropython
#                       from the headers; regenerating would require running
#                       the generator with pycparser. The binding is
#                       platform-independent, so the generated file serves.
#   * fonts/         -- roboto mono 12/16/22/28 and the square font,
#                       referenced by the GUI code.
#
# What is ours: lv_conf.h (RGB565 instead of ARGB8888, 720x1280), lv_tab5_hal.c
# (the panel and touch binding) and moddisplay.c (the Python surface).

set(BUNDLE_DIR ${CMAKE_CURRENT_LIST_DIR}/../../../../f469-disco/usermods/udisplay_f469)
cmake_path(NORMAL_PATH BUNDLE_DIR)

if(NOT EXISTS ${BUNDLE_DIR}/lv_mpy.c)
    message(FATAL_ERROR
        "LVGL bundle not found at ${BUNDLE_DIR}. "
        "Run: git submodule update --init --recursive f469-disco")
endif()

add_library(usermod_lvgl_tab5 INTERFACE)

# The LVGL core. Upstream does not expose a source list for CMake, so we glob
# src/ -- the same thing lvgl.mk does on the Makefile side.
file(GLOB_RECURSE LVGL_SOURCES ${BUNDLE_DIR}/lvgl/src/*.c)
file(GLOB LVGL_FONTS ${BUNDLE_DIR}/fonts/*.c)

target_sources(usermod_lvgl_tab5 INTERFACE
    ${LVGL_SOURCES}
    ${LVGL_FONTS}
    ${CMAKE_CURRENT_LIST_DIR}/lv_tab5_hal.c
    ${CMAKE_CURRENT_LIST_DIR}/moddisplay.c
)

# This component's dir must come first: it holds the lv_conf.h that LVGL must
# pick (the bundle ships its own, for ARGB8888).
target_include_directories(usermod_lvgl_tab5 INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}
    ${BUNDLE_DIR}
    ${BUNDLE_DIR}/lvgl
    ${CMAKE_CURRENT_LIST_DIR}/../tab5board
)

target_compile_definitions(usermod_lvgl_tab5 INTERFACE
    LV_CONF_INCLUDE_SIMPLE=1
)

# LVGL produces many conversion warnings with -Wextra and the generated binding
# has functions unused by configuration. They are not our code.
target_compile_options(usermod_lvgl_tab5 INTERFACE
    -Wno-unused-function
    -Wno-error=unused-function
    -Wno-error=sign-compare
    -Wno-error=missing-field-initializers
)

target_link_libraries(usermod INTERFACE usermod_lvgl_tab5)
