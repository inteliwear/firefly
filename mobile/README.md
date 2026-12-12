# FireFLY Studio · local builds

The iOS, Android, and web apps bundle a real WebAssembly Clang/LLD toolchain. Sketch compilation, linking, image validation, CRC calculation and UF2 generation run on the device. There is no computer bridge, remote compiler, or build service.

| Capability | iOS / iPadOS | Android | Web |
| --- | --- | --- | --- |
| Edit and build sketches locally | Yes | Yes | Yes |
| Compiler included | App bundle | APK | Static assets, cached for offline use |
| USB upload | Write to remembered USB folder | Detect mounted FireFLY drive; direct USB host fallback | WebUSB where supported, or download/copy UF2 |
| Factory bootloader command | Write FACTORY.UF2 to USB folder | Drive write or USB control request | Download command or WebUSB |
| Coding agent | Your AI endpoint | Your AI endpoint | Your AI endpoint, with CORS |

## Use the app

Open **Code**, edit the sketch, and tap **Build sketch**. No pairing, login, or network connection is needed for builds. The first build initializes the bundled compiler; subsequent builds reuse its compiled Wasm module. Compilation runs in a worker so the editor stays responsive. A build exceeding 90 seconds terminates its worker.

The app produces an application UF2 for the cooperative FireFLY Runtime SDK, ABI 1. The reference profile supports the PB12 test LED. The PCB profile supports the FireFLY board's mapped pins and pixels. This is the existing small SDK, not the complete Arduino ecosystem or CircuitPython. The resident USB runtime must already be installed on the board.

The bundle contains Clang 22.1.0 with its RISC-V backend and ELF linker, SDK headers and entry points, the linker script, freestanding compiler-rt helpers for soft floating point and integer arithmetic, memory helpers, and ELF/UF2 conversion. Output targets RV32IM with software floating point, a 38,656-byte app slot and 6 KiB application RAM. Flash/RAM overflow fails the build. The compiler and resources are checksum-verified before use. The main Wasm binary is about 71 MiB uncompressed; the development APK is about 21 MiB compressed.

Source and non-secret settings persist locally. API keys stay in memory until the app closes. iOS uses a private on-device loopback asset origin so Web Workers can load the bundled tools; it listens only on 127.0.0.1 and performs no remote compilation. Its source/settings also persist in native storage across restarts and port changes.

## Bring your own agent

Under **Agent settings**, enter the full Chat Completions endpoint URL, model ID and bearer API key if required. For example, the URL shape is `https://your-provider.example/v1/chat/completions`. Local endpoints can leave the key blank.

The app sends the task, sketch, SDK header and compiler feedback directly to your chosen endpoint. It compiles each proposal locally and returns build errors to the model for up to three attempts. Review and apply a proposal before choosing a separate upload action. A stale proposal cannot overwrite edits made while the agent was working.

Builds work offline. Agent coding needs access to the endpoint you chose. Native apps support HTTPS and private-network HTTP endpoints. A web endpoint must permit browser CORS requests from the Studio site's origin; an HTTPS deployment generally requires an HTTPS endpoint. The app does not proxy API keys or model requests through a computer.

## Upload

On iOS, connect the board and use **Device → Choose USB folder** to select the FIREFLY drive root. The app validates `INFO_UF2.TXT` and remembers a security-scoped bookmark. After building, **Write UF2 to USB drive** writes `Sketch.uf2` straight to that folder without another save dialog. **Factory ISP via USB drive** writes the exact `FACTORY.UF2` recovery command. Reconnect the same drive or reselect the folder if iOS revokes access. Start WCH ISP promptly after entering factory mode.

On Android 11+, **Enable automatic drive access** opens the system's per-app “All files access” setting. This is a broad storage permission; it is required for automatic discovery and direct path writes to mounted USB roots. Once granted, the app enumerates mounted removable volumes and offers only drives with the exact FireFLY board identity. A single matching drive is selected automatically; if several match, choose one. Refresh and volume-change notifications update the list. The app never grants itself this permission. Google Play restricts this permission, so store distribution may need the folder-only route instead. Official reference: https://developer.android.com/training/data-storage/manage-all-files.

