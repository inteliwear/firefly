#!/usr/bin/env python3
"""Install FireFLY into the Arduino sketchbook; requires Python 3 and Arduino CLI."""
import argparse
import datetime
import hashlib
import io
import json
import os
import pathlib
import platform
import shutil
import subprocess
import sys
import tarfile
import urllib.request
import zipfile

ROOT = pathlib.Path(__file__).resolve().parent
INDEX = 'https://github.com/openwch/board_manager_files/raw/main/package_ch32v_index.json'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli', help='Path to arduino-cli (auto-detected when possible)')
    parser.add_argument('--config-file', help='Optional Arduino CLI YAML configuration')
    args = parser.parse_args()
    cli = args.cli or shutil.which('arduino-cli')
    candidates = [
        pathlib.Path('/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli'),
        pathlib.Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs/Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe',
        pathlib.Path(os.environ.get('PROGRAMFILES', '')) / 'Arduino IDE/resources/app/lib/backend/resources/arduino-cli.exe',
    ]
    if not cli:
        cli = next((str(p) for p in candidates if p.is_file()), None)
    if not cli:
        sys.exit('Install Arduino IDE / Arduino CLI, then rerun with --cli /path/to/arduino-cli.')
    ide_config = pathlib.Path.home() / '.arduinoIDE/arduino-cli.yaml'
    config_path = args.config_file or (str(ide_config) if ide_config.is_file() else None)
    base = [cli] + (['--config-file', config_path] if config_path else [])
    # config dump omits defaults. config get resolves both saved values and defaults.
    sketchbook = pathlib.Path(subprocess.check_output(base + ['config', 'get', 'directories.user'], text=True).strip()).expanduser()
    # Official WCH toolchain dependency, pinned for reproducible builds.
    core_info = json.loads(subprocess.check_output(base + ['core', 'list', '--format', 'json']))
    installed = core_info if isinstance(core_info, list) else core_info.get('platforms', [])
    has_core = any(p.get('id') == 'WCH:ch32v' and p.get('installed_version', p.get('installed')) == '1.0.4' for p in installed)
    if not has_core:
        subprocess.run(base + ['core', 'update-index', '--additional-urls', INDEX], check=True)
        subprocess.run(base + ['core', 'install', 'WCH:ch32v@1.0.4', '--additional-urls', INDEX], check=True)
    system = {'Darwin': 'macos', 'Linux': 'linux', 'Windows': 'win'}.get(platform.system())
    machine = platform.machine().lower()
    arch = 'arm64' if machine in ('arm64', 'aarch64') else 'x64' if machine in ('x86_64', 'amd64') else None
    if system == 'linux' and arch == 'arm64':
        arch = 'aarch64'
    if not system or not arch or (system == 'win' and arch != 'x64'):
        sys.exit('Unsupported host platform. Supported: macOS arm64/x64, Linux aarch64/x64, Windows x64.')
    asset = f'wchisp-v0.3.0-{system}-{arch}.' + ('zip' if system == 'win' else 'tar.gz')
    metadata = json.loads((ROOT / 'tools/wchisp-downloads.json').read_text())[asset]
    print('Downloading and verifying wchisp 0.3.0...')
    data = urllib.request.urlopen(metadata['url'], timeout=90).read()
    if hashlib.sha256(data).hexdigest() != metadata['sha256']:
        sys.exit('Uploader checksum mismatch; installation aborted.')
    binary_name = 'wchisp.exe' if system == 'win' else 'wchisp'
    if system == 'win':
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            matches = [name for name in archive.namelist() if pathlib.PurePosixPath(name).name == binary_name]
            if len(matches) != 1: sys.exit('Unexpected uploader archive layout.')
            binary = archive.read(matches[0])
    else:
        with tarfile.open(fileobj=io.BytesIO(data), mode='r:gz') as archive:
            matches = [m for m in archive.getmembers() if m.isfile() and pathlib.PurePosixPath(m.name).name == binary_name]
            if len(matches) != 1: sys.exit('Unexpected uploader archive layout.')
            binary = archive.extractfile(matches[0]).read()
    target = sketchbook / 'hardware/firefly/ch32'
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists() or target.is_symlink():
        # Backups outside hardware/ avoid duplicate board discovery.
        backup_root = sketchbook / 'firefly-backups'
        backup_root.mkdir(exist_ok=True)
        backup = backup_root / datetime.datetime.now().strftime('ch32-%Y%m%d-%H%M%S-%f')
        target.rename(backup)
        print('Previous installation preserved:', backup)
    shutil.copytree(ROOT / 'hardware/firefly/ch32', target,
                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'platform.local.txt'))
    tool = target / 'tools' / binary_name
    tool.write_bytes(binary)
    tool.chmod(0o755)
    # Explicit interpreter means no shell, PATH, or Python file-association dependency.
    python = pathlib.Path(sys.executable).resolve().as_posix()
    (target / 'platform.local.txt').write_text(
        'tools.wchisp.path={runtime.platform.path}/tools/\n'
        f'tools.wchisp.python={python}\n'
        'tools.wchisp.upload.pattern="{python}" "{runtime.platform.path}/tools/upload.py" "{path}{cmd}" "{build.path}/{build.project_name}.elf"\n')
    print('Installed:', target)
    print('Restart Arduino IDE. Select FireFLY under Tools > Board.')
    print('First upload: USB recovery mode; hold BOOT while connecting USB.')
    print('Later uploads: USB automatic mode; select FireFLY serial port.')


if __name__ == '__main__':
    main()
