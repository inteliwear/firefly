#!/usr/bin/env python3
"""Package the source-only FireFLY board support and refresh website download."""
from pathlib import Path
import hashlib
import shutil
import zipfile

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'arduino'
out = source / 'dist'
out.mkdir(exist_ok=True)
archive = out / 'FireFLY-Arduino-0.1.0.zip'
with zipfile.ZipFile(archive, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
    for path in sorted(source.rglob('*')):
        relative = path.relative_to(source)
        if not path.is_file() or any(part in ('dist', '__pycache__', '.DS_Store') for part in relative.parts):
            continue
        if path.name in ('platform.local.txt', 'wchisp', 'wchisp.exe') or path.suffix == '.pyc':
            continue
        info = zipfile.ZipInfo('FireFLY-Arduino-0.1.0/' + relative.as_posix(), (2026,10,16,0,0,0))
        info.external_attr = 0o100644 << 16
        info.compress_type = zipfile.ZIP_DEFLATED
        z.writestr(info, path.read_bytes())
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
checksum = hashlib.sha256(archive.read_bytes()).hexdigest()
(archive.with_suffix('.zip.sha256')).write_text(checksum + '  ' + archive.name + '\n')
downloads = ROOT / 'website/dist/downloads'
shutil.copy2(archive, downloads / archive.name)
shutil.copy2(archive.with_suffix('.zip.sha256'), downloads / (archive.name + '.sha256'))
print(archive, archive.stat().st_size, 'bytes', checksum)
