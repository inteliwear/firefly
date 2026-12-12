# Local compiler validation · 18 October 2026

The computer build bridge has been removed. The app packages and static web app contain Clang/LLD 22.1.0 as WebAssembly, the FireFLY SDK/linker layout, freestanding compiler-rt/memory helpers, and ELF/UF2 conversion. Sketch builds execute on the device.

## Actual platform checks

- **Pixel 10 Pro XL, physical Android phone:** updated APK installed and launched. An instrumentation integration test invoked the actual shipped app's WebView/worker/compiler and built a fresh PB12 sketch. The native upload validator accepted the generated UF2 and its SHA-256 matched the returned artifact. The test never invoked USB hardware, an AI service, or editor changes. Its temporary test APK was removed afterward.
- **iPhone 17 Pro / iOS 26.1 Simulator:** the real native app loaded its bundled compiler, built the PB12 sketch, and enabled UF2 export. Xcode initially altered the RISC-V runtime archive; resource stripping is now disabled, and the build script verifies packaged compiler assets byte-for-byte after each build. The iOS app serves those assets from an on-device, loopback-only origin; it makes no requests to a computer.
- **Browser:** the app displayed OFFLINE READY. The static asset server was then stopped, the page reloaded successfully, the sketch changed from a 500 ms interval to 750 ms, and the browser compiled and exported a new UF2 from its offline cache. The exported file was independently validated against the firmware's canonical UF2 converter and CRC logic.
- **Browser agent integration:** while the static server remained stopped, the app called a loopback-only test AI endpoint, locally compiled its deliberately invalid first proposal, returned the actual diagnostics to the endpoint, and displayed a passing second proposal. No real model/provider credentials were used, and no build server was running.

The physical Pixel build and offline browser build both generated a 240-byte RV32IM application in a 512-byte UF2, with identical SHA-256:

```text
7eb5320c05f00b65120a54c87ce963eb061608585fceb67290481a1eee659c59
```

The iOS Simulator's default 500 ms sketch built a 240-byte application with SHA-256:

```text
bb46ea4a505b9b60e860f7572082830738063260356b6d0372ab9b68a0564be7
```

## Software checks

`python3 mobile/tools/test.py` passes:

- Seven integration checks use the actual bundled Wasm compiler and real resident update validator, then execute the generated RV32IM code in the board interpreter: PB12 timing, initialized data/constructors, soft float and 64-bit division, invalid source/missing headers, flash/RAM overflow, determinism after failed builds, and invalid profile/source/ELF rejection.
- Agent workflow checks cover compiler feedback, repair, bounded attempts, and malformed API responses.
- Independent Java and Swift checks validate application UF2s, corrupted images and the exact factory command; Java also checks MSC completion handling.

`node firmware/tests/runtime.mjs` passes all 27 functional checks using WCH GCC. The SDK linker script now uses an explicit initialized-data load symbol so both GNU ld and Wasm LLD generate valid headers, including empty .data sections.

Both native build scripts verify the embedded compiler assets against their source bytes. Toolchain checksums and provenance are recorded in `mobile/shared/toolchain/manifest.json` and `NOTICE.txt`. The Wasm compiler's observed linear memory for the Pixel test was 26,542,080 bytes; this excludes browser/module/UI memory.

Detailed evidence is under `.build/mobile/`: `local-tests.txt`, `local-firmware-regression.txt`, `local-pixel-test.log`, `android-test/5B100DLCQ0009B-results.txt`, `web-offline.uf2`, local build logs and screenshots.

## Remaining limits

- Phone-to-board USB flashing is still unverified. The existing physical volume mount/UF2 update issue is separate from local compilation.
- iOS Files upload requires the FIREFLY drive to mount; WebUSB also depends on browser/OS interface availability.
- The updated iPhone build is signed using the owner's personal development team, but its generic provisioning profile does not include the connected iPhone 16 Pro Max. A direct installer exposed that mismatch after bypassing Xcode's developer disk image error. Device-specific registration/signing is pending while the phone is locked again. The build script now accepts `--udid`, requests registration and verifies that the resulting profile includes that phone. Physical installation has not succeeded yet.
- No real AI provider credentials or App Store/Play Store release were used. The firmware still uses development USB identifiers.

The connected board's firmware was not changed by this work.

## Mounted-drive update (0.3.0)

- Android and iOS Simulator builds pass with the new native drive APIs and unchanged bundled compiler hashes.
- Java and Swift filesystem integration tests write exact application and factory UF2 bytes to temporary drive fixtures. They reject missing/incorrect board information, corrupt UF2, a sketch misused as a factory command, oversized information files and symbolic-link destinations; rejected writes leave the previous sketch intact.
- iOS Simulator: the actual folder picker selected a test drive fixture, saved its bookmark, and the native Files coordination path wrote the exact canonical 512-byte `FACTORY.UF2`. After terminating and relaunching the app, the folder was recognized without another picker. The bundled compiler built the PB12 sketch and **Write UF2 to USB drive** wrote its exact 512-byte artifact (SHA-256 `bb46ea4a505b9b60e860f7572082830738063260356b6d0372ab9b68a0564be7`). This fixture is a normal simulator folder, not USB hardware.
- Android automatic discovery uses `StorageManager` mounted/removable volumes and requires user-enabled all-files access on Android 11+. A persisted document-tree grant is offered as a narrower fallback. No storage permission has been silently granted on the user's phone.
- The Pixel is currently disconnected; physical iPhone installation remains blocked by locking and the device-specific signing profile. Version 0.3.0 has not yet been installed on either physical phone. Real phone-to-board drive writes remain unverified.