**Choose USB folder instead** uses Android's system folder picker and a persisted URI grant, avoiding broad storage access. This also works on older Android versions. Both folder and automatic-drive paths validate the UF2 before opening the destination, write a fixed filename directly, flush and close the file, and avoid temporary UF2/rename operations on the virtual drive. A missing or unrelated drive produces an error. Successful copying does not verify installation.

Android's existing **Find boards → Allow USB access → Upload directly** path remains available when the drive does not mount. It validates the UF2 and full runtime serial, then checks the storage identity and 4 MiB capacity before sending MSC WRITE10 commands. It checks completion status for every block and leaves the CDC interface available. No disk mount or root access is required. **Export UF2** also remains available on both platforms.

On the web, WebUSB depends on the browser and OS. If the OS owns the storage interface, download the UF2 and copy it to the mounted FIREFLY drive. No system driver is detached. Browsers without WebUSB can still compile and export.

Files upload requires FIREFLY to mount. The firmware/host mount issue discussed earlier is separate from the compiler work. File export or successful MSC acknowledgements do not prove flash readback or correct app behavior. Physical phone-to-board transfers still need validation.

## Build the app packages

The compiler binary and runtime assets are included under `mobile/shared/toolchain/`. Node/esbuild are development bundling tools; they are not needed by app users.

```sh
# Verify the included assets and build native packages.
python3 mobile/tools/build_android.py
python3 mobile/tools/build_ios.py

# Create the static web distribution and offline service worker.
python3 mobile/tools/build_web.py
```

Android needs Java 17+, Android platform 36 and build-tools 36.0.0; set ANDROID_HOME or pass `--sdk`. Output: `.build/mobile/android/FireflyStudio-debug.apk`. It is a development APK signed with a generated development key.

For iOS, open the generated `mobile/ios/FireflyStudio.xcodeproj`, select your development team and run on your phone, or use `build_ios.py --device --team YOUR_TEAM_ID --udid YOUR_PHONE_UDID`. The explicit UDID lets Xcode register that phone and the script checks that the resulting profile includes it. Simulator output is under `.build/mobile/ios/Build/Products/Debug-iphonesimulator/`. Phone installation requires Apple's development signing. Xcode's resource stripping is disabled so the bundled RISC-V archive stays byte-for-byte intact.

The web distribution is `.build/mobile/web/`. Serve those files from a static HTTPS host. For a localhost preview:

```sh
python3 -m http.server 8782 --bind 127.0.0.1 --directory .build/mobile/web
```

The preview server only serves static files. It never receives sketch/build requests. After the service worker has cached the assets, reload and build without the server or network. The initial web visit needs to download the bundled compiler. Private browsing, disabled service workers, or insufficient storage can prevent offline caching.

## Rebuild bundled assets during development

After SDK or compiler orchestration changes:

```sh
npm install --prefix mobile
python3 mobile/tools/prepare_toolchain.py
```

`prepare_toolchain.py --fetch` retrieves a missing compiler from its pinned URL and verifies its SHA-256. Apps never download this toolchain at runtime. The original compiler provenance, license and exact hash are recorded in `mobile/shared/toolchain/manifest.json` and `NOTICE.txt`.

To rebuild the freestanding runtime archive, use `mobile/tools/rebuild_builtins.py --clang /path/to/LLVM22/clang`, then prepare the assets again. Corresponding compiler-rt source is vendored under `mobile/toolchain/compiler-rt`, with its LLVM license. WCH GCC remains available for resident firmware development; app users need neither it nor a computer.

## Tests

```sh
python3 mobile/tools/test.py
node firmware/tests/runtime.mjs

# Optional: exercise the actual shipped compiler on an attached Android device.
python3 mobile/tools/test_android_device.py --serial YOUR_ADB_SERIAL
```

The local compiler integration tests run the actual bundled Wasm compiler, pass its UF2 through the real resident update/validation code, and execute the resulting RISC-V app in the board interpreter. Checks cover blink timing, constructors, initialized data, soft float, 64-bit division, diagnostics, size limits, determinism and invalid inputs. Java and Swift tests independently validate upload images, factory command bytes, exact mounted-drive writes, unrelated/missing drive rejection, corrupted images, and symlink destinations. See `VALIDATION.md` for device, simulator and browser evidence.
