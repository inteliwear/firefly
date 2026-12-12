#!/usr/bin/env python3
"""macOS bench test: send FACTORY.UF2 through one UID-checked USB disk write.

Ordinary use is to copy FACTORY.UF2 onto the mounted FIREFLY drive. This helper
tests the MSC path when the host filesystem will not mount. It defaults to a
read-only plan; --write requires administrator access to the raw device.
"""
import argparse
import hashlib
import json
import os
import pathlib
import re
import signal
import stat
import subprocess
import sys
from enter_bootloader import runtime_serial
from uf2 import factory_command


def identify(serial):
    result = subprocess.run(['/usr/sbin/system_profiler', 'SPUSBDataType', '-json'],
                            capture_output=True, check=True, timeout=15)
    matches = []
    def walk(value):
        if isinstance(value, dict):
            if value.get('serial_num') == serial:
                if (value.get('vendor_id') != '0x1209' or value.get('product_id') != '0x0001'
                        or value.get('manufacturer') != 'FireFLY'
                        or value.get('_name') != 'FireFLY Runtime'):
                    raise RuntimeError('USB identity mismatch; no write')
                for media in value.get('Media', []):
                    if (media.get('_name') == 'Resident UF2'
                            and media.get('size_in_bytes') == 4194304
                            and media.get('removable_media') == 'yes'
                            and media.get('USB Interface') == 2
                            and re.fullmatch(r'disk[0-9]+', media.get('bsd_name', ''))):
                        matches.append('/dev/r' + media['bsd_name'])
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
    walk(json.loads(result.stdout))
    if len(matches) != 1:
        raise RuntimeError('Expected exactly one matching 4 MiB FireFLY USB disk; no write')
    return matches[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--uid', required=True)
    parser.add_argument('--write', action='store_true', help='Send the command sector (requires root)')
    args = parser.parse_args()
    if sys.platform != 'darwin':
        parser.exit(1, 'This guarded raw-disk bench helper is for macOS only\n')
    serial = runtime_serial(args.uid)
    device = identify(serial)
    block = factory_command()
    plan = {'serial': serial, 'device': device, 'lba': 29, 'bytes': len(block),
            'command_sha256': hashlib.sha256(block).hexdigest(), 'written': False}
    if args.write:
        if os.geteuid() != 0:
            parser.exit(1, 'Raw-disk writing requires macOS administrator authorization\n')
        if not stat.S_ISCHR(os.stat(device).st_mode):
            raise RuntimeError('Expected a raw character device; no write')
        def timed_out(signum, frame):
            raise TimeoutError('Disk command did not finish within 30 seconds')
        signal.signal(signal.SIGALRM, timed_out)
        signal.alarm(30)
        fd = None
        try:
            fd = os.open(device, os.O_WRONLY | os.O_SYNC)
            # Recheck USB ownership after opening; never rely on an old disk number.
            if identify(serial) != device or os.fstat(fd).st_rdev != os.stat(device).st_rdev:
                raise RuntimeError('Target disk changed; no write')
            written = os.pwrite(fd, block, 29 * 512)
            if written != len(block):
                raise RuntimeError(f'Incomplete command write: {written} bytes')
            plan['written'] = True
        finally:
            signal.alarm(0)
            if fd is not None:
                os.close(fd)
    print(json.dumps(plan))


if __name__ == '__main__':
    main()
