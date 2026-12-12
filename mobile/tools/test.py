#!/usr/bin/env python3
import pathlib
import subprocess

ROOT=pathlib.Path(__file__).resolve().parents[2]
OUT=ROOT/'.build/mobile/tests'
OUT.mkdir(parents=True,exist_ok=True)
def run(*args):subprocess.run([str(a) for a in args],cwd=ROOT,check=True)
run('node','mobile/tests/local-compiler.mjs')
run('node','mobile/tests/agent.mjs')
run('javac','--release','17','-d',OUT,ROOT/'mobile/android/src/com/firefly/studio/Protocol.java',ROOT/'mobile/tests/ProtocolTest.java')
run('java','-cp',OUT,'ProtocolTest',OUT/'Sketch.uf2',OUT/'FACTORY.UF2')
run('swiftc',ROOT/'mobile/ios/FireflyStudio/UF2.swift',ROOT/'mobile/tests/UF2Test.swift','-o',OUT/'ios-protocol-test')
run(OUT/'ios-protocol-test',OUT/'Sketch.uf2',OUT/'FACTORY.UF2')

run('javac','--release','17','-d',OUT,ROOT/'mobile/android/src/com/firefly/studio/Protocol.java',ROOT/'mobile/android/src/com/firefly/studio/MountedDrive.java',ROOT/'mobile/tests/MountedDriveTest.java')
run('java','-cp',OUT,'MountedDriveTest',OUT/'Sketch.uf2',OUT/'FACTORY.UF2')
run('swiftc',ROOT/'mobile/ios/FireflyStudio/UF2.swift',ROOT/'mobile/ios/FireflyStudio/MountedDrive.swift',ROOT/'mobile/tests/MountedDriveTest.swift','-o',OUT/'ios-drive-test')
run(OUT/'ios-drive-test',OUT/'Sketch.uf2',OUT/'FACTORY.UF2')
