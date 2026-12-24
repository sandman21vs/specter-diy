/**
 * @file usb_debug.h
 * @brief Touch input that comes from the debug cable instead of the panel.
 */
#ifndef USB_DEBUG_H
#define USB_DEBUG_H

#include <stdbool.h>
#include <stdint.h>

/* False when the panel is in charge. */
bool usb_debug_touch(int32_t *x, int32_t *y, bool *pressed);

#endif  // USB_DEBUG_H
