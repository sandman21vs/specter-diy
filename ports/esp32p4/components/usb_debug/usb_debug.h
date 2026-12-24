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

/* Called after every display.update(), which took this long: runs the server in
 * debug/usbdebug.py. Called from C so that builds without the option have no
 * trace of it, not even an import that a file on the flash could answer. */
void usb_debug_poll(uint32_t update_us);

#endif  // USB_DEBUG_H
