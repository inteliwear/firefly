#!/usr/bin/env python3
"""Package source-only FireFLY board support; optionally copy to website downloads."""
from pathlib import Path
import argparse
import re
import hashlib
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'arduino'
out = source / 'dist'
out.mkdir(exist_ok=True)
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--website', action='store_true', help='Also copy the versioned package to website downloads')
args = parser.parse_args()
version = re.search(r'^version=(.+)$', (source / 'hardware/firefly/ch32/platform.txt').read_text(), re.M).group(1)
archive = out / f'FireFLY-Arduino-{version}.zip'
with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for path in sorted(source.rglob('*')):
        relative = path.relative_to(source)
        if not path.is_file() or any(part in ('dist', '__pycache__', '.DS_Store') for part in relative.parts):
            continue
        if path.name in ('platform.local.txt', 'wchisp', 'wchisp.exe') or path.suffix == '.pyc':
            continue
        info = zipfile.ZipInfo(f'FireFLY-Arduino-{version}/' + relative.as_posix(), (2026,10,16,0,0,0))
        info.external_attr = 0o100644 << 16
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, path.read_bytes())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
(archive.with_suffix('.zip.sha256')).write_text(checksum + '  ' + archive.name + '\n')
downloads = ROOT / 'website/dist/downloads'
if args.website:
    shutil.copy2(archive, downloads / archive.name)
    shutil.copy2(archive.with_suffix('.zip.sha256'), downloads / (archive.name + '.sha256'))
print(archive, archive.stat().st_size, 'bytes', checksum)
