#!/usr/bin/env python3
"""Test tests/sketches/USBDiagnostics on an explicitly selected serial port. Requires pyserial."""
import argparse
import json
from pathlib import Path
import random
import time


def run(port):
    import serial
    checks = []
    with serial.Serial(port, 115200, timeout=0.25, write_timeout=2) as device:
        # USBRecovery sends a greeting when DTR opens the port.
        time.sleep(0.3)
        device.reset_input_buffer()

        def exchange(command, expected=None):
            device.write(command + b'\n')
            device.flush()
            deadline = time.monotonic() + 3
            lines = []
            while time.monotonic() < deadline:
                reply = device.readline().rstrip(b'\r\n')
                if reply:
                    lines.append(reply.decode('ascii', 'replace'))
                if expected is not None and reply == expected:
                    return reply
                if expected is None and reply.startswith(b'elapsed_us: '):
                    return reply
            raise RuntimeError(f'No expected reply to {command!r}: {lines}')

        exchange(b'info', b'FireFLY USBRecovery v1')
        # Drain the remaining help text.
        time.sleep(0.1)
        device.reset_input_buffer()
        checks.append('identity')
        rng = random.Random(35)
        for length in (1, 62, 63, 64, 65, 126, 127, 128, 159):
            for _ in range(5):
                payload = bytes(rng.choice(b'abcdefghijklmnopqrstuvwxyz0123456789') for _ in range(length))
                exchange(payload, b'echo: ' + payload)
        checks.append('45 exact echoes, including USB packet boundaries')
        exchange(b'x' * 160, b'error: line too long (159 bytes maximum)')
        exchange(b'after-overflow', b'echo: after-overflow')
        checks.append('long-line rejection and recovery')
        measurements = []
        for _ in range(5):
            elapsed = int(exchange(b'time').split(b': ')[1])
            if not 18000 <= elapsed <= 25000:
                raise RuntimeError(f'20 ms delay measured {elapsed} us')
            measurements.append(elapsed)
        checks.append('micros agrees with a 20 ms delay')
        exchange(b'end', b'USB still available')
        exchange(b'after-end', b'echo: after-end')
        checks.append('Serial.end preserves CDC')
    # A normal 115200-baud close must NOT enter the bootloader.
    time.sleep(0.25)
    with serial.Serial(port, 115200, timeout=1, write_timeout=2) as device:
        time.sleep(0.2)
        device.reset_input_buffer()
        device.write(b'reopened\n')
        deadline = time.monotonic() + 3
        while time.monotonic() < deadline:
            if device.readline().rstrip(b'\r\n') == b'echo: reopened':
                break
        else:
            raise RuntimeError('Normal serial reconnect failed')
    checks.append('normal serial close/reopen')
    return {'port': port, 'checks': checks, 'delay_20ms_us': measurements, 'passed': True}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', required=True, help='USBRecovery CDC port, not a UART bridge')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = run(args.port)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
