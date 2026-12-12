#!/usr/bin/env python3
"""Generate the dependency-free Xcode project and build for Simulator or a signed device."""
import argparse
from pathlib import Path
import plistlib
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PROJECT = ROOT/'mobile/ios/FireflyStudio.xcodeproj'


def project():
    PROJECT.mkdir(exist_ok=True)
    (PROJECT/'project.pbxproj').write_text('''// !$*UTF8*$!
{ archiveVersion = 1; classes = {}; objectVersion = 56; objects = {
A00000000000000000000001 = {isa = PBXProject; buildConfigurationList = A00000000000000000000002; compatibilityVersion = "Xcode 14.0"; developmentRegion = en; knownRegions = (en, Base); mainGroup = A00000000000000000000003; productRefGroup = A00000000000000000000004; projectDirPath = ""; projectRoot = ""; targets = (A00000000000000000000005); };
A00000000000000000000002 = {isa = XCConfigurationList; buildConfigurations = (A00000000000000000000010, A00000000000000000000011); defaultConfigurationIsVisible = 0; defaultConfigurationName = Release; };
A00000000000000000000003 = {isa = PBXGroup; children = (A00000000000000000000006, A00000000000000000000007, A00000000000000000000008, A00000000000000000000009, A00000000000000000000022, A00000000000000000000024, A00000000000000000000026, A00000000000000000000004); sourceTree = "<group>"; };
A00000000000000000000004 = {isa = PBXGroup; children = (A00000000000000000000012); name = Products; sourceTree = "<group>"; };
A00000000000000000000005 = {isa = PBXNativeTarget; buildConfigurationList = A00000000000000000000013; buildPhases = (A00000000000000000000014, A00000000000000000000015, A00000000000000000000016); buildRules = (); dependencies = (); name = FireflyStudio; productName = FireflyStudio; productReference = A00000000000000000000012; productType = "com.apple.product-type.application"; };
A00000000000000000000006 = {isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = FireflyStudio/App.swift; sourceTree = "<group>"; };
A00000000000000000000007 = {isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = FireflyStudio/UF2.swift; sourceTree = "<group>"; };
A00000000000000000000008 = {isa = PBXFileReference; lastKnownFileType = folder; name = shared; path = ../shared; sourceTree = "<group>"; };
A00000000000000000000009 = {isa = PBXFileReference; lastKnownFileType = text.plist.xml; path = FireflyStudio/Info.plist; sourceTree = "<group>"; };
A00000000000000000000010 = {isa = XCBuildConfiguration; buildSettings = {SDKROOT = iphoneos; IPHONEOS_DEPLOYMENT_TARGET = 16.0; CLANG_ENABLE_MODULES = YES; }; name = Debug; };
A00000000000000000000011 = {isa = XCBuildConfiguration; buildSettings = {SDKROOT = iphoneos; IPHONEOS_DEPLOYMENT_TARGET = 16.0; CLANG_ENABLE_MODULES = YES; }; name = Release; };
A00000000000000000000012 = {isa = PBXFileReference; explicitFileType = wrapper.application; includeInIndex = 0; path = FireflyStudio.app; sourceTree = BUILT_PRODUCTS_DIR; };
A00000000000000000000013 = {isa = XCConfigurationList; buildConfigurations = (A00000000000000000000017, A00000000000000000000018); defaultConfigurationIsVisible = 0; defaultConfigurationName = Release; };
A00000000000000000000014 = {isa = PBXSourcesBuildPhase; buildActionMask = 2147483647; files = (A00000000000000000000019, A00000000000000000000020, A00000000000000000000025, A00000000000000000000027); runOnlyForDeploymentPostprocessing = 0; };
A00000000000000000000015 = {isa = PBXFrameworksBuildPhase; buildActionMask = 2147483647; files = (); runOnlyForDeploymentPostprocessing = 0; };
A00000000000000000000016 = {isa = PBXResourcesBuildPhase; buildActionMask = 2147483647; files = (A00000000000000000000021, A00000000000000000000023); runOnlyForDeploymentPostprocessing = 0; };
A00000000000000000000017 = {isa = XCBuildConfiguration; buildSettings = {COPY_PHASE_STRIP = NO; STRIP_INSTALLED_PRODUCT = NO; ASSETCATALOG_COMPILER_APPICON_NAME = AppIcon; PRODUCT_BUNDLE_IDENTIFIER = com.firefly.studio; PRODUCT_NAME = "$(TARGET_NAME)"; INFOPLIST_FILE = FireflyStudio/Info.plist; SWIFT_VERSION = 5.0; SWIFT_OPTIMIZATION_LEVEL = "-Onone"; TARGETED_DEVICE_FAMILY = "1,2"; CODE_SIGN_STYLE = Automatic; }; name = Debug; };
A00000000000000000000018 = {isa = XCBuildConfiguration; buildSettings = {COPY_PHASE_STRIP = NO; STRIP_INSTALLED_PRODUCT = NO; ASSETCATALOG_COMPILER_APPICON_NAME = AppIcon; PRODUCT_BUNDLE_IDENTIFIER = com.firefly.studio; PRODUCT_NAME = "$(TARGET_NAME)"; INFOPLIST_FILE = FireflyStudio/Info.plist; SWIFT_VERSION = 5.0; SWIFT_OPTIMIZATION_LEVEL = "-O"; TARGETED_DEVICE_FAMILY = "1,2"; CODE_SIGN_STYLE = Automatic; }; name = Release; };
A00000000000000000000019 = {isa = PBXBuildFile; fileRef = A00000000000000000000006; };
A00000000000000000000020 = {isa = PBXBuildFile; fileRef = A00000000000000000000007; };
A00000000000000000000021 = {isa = PBXBuildFile; fileRef = A00000000000000000000008; };
A00000000000000000000022 = {isa = PBXFileReference; lastKnownFileType = folder.assetcatalog; path = FireflyStudio/Assets.xcassets; sourceTree = "<group>"; };
A00000000000000000000023 = {isa = PBXBuildFile; fileRef = A00000000000000000000022; };
A00000000000000000000024 = {isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = FireflyStudio/AssetServer.swift; sourceTree = "<group>"; };
A00000000000000000000025 = {isa = PBXBuildFile; fileRef = A00000000000000000000024; };
A00000000000000000000026 = {isa = PBXFileReference; lastKnownFileType = sourcecode.swift; path = FireflyStudio/MountedDrive.swift; sourceTree = "<group>"; };
A00000000000000000000027 = {isa = PBXBuildFile; fileRef = A00000000000000000000026; };
}; rootObject = A00000000000000000000001; }
''')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--device', action='store_true')
    parser.add_argument('--team', help='Apple development team ID (needed for device signing)')
    parser.add_argument('--udid', help='Target iPhone/iPad UDID; register it and verify its signing profile')
    parser.add_argument('--project-only', action='store_true')
    args = parser.parse_args()
    subprocess.run(["python3",str(ROOT/"mobile/tools/prepare_toolchain.py"),"--check"],check=True)
    project()
    if args.project_only: return
    if args.device and not args.team: parser.error('--device requires --team YOUR_TEAM_ID')
    if args.udid and not args.device: parser.error('--udid requires --device')
    command = ['xcodebuild','-project',str(PROJECT),'-scheme','FireflyStudio','-configuration','Debug',
               '-destination',('id='+args.udid) if args.udid else ('generic/platform=iOS' if args.device else 'generic/platform=iOS Simulator'),
               '-derivedDataPath',str(ROOT/'.build/mobile/ios')]
    command += ['DEVELOPMENT_TEAM='+args.team] if args.device else ['CODE_SIGNING_ALLOWED=NO']
    if args.udid:
        command += ['-allowProvisioningUpdates','-allowProvisioningDeviceRegistration']
    subprocess.run(command,check=True)
    product=ROOT/'.build/mobile/ios/Build/Products'/('Debug-iphoneos' if args.device else 'Debug-iphonesimulator')/'FireflyStudio.app/shared'
    if args.udid:
        profile=plistlib.loads(subprocess.check_output(['security','cms','-D','-i',str(product.parent/'embedded.mobileprovision')]))
        if args.udid not in profile.get('ProvisionedDevices',[]):
            raise SystemExit('Signing profile does not include the target device: '+args.udid)
    for name in ['toolchain/clang.wasm','toolchain/builtins.a','toolchain/sdk.json','compiler-worker.js','browser-platform.js','local-build.js','studio.js','index.html']:
        if (product/name).read_bytes()!=(ROOT/'mobile/shared'/name).read_bytes():
            raise SystemExit('Xcode modified a bundled compiler asset: '+name)
    print('iOS bundled compiler assets verified byte-for-byte')


if __name__ == '__main__': main()
