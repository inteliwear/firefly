#!/usr/bin/env python3
"""Check the simple USBRecovery echo example. Requires pyserial; never flashes."""
import argparse
import json
from pathlib import Path
import random
import time


def run(port):
    import serial
    lengths = (1, 62, 63, 64, 65, 126, 127, 128, 159, 256, 512)
    rng = random.Random(35)

    def exchange(device, payload):
        device.write(payload)
        device.flush()
        received = bytearray()
        deadline = time.monotonic() + 5
        while len(received) < len(payload) and time.monotonic() < deadline:
            received.extend(device.read(len(payload) - len(received)))
        if received != payload:
            raise RuntimeError(f'Echo mismatch for {len(payload)} bytes: {bytes(received)!r}')

    with serial.Serial(port, 115200, timeout=0.25, write_timeout=2) as device:
        time.sleep(0.3)
        device.reset_input_buffer()
        for length in lengths:
            for _ in range(5):
                exchange(device, bytes(rng.randrange(256) for _ in range(length)))
        # USB reset is a control request, never a magic application command.
        exchange(device, b'boot\ninfo\ntime\nend\n')
    time.sleep(0.25)
    with serial.Serial(port, 115200, timeout=0.25, write_timeout=2) as device:
        time.sleep(0.2)
        exchange(device, b'normal serial reconnect\n')
    return {
        'port': port,
        'checks': ['55 exact binary echoes, 1 through 512 bytes',
                   'boot/info/time/end are ordinary echoed text',
                   'normal 115200-baud close/reopen'],
        'passed': True,
    }


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', required=True, help='Serial port running the simple USBRecovery example')
    parser.add_argument('--report', type=Path)
    args = parser.parse_args()
    result = run(args.port)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))
