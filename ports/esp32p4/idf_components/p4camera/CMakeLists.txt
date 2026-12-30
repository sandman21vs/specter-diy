idf_component_register(
    SRCS "p4camera.c" "qrfilter.c"
    INCLUDE_DIRS "."
    REQUIRES esp_video esp_driver_i2c esp_timer esp_driver_ppa k_quirc
)
