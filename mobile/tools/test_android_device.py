#!/usr/bin/env python3
"""Run the actual bundled compiler in the app's WebView; never controls board hardware."""
import argparse
from pathlib import Path
import subprocess
import zipfile
import shutil

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'.build/mobile/android-test'
ANDROID=ROOT/'.build/mobile/android'


def run(*args):subprocess.run([str(a) for a in args],check=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--serial',required=True)
    p.add_argument('--sdk',type=Path,default=Path.home()/'Library/Android/sdk')
    a=p.parse_args();sdk=a.sdk;tools=sdk/'build-tools/36.0.0';android=sdk/'platforms/android-36/android.jar'
    OUT.mkdir(parents=True,exist_ok=True)
    classes=OUT/'classes'
    if classes.exists():shutil.rmtree(classes)
    classes.mkdir()
    manifest=OUT/'AndroidManifest.xml'
    manifest.write_text('<manifest xmlns:android="http://schemas.android.com/apk/res/android" package="com.firefly.studio.test"><uses-sdk android:minSdkVersion="26" android:targetSdkVersion="36"/><instrumentation android:name=".LocalCompilerTest" android:targetPackage="com.firefly.studio"/><application android:label="FireFLY Compiler Test"/></manifest>')
    run(tools/'aapt2','link','-o',OUT/'resources.apk','-I',android,'--manifest',manifest)
    run('javac','--release','17','-classpath',str(android)+':'+str(ANDROID/'classes'),'-d',classes,ROOT/'mobile/android/tests/LocalCompilerTest.java')
    run(tools/'d8','--lib',android,'--classpath',ANDROID/'classes','--min-api','26','--output',OUT,*sorted(classes.rglob('*.class')))
    shutil.copy2(OUT/'resources.apk',OUT/'unsigned.apk')
    with zipfile.ZipFile(OUT/'unsigned.apk','a') as z:z.write(OUT/'classes.dex','classes.dex')
    run(tools/'zipalign','-f','4',OUT/'unsigned.apk',OUT/'aligned.apk')
    run(tools/'apksigner','sign','--ks',ANDROID/'debug.keystore','--ks-pass','pass:android','--key-pass','pass:android','--out',OUT/'test.apk',OUT/'aligned.apk')
    adb=sdk/'platform-tools/adb'
    run(adb,'-s',a.serial,'install','-r',OUT/'test.apk')
    result=subprocess.run([str(adb),'-s',a.serial,'shell','am','instrument','-w','com.firefly.studio.test/.LocalCompilerTest'],capture_output=True,text=True,timeout=110)
    (OUT/(a.serial+'-results.txt')).write_text(result.stdout+result.stderr)
    print(result.stdout+result.stderr)
    # The temporary test package has no user data and is removed after the run.
    run(adb,'-s',a.serial,'uninstall','com.firefly.studio.test')
    if result.returncode or 'LOCAL_COMPILER_PASS' not in result.stdout:raise SystemExit('On-device local compiler integration failed')


if __name__=='__main__':main()
