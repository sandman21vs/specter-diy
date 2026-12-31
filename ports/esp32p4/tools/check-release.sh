#!/usr/bin/env bash
# Fails if the firmware in a build directory still has a console or the USB JTAG.
#
#   ports/esp32p4/tools/check-release.sh BUILD_DIR
#
# Looks at the symbols of the linked firmware, not at the options it was built
# with. Needs env.sh.
set -euo pipefail
ELF="$1/micropython.elf"
SYMBOLS="$(riscv32-esp-elf-nm "$ELF")"
bad=0
# app_main has to be there, or the list below proves nothing.
grep -qE ' [Tt] app_main$' <<< "$SYMBOLS" || { echo "no symbols in $ELF" >&2; exit 1; }
for s in uart_stdout_init usb_serial_jtag_init mp_usbd_cdc_poll_interfaces \
         pyexec_friendly_repl pyexec_raw_repl; do
  if grep -qE " [A-Za-z] $s\$" <<< "$SYMBOLS"; then
    echo "console code in the release firmware: $s" >&2
    bad=1
  fi
done
# Seeds have to come from the generator with its entropy source on
# (components/p4board/random.c).
CODE="$(riscv32-esp-elf-objdump -d --disassemble=p4board_random "$ELF")"
for s in bootloader_random_enable esp_fill_random; do
  if ! grep -q "<$s>" <<< "$CODE"; then
    echo "p4board_random does not call $s" >&2
    bad=1
  fi
done
for o in ESP_CONSOLE_NONE ESP_CONSOLE_SECONDARY_NONE ESP_SYSTEM_PANIC_SILENT_REBOOT; do
  if ! grep -q "^CONFIG_$o=y" "$1/sdkconfig"; then
    echo "missing in the release firmware: CONFIG_$o" >&2
    bad=1
  fi
done
if grep -q "^CONFIG_USJ_ENABLE_USB_SERIAL_JTAG=y" "$1/sdkconfig"; then
  echo "the USB Serial/JTAG debugger is on in the release firmware" >&2
  bad=1
fi
[ "$bad" = 0 ] && echo "release check: no console, no USB JTAG, entropy source used"
exit "$bad"
