# FireFLY agent notes

Bench workflow for getting a sketch onto a physical board. Details live in
`firmware/README.txt` and `arduino/UF2-README.txt`; this file records what
goes wrong in practice.

## Identify the board first

- FireFLY runtime: USB `1209:0001`, a `FIREFLY` volume and a
  `/dev/cu.usbmodem*` port. Its USB serial is the chip UID plus `FFFFFFFF`.
- WCH factory loader: USB `1a86:55e0`, no volume, no serial port.
- SidePulseDot / PulseDot (`1a86:fe10`, `PulseDot` and `SidePulse` volumes)
  are a different product that is often plugged into the same Mac. Never
  flash or write to them.
- A board with no working resident does not enumerate at all: no USB device
  and nothing in the system log. That is expected. It needs the BOOT
  procedure below, not cable debugging.

## If FIREFLY is mounted

Build the app and copy the UF2. The board reboots into it.

    python3 firmware/tools/build.py --profile pg4 --app-only \
        --sketch arduino/hardware/firefly/runtime/examples/PixelBlink/PixelBlink.ino \
        --output <build-dir>
    cp <build-dir>/PixelBlink.uf2 /Volumes/FIREFLY/

## If nothing enumerates: install the resident through the factory loader

The factory loader leaves boot mode about a minute after plugging in if no
ISP tool talks to it. So start the waiting flasher first, and only then ask
the user to hold BOOT and plug in. Do not ask them to plug in and then start
preparing; the loader will be gone by the time the flasher runs.

1. Build the full resident (omit `--app-only`, add `--no-assets --no-simulator`).
2. Start the flasher in the background so it is already polling:

       python3 firmware/tools/flash_resident.py --build <build-dir> \
           --profile pg4 --uid <UID> --wait-seconds 300

3. Tell the user: battery disconnected, hold BOOT, plug in, release.
4. Once `FIREFLY` mounts, copy the app UF2 as above.

Every board has its own UID. If you do not know it, connect only the
target in factory mode and run `.build/wchisp info` to read its `Chip UID`.
Use that UID with the flasher while the loader is still active, or start
the waiting flasher and repeat the BOOT sequence. A UID mismatch stops
the script before it writes. Confirm the PCB revision separately before
choosing `--profile`. The UID check cannot identify the revision.

## Verify without seeing the board

    python3 firmware/tools/pg4_status.py --uid <UID hex>FFFFFFFF
    python3 firmware/tools/pg4_status.py --uid <UID hex>FFFFFFFF --leds

Expect `app_valid: 1`, `error: 0`, `fault_marker: 0`. With `--leds`, the
`frames` counters advance between two reads while a sketch is updating the
LEDs. This shows frames were sent, not that the LEDs lit; ask the user.
