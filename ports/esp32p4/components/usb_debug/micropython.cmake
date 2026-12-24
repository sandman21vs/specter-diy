# MicroPython user C module: screen capture and touch input for debugging.
# Compiles to nothing unless CONFIG_SPECTER_USB_DEBUG is set.
add_library(usermod_usb_debug INTERFACE)
target_sources(usermod_usb_debug INTERFACE ${CMAKE_CURRENT_LIST_DIR}/modusbdebug.c)
target_include_directories(usermod_usb_debug INTERFACE
    ${CMAKE_CURRENT_LIST_DIR}
    ${CMAKE_CURRENT_LIST_DIR}/../p4board
)
foreach(component esp_common esp_rom esp_driver_uart esp_hw_support hal soc log freertos heap)
    idf_component_get_property(component_dir ${component} COMPONENT_DIR)
    idf_component_get_property(component_includes ${component} INCLUDE_DIRS)
    foreach(include_dir ${component_includes})
        if(IS_ABSOLUTE ${include_dir})
            set(resolved ${include_dir})
        else()
            set(resolved ${component_dir}/${include_dir})
        endif()
        if(IS_DIRECTORY ${resolved})
            target_include_directories(usermod_usb_debug INTERFACE ${resolved})
        endif()
    endforeach()
endforeach()
target_link_libraries(usermod INTERFACE usermod_usb_debug)
