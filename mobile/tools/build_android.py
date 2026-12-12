#!/usr/bin/env python3
"""Build a signed debug APK with Android SDK command-line tools; no Gradle dependencies."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import zipfile

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / 'mobile/android'
OUT = ROOT / '.build/mobile/android'


def run(*args):
    subprocess.run([str(x) for x in args], check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk', type=Path, default=Path(os.environ.get('ANDROID_HOME', str(Path.home() / 'Library/Android/sdk'))))
    args = parser.parse_args()
    sdk = args.sdk
    tools = sdk / 'build-tools/36.0.0'
    android = sdk / 'platforms/android-36/android.jar'
    for path in (tools / 'aapt2', android):
        if not path.exists(): parser.error('Install Android platform 36 and build-tools 36.0.0; missing ' + str(path))
    run("python3",ROOT/"mobile/tools/prepare_toolchain.py","--check")
    OUT.mkdir(parents=True, exist_ok=True)
    classes = OUT / 'classes'
    if classes.exists(): shutil.rmtree(classes)
    classes.mkdir()
    run(tools/'aapt2','compile','--dir',APP/'res','-o',OUT/'resources.zip')
    run(tools/'aapt2','link','-o',OUT/'resources.apk','-I',android,'--manifest',APP/'AndroidManifest.xml',
        '-A',ROOT/'mobile/shared',OUT/'resources.zip')
    sources = sorted((APP/'src').rglob('*.java'))
    run('javac','--release','17','-classpath',android,'-d',classes,*sources)
    run(tools/'d8','--lib',android,'--min-api','26','--output',OUT,*sorted(classes.rglob('*.class')))
    unsigned = OUT/'unsigned.apk'
    shutil.copy2(OUT/'resources.apk',unsigned)
    with zipfile.ZipFile(unsigned,'a') as archive: archive.write(OUT/'classes.dex','classes.dex')
    run(tools/'zipalign','-f','4',unsigned,OUT/'aligned.apk')
    keystore = OUT/'debug.keystore'
    if not keystore.exists():
        run('keytool','-genkeypair','-keystore',keystore,'-storepass','android','-keypass','android',
            '-alias','androiddebugkey','-dname','CN=FireFLY Debug,O=Development,C=US','-keyalg','RSA','-keysize','2048','-validity','10000')
    apk = OUT/'FireflyStudio-debug.apk'
    run(tools/'apksigner','sign','--ks',keystore,'--ks-pass','pass:android','--key-pass','pass:android','--out',apk,OUT/'aligned.apk')
    run(tools/'apksigner','verify',apk)
    with zipfile.ZipFile(apk) as archive:
        for path in (ROOT/'mobile/shared').rglob('*'):
            if path.is_file() and archive.read('assets/'+path.relative_to(ROOT/'mobile/shared').as_posix())!=path.read_bytes():
                raise SystemExit('Android modified a bundled asset: '+str(path))
    print('APK:',apk)
    print('Android bundled compiler assets verified byte-for-byte')


if __name__ == '__main__': main()
