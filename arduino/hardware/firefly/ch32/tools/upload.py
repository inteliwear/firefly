#!/usr/bin/env python3
"""FireFLY USB upload. Retry enumeration only; never retry a failed flash."""
import pathlib
import subprocess
import sys
import time


def upload(uploader, firmware, timeout=12):
    deadline = time.monotonic() + timeout
    while True:
        result = subprocess.run([str(uploader), 'flash', str(firmware)],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        if result.returncode == 0:
            print(result.stdout, end='')
            return 0
        # v0.3.0 only reaches flash/erase AFTER opening the selected USB device.
        # Retry strictly the not-enumerated error; failures after opening are final.
        missing = 'No WCH ISP USB device found' in result.stdout
        if not missing or time.monotonic() >= deadline:
            print(result.stdout, end='')
            if missing:
                print('FireFLY not found. Select USB recovery and hold BOOT while reconnecting USB.')
            return result.returncode
        time.sleep(0.3)


if __name__ == '__main__':
    if len(sys.argv) != 3 or not pathlib.Path(sys.argv[2]).is_file():
        sys.exit('Usage: upload.py /path/to/wchisp /path/to/sketch.elf')
    sys.exit(upload(sys.argv[1], sys.argv[2]))
