#!/usr/bin/env python3
"""Ask one FireFLY runtime board to enter WCH factory USB ISP; does not flash."""
import argparse
import re
import time


def runtime_serial(uid):
    value = uid.replace('-', '').upper()
    if not re.fullmatch(r'(?:[0-9A-F]{16}|[0-9A-F]{24})', value):
        raise ValueError('Use the 8-byte factory UID or the 12-byte runtime USB serial')
    return value + 'FFFFFFFF' if len(value) == 16 else value


def request_factory(uid, method='vendor'):
    serial = runtime_serial(uid)
    if method == 'cdc':
        import serial as pyserial
        from serial.tools import list_ports
        ports = [p for p in list_ports.comports()
                 if p.vid == 0x1209 and p.pid == 0x0001 and p.serial_number == serial]
        if len(ports) != 1:
            raise RuntimeError('Expected exactly one matching FireFLY serial port')
        # Force a line-coding change after open: macOS can retain termios at
        # 1200 while the newly enumerated USB function starts at 115200.
        port = pyserial.Serial(port=None, baudrate=115200, timeout=1, write_timeout=1)
        port.dtr = True
        port.port = ports[0].device
        try:
            port.open()
            port.dtr = True
            time.sleep(0.1)
            port.baudrate = 1200
            time.sleep(0.1)
            port.dtr = False
            time.sleep(0.2)
        finally:
            port.close()
        return serial
    if method != 'vendor':
        raise ValueError('Unknown recovery method')
    import usb.core
    import usb.util
    import usb.backend.libusb1
    backend = usb.backend.libusb1.get_backend()
    if backend is None:
        backend = usb.backend.libusb1.get_backend(
            find_library=lambda _: '/opt/homebrew/lib/libusb-1.0.dylib')
    if backend is None:
        raise RuntimeError('libusb is required for the vendor USB method')
    matches = []
    for device in usb.core.find(find_all=True, idVendor=0x1209, idProduct=1, backend=backend):
        try:
            if usb.util.get_string(device, device.iSerialNumber) == serial:
                matches.append(device)
        except Exception:
            usb.util.dispose_resources(device)
            raise
        if device not in matches:
            usb.util.dispose_resources(device)
    if len(matches) != 1:
        for device in matches:
            usb.util.dispose_resources(device)
        raise RuntimeError('Expected exactly one matching FireFLY runtime USB device')
    device = matches[0]
    try:
        if (usb.util.get_string(device, device.iManufacturer) != 'FireFLY' or
                usb.util.get_string(device, device.iProduct) != 'FireFLY Runtime'):
            raise RuntimeError('USB identity does not match the FireFLY runtime')
        # Device recipient: no interface claim, detach or configuration change.
        device.ctrl_transfer(0x40, 0x44, 0, 0, b'', timeout=1500)
    finally:
        usb.util.dispose_resources(device)
    return serial


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--uid', required=True, help='Factory UID or full runtime USB serial')
    parser.add_argument('--method', choices=['vendor', 'cdc'], default='vendor')
    args = parser.parse_args()
    try:
        serial = request_factory(args.uid, args.method)
    except (ValueError, RuntimeError, ImportError, OSError) as error:
        parser.exit(1, f'Recovery request failed: {error}\n')
    print(f'Factory bootloader requested for {serial}; no firmware was written.')


if __name__ == '__main__':
    main()
