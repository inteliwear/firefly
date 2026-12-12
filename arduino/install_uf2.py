#!/usr/bin/env python3
"""Install the separate FireFLY UF2 board into Arduino IDE's current sketchbook."""
import argparse
import datetime
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parent

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli');parser.add_argument('--config-file')
    args=parser.parse_args()
    cli=args.cli or shutil.which('arduino-cli')
    bundled=Path('/Applications/Arduino IDE.app/Contents/Resources/app/lib/backend/resources/arduino-cli')
    if not cli and bundled.exists():cli=str(bundled)
    if not cli:parser.error('Install Arduino IDE / CLI or use --cli /path/to/arduino-cli')
    config=Path(args.config_file).expanduser() if args.config_file else Path.home()/'.arduinoIDE/arduino-cli.yaml'
    base=[cli]+(['--config-file',str(config)] if config.exists() else [])
    metadata=json.loads(subprocess.check_output(base+['core','list','--format','json']))
    platforms=metadata if isinstance(metadata,list) else metadata.get('platforms',[])
    if not any(p.get('id')=='WCH:ch32v' and p.get('installed_version',p.get('installed'))=='1.0.4' for p in platforms):
        index='https://github.com/openwch/board_manager_files/raw/main/package_ch32v_index.json'
        subprocess.run(base+['core','update-index','--additional-urls',index],check=True)
        subprocess.run(base+['core','install','WCH:ch32v@1.0.4','--additional-urls',index],check=True)
    sketchbook=Path(subprocess.check_output(base+['config','get','directories.user'],text=True).strip()).expanduser()
    target=sketchbook/'hardware/firefly/runtime'
    target.parent.mkdir(parents=True,exist_ok=True)
    if target.exists() or target.is_symlink():
        backup=sketchbook/'firefly-backups'/('runtime-'+datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
        backup.parent.mkdir(exist_ok=True);target.rename(backup);print('Previous UF2 installation preserved:',backup)
    shutil.copytree(ROOT/'hardware/firefly/runtime',target,ignore=shutil.ignore_patterns('__pycache__','*.pyc','platform.local.txt'))
    python=Path(sys.executable).resolve().as_posix()
    (target/'platform.local.txt').write_text('tools.uf2.python='+python+'\n')
    print('Installed:',target)
    print('Restart Arduino IDE. Tools > Board > FireFLY UF2 Boards > FireFLY UF2 (resident USB runtime).')
    print('Use factory ISP once to install the resident. This board option builds application UF2 files only.')

if __name__=='__main__':main()
