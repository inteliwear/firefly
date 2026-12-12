(() => {
  // mobile/shared/toolchain/wasi/wasi_defs.js
  var RIGHTS_FD_DATASYNC = 1 << 0;
  var RIGHTS_FD_READ = 1 << 1;
  var RIGHTS_FD_SEEK = 1 << 2;
  var RIGHTS_FD_FDSTAT_SET_FLAGS = 1 << 3;
  var RIGHTS_FD_SYNC = 1 << 4;
  var RIGHTS_FD_TELL = 1 << 5;
  var RIGHTS_FD_WRITE = 1 << 6;
  var RIGHTS_FD_ADVISE = 1 << 7;
  var RIGHTS_FD_ALLOCATE = 1 << 8;
  var RIGHTS_PATH_CREATE_DIRECTORY = 1 << 9;
  var RIGHTS_PATH_CREATE_FILE = 1 << 10;
  var RIGHTS_PATH_LINK_SOURCE = 1 << 11;
  var RIGHTS_PATH_LINK_TARGET = 1 << 12;
  var RIGHTS_PATH_OPEN = 1 << 13;
  var RIGHTS_FD_READDIR = 1 << 14;
  var RIGHTS_PATH_READLINK = 1 << 15;
  var RIGHTS_PATH_RENAME_SOURCE = 1 << 16;
  var RIGHTS_PATH_RENAME_TARGET = 1 << 17;
  var RIGHTS_PATH_FILESTAT_GET = 1 << 18;
  var RIGHTS_PATH_FILESTAT_SET_SIZE = 1 << 19;
  var RIGHTS_PATH_FILESTAT_SET_TIMES = 1 << 20;
  var RIGHTS_FD_FILESTAT_GET = 1 << 21;
  var RIGHTS_FD_FILESTAT_SET_SIZE = 1 << 22;
  var RIGHTS_FD_FILESTAT_SET_TIMES = 1 << 23;
  var RIGHTS_PATH_SYMLINK = 1 << 24;
  var RIGHTS_PATH_REMOVE_DIRECTORY = 1 << 25;
  var RIGHTS_PATH_UNLINK_FILE = 1 << 26;
  var RIGHTS_POLL_FD_READWRITE = 1 << 27;
  var RIGHTS_SOCK_SHUTDOWN = 1 << 28;
  var FDFLAGS_APPEND = 1 << 0;
  var FDFLAGS_DSYNC = 1 << 1;
  var FDFLAGS_NONBLOCK = 1 << 2;
  var FDFLAGS_RSYNC = 1 << 3;
  var FDFLAGS_SYNC = 1 << 4;
  var FSTFLAGS_ATIM = 1 << 0;
  var FSTFLAGS_ATIM_NOW = 1 << 1;
  var FSTFLAGS_MTIM = 1 << 2;
  var FSTFLAGS_MTIM_NOW = 1 << 3;
  var OFLAGS_CREAT = 1 << 0;
  var OFLAGS_DIRECTORY = 1 << 1;
  var OFLAGS_EXCL = 1 << 2;
  var OFLAGS_TRUNC = 1 << 3;
  var EVENTRWFLAGS_FD_READWRITE_HANGUP = 1 << 0;
  var SUBCLOCKFLAGS_SUBSCRIPTION_CLOCK_ABSTIME = 1 << 0;
  var RIFLAGS_RECV_PEEK = 1 << 0;
  var RIFLAGS_RECV_WAITALL = 1 << 1;
  var ROFLAGS_RECV_DATA_TRUNCATED = 1 << 0;
  var SDFLAGS_RD = 1 << 0;
  var SDFLAGS_WR = 1 << 1;

  // mobile/shared/toolchain/wasi/debug.js
  var Debug = class Debug2 {
    enable(enabled) {
      this.log = createLogger(enabled === void 0 ? true : enabled, this.prefix);
    }
    get enabled() {
      return this.isEnabled;
    }
    constructor(isEnabled) {
      this.isEnabled = isEnabled;
      this.prefix = "wasi:";
      this.enable(isEnabled);
    }
  };
  function createLogger(enabled, prefix) {
    if (enabled) {
      const a = console.log.bind(console, "%c%s", "color: #265BA0", prefix);
      return a;
    } else {
      return () => {
      };
    }
  }
  var debug = new Debug(false);

  // mobile/shared/toolchain/wasi/fd.js
  var Inode = class _Inode {
    static issue_ino() {
      return _Inode.next_ino++;
    }
    static root_ino() {
      return 0n;
    }
    constructor() {
      this.ino = _Inode.issue_ino();
    }
  };
  Inode.next_ino = 1n;

  // mobile/shared/toolchain/compiler.mjs
  var BASE = 24576;
  var LIMIT = 63232;
  var encoder = new TextEncoder();
  var word = (bytes, offset) => new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength).getUint32(offset, true);
  var setWord = (bytes, offset, value) => new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength).setUint32(offset, value, true);
  function crc32(bytes) {
    let crc = 4294967295;
    for (const byte of bytes) {
      crc ^= byte;
      for (let bit = 0; bit < 8; bit++) crc = crc >>> 1 ^ (crc & 1 ? 3988292384 : 0);
    }
    return ~crc >>> 0;
  }
  function seal(image) {
    if (image.length < 64 || image.length > LIMIT - BASE || word(image, 0) !== 827343174 || word(image, 4) !== 1 || word(image, 8) !== image.length)
      throw new Error("Compiler output is not a valid FireFLY SDK image");
    const inside = (address) => address >= BASE + 64 && address < BASE + image.length && address % 4 === 0;
    if (!inside(word(image, 12)) || !inside(word(image, 16))) throw new Error("Invalid application entry points");
    const ram = (start, size) => start >= 536883200 && start <= 536889344 && size <= 536889344 - start;
    for (const offset of [20, 24, 28, 32, 36, 40, 44]) if (word(image, offset) % 4) throw new Error("Unaligned application header");
    if (!ram(word(image, 24), word(image, 28)) || !ram(word(image, 32), word(image, 36))) throw new Error("Application RAM exceeds 6 KiB");
    if (word(image, 20) < BASE || word(image, 20) + word(image, 28) > BASE + image.length) throw new Error("Invalid initialized data");
    const initStart = word(image, 40), initEnd = word(image, 44);
    if (initStart % 4 || initEnd % 4 || initStart < BASE || initEnd < initStart || initEnd > BASE + image.length) throw new Error("Invalid constructors");
    if (word(image, 28) && word(image, 36) && word(image, 24) < word(image, 32) + word(image, 36) && word(image, 32) < word(image, 24) + word(image, 28)) throw new Error("Overlapping application RAM");
    for (let p = initStart; p < initEnd; p += 4) if (!inside(word(image, p - BASE))) throw new Error("Invalid constructor entry");
    setWord(image, 48, 0);
    setWord(image, 48, crc32(image));
    return image;
  }
  function toUF2(image) {
    seal(image);
    const count = Math.ceil(image.length / 256), tag = word(image, 48), result = new Uint8Array(count * 512);
    for (let i = 0; i < count; i++) {
      const b = result.subarray(i * 512, (i + 1) * 512);
      [171066965, 2656915799, 8192, BASE + i * 256, 256, i, count, 2628900648].forEach((v, j) => setWord(b, j * 4, v));
      b.fill(255, 32, 288);
      b.set(image.subarray(i * 256, (i + 1) * 256), 32);
      setWord(b, 288, tag);
      setWord(b, 508, 179400496);
    }
    return result;
  }
  function factoryCommand() {
    const b = new Uint8Array(512);
    [171066965, 2656915799, 8193, 0, 32, 0, 1, 2628900648].forEach((v, j) => setWord(b, j * 4, v));
    b.set(encoder.encode("FireFLY factory ISP request v1\r\n"), 32);
    setWord(b, 508, 179400496);
    return b;
  }

  // mobile/toolchain/web-entry.mjs
  var decode = (value) => Uint8Array.from(atob(value), (c) => c.charCodeAt(0));
  function validate(bytes) {
    if (!bytes.length || bytes.length % 512 || bytes.length > 151 * 512) throw new Error("Invalid application UF2 length");
    const size = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength).getUint32(40, true);
    if (size < 64 || size > 38656 || Math.ceil(size / 256) !== bytes.length / 512) throw new Error("Invalid application size");
    const image = new Uint8Array(size);
    for (let i = 0; i < bytes.length / 512; i++) image.set(bytes.subarray(i * 512 + 32, i * 512 + 32 + Math.min(256, size - i * 256)), i * 256);
    const canonical = toUF2(image);
    if (canonical.length !== bytes.length || canonical.some((b, i) => b !== bytes[i])) throw new Error("Damaged or wrong-family application UF2");
  }
  function download(data, name) {
    const url = URL.createObjectURL(new Blob([data], { type: "application/octet-stream" }));
    const link = document.createElement("a");
    link.href = url;
    link.download = name;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 6e4);
    return { status: "exported", detail: "UF2 downloaded. Copy it to the FIREFLY USB drive. Saving a file does not verify installation." };
  }
  async function deviceFor(serial) {
    const matches = (await navigator.usb.getDevices()).filter((d) => d.vendorId === 4617 && d.productId === 1 && d.serialNumber === serial && d.manufacturerName === "FireFLY" && d.productName === "FireFLY Runtime");
    if (matches.length !== 1) throw new Error("Select exactly one connected FireFLY runtime board");
    const device = matches[0];
    await device.open();
    if (!device.configuration) await device.selectConfiguration(1);
    return device;
  }
  async function upload(serial, bytes) {
    validate(bytes);
    const device = await deviceFor(serial);
    let claimed = false, tag = 0;
    try {
      try {
        await device.claimInterface(2);
        claimed = true;
      } catch {
        throw new Error("The system owns the USB disk interface. Download the UF2 and copy it to the mounted FIREFLY drive, or use Android direct USB.");
      }
      const write = async (data) => {
        const r = await device.transferOut(3, data);
        if (r.status !== "ok" || r.bytesWritten !== data.length) throw new Error("USB write failed; reconnect before retrying");
      };
      const read = async (size) => {
        const r = await device.transferIn(3, size);
        if (r.status !== "ok" || r.data?.byteLength !== size) throw new Error("USB read failed; reconnect before retrying");
        return new Uint8Array(r.data.buffer, r.data.byteOffset, r.data.byteLength);
      };
      const command = async (cdb, payload, size = 0) => {
        const cbw = new Uint8Array(31), v = new DataView(cbw.buffer), current = ++tag;
        v.setUint32(0, 1128420181, true);
        v.setUint32(4, current, true);
        v.setUint32(8, payload?.length || size, true);
        cbw[12] = payload ? 0 : 128;
        cbw[14] = cdb.length;
        cbw.set(cdb, 15);
        await write(cbw);
        let data;
        if (payload) await write(payload);
        else if (size) data = await read(size);
        const csw = await read(13), s = new DataView(csw.buffer, csw.byteOffset, csw.byteLength);
        if (s.getUint32(0, true) !== 1396855637 || s.getUint32(4, true) !== current || s.getUint32(8, true) !== 0 || csw[12] !== 0) throw new Error("USB command failed; reconnect before retrying");
        return data;
      };
      const inquiry = await command([18, 0, 0, 0, 36, 0], null, 36);
      const text = new TextDecoder();
      if (text.decode(inquiry.subarray(8, 16)) !== "FireFLY " || text.decode(inquiry.subarray(16, 32)) !== "Resident UF2    ") throw new Error("Unexpected disk identity");
      const cap = await command([37, 0, 0, 0, 0, 0, 0, 0, 0, 0], null, 8), capacity = new DataView(cap.buffer, cap.byteOffset, cap.byteLength);
      if (capacity.getUint32(0) !== 8191 || capacity.getUint32(4) !== 512) throw new Error("Unexpected disk capacity");
      for (let i = 0; i < bytes.length; i += 512) await command([42, 0, 0, 0, 0, 29, 0, 0, 1, 0], bytes.subarray(i, i + 512));
      return { status: "transferred", verified: false, detail: "All USB writes acknowledged. Check the running sketch; flash readback was not performed." };
    } finally {
      if (claimed) await device.releaseInterface(2).catch(() => {
      });
      await device.close().catch(() => {
      });
    }
  }
  globalThis.FireflyWeb = {
    async call(method, args = {}) {
      switch (method) {
        case "info":
          return { platform: "web", directUsb: !!navigator.usb };
        case "export": {
          const bytes = decode(args.base64);
          validate(bytes);
          return download(bytes, "Sketch.uf2");
        }
        case "exportFactory":
          return download(factoryCommand(), "FACTORY.UF2");
        case "usbList": {
          if (!navigator.usb) throw new Error("This browser does not expose WebUSB. Export the UF2 and use Files to copy it to FIREFLY.");
          let devices = (await navigator.usb.getDevices()).filter((d) => d.vendorId === 4617 && d.productId === 1);
          if (!devices.length) devices = [await navigator.usb.requestDevice({ filters: [{ vendorId: 4617, productId: 1 }] })];
          return { devices: devices.map((d) => ({ id: d.serialNumber, serial: d.serialNumber, name: d.productName || "FireFLY Runtime" })) };
        }
        case "usbUpload":
          return upload(args.serial, decode(args.base64));
        case "usbFactory": {
          const device = await deviceFor(args.serial);
          try {
            const result = await device.controlTransferOut({ requestType: "vendor", recipient: "device", request: 68, value: 0, index: 0 }, new Uint8Array());
            if (result.status !== "ok") throw new Error("Factory request failed");
            return { status: "requested" };
          } finally {
            await device.close().catch(() => {
            });
          }
        }
        case "agentHttp": {
          const url = new URL(args.endpoint);
          if (!["https:", "http:"].includes(url.protocol) || url.username || url.password || url.search || url.hash) throw new Error("Use a Chat Completions HTTP(S) endpoint URL without credentials or query parameters");
          const response = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json", ...args.apiKey ? { Authorization: "Bearer " + args.apiKey } : {} }, body: JSON.stringify(args.body), credentials: "omit", redirect: "error" });
          if (!response.ok) throw new Error("AI endpoint returned HTTP " + response.status);
          return response.json();
        }
        default:
          throw new Error("Unknown browser action");
      }
    }
  };
  if (!window.FireflyNative && !window.webkit?.messageHandlers?.firefly && "serviceWorker" in navigator) {
    window.addEventListener("load", () => {
      const status = document.getElementById("offlineStatus");
      if (status) status.textContent = "CACHING OFFLINE TOOLS\u2026";
      navigator.serviceWorker.register("service-worker.js").then(() => navigator.serviceWorker.ready).then(() => {
        if (status) status.textContent = "OFFLINE READY";
      }).catch(() => {
        if (status) status.textContent = "BROWSER COMPILER \xB7 CACHE UNAVAILABLE";
      });
    });
  }
})();
