// Length-aware comparison of a (non-NUL-terminated) buffer against a string.
// MicroPython bytes objects from mp_get_buffer_raise are not NUL-terminated,
// so strcmp() on their .buf reads past the end (masked only by the zeroed
// heap). The buffers compared here are short hash-name strings.
#ifndef BUFSTR_H
#define BUFSTR_H

#include <stddef.h>
#include <string.h>
#include <stdint.h>

static inline int bufstr_eq(const uint8_t *buf, size_t len, const char *s) {
    size_t slen = strlen(s);
    return len == slen && memcmp(buf, s, slen) == 0;
}

#endif