(() => {
  // mobile/shared/toolchain/wasi/wasi_defs.js
  var CLOCKID_REALTIME = 0;
  var CLOCKID_MONOTONIC = 1;
  var ERRNO_SUCCESS = 0;
  var ERRNO_BADF = 8;
  var ERRNO_EXIST = 20;
  var ERRNO_INVAL = 28;
  var ERRNO_ISDIR = 31;
  var ERRNO_NAMETOOLONG = 37;
  var ERRNO_NOENT = 44;
  var ERRNO_NOSYS = 52;
  var ERRNO_NOTDIR = 54;
  var ERRNO_NOTEMPTY = 55;
  var ERRNO_NOTSUP = 58;
  var ERRNO_PERM = 63;
  var ERRNO_NOTCAPABLE = 76;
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
  var Iovec = class _Iovec {
    static read_bytes(view, ptr) {
      const iovec = new _Iovec();
      iovec.buf = view.getUint32(ptr, true);
      iovec.buf_len = view.getUint32(ptr + 4, true);
      return iovec;
    }
    static read_bytes_array(view, ptr, len) {
      const iovecs = [];
      for (let i = 0; i < len; i++) {
        iovecs.push(_Iovec.read_bytes(view, ptr + 8 * i));
      }
      return iovecs;
    }
  };
  var Ciovec = class _Ciovec {
    static read_bytes(view, ptr) {
      const iovec = new _Ciovec();
      iovec.buf = view.getUint32(ptr, true);
      iovec.buf_len = view.getUint32(ptr + 4, true);
      return iovec;
    }
    static read_bytes_array(view, ptr, len) {
      const iovecs = [];
      for (let i = 0; i < len; i++) {
        iovecs.push(_Ciovec.read_bytes(view, ptr + 8 * i));
      }
      return iovecs;
    }
  };
  var WHENCE_SET = 0;
  var WHENCE_CUR = 1;
  var WHENCE_END = 2;
  var FILETYPE_CHARACTER_DEVICE = 2;
  var FILETYPE_DIRECTORY = 3;
  var FILETYPE_REGULAR_FILE = 4;
  var Dirent = class {
    head_length() {
      return 24;
    }
    name_length() {
      return this.dir_name.byteLength;
    }
    write_head_bytes(view, ptr) {
      view.setBigUint64(ptr, this.d_next, true);
      view.setBigUint64(ptr + 8, this.d_ino, true);
      view.setUint32(ptr + 16, this.dir_name.length, true);
      view.setUint8(ptr + 20, this.d_type);
    }
    write_name_bytes(view8, ptr, buf_len) {
      view8.set(this.dir_name.slice(0, Math.min(this.dir_name.byteLength, buf_len)), ptr);
    }
    constructor(next_cookie, d_ino, name, type) {
      const encoded_name = new TextEncoder().encode(name);
      this.d_next = next_cookie;
      this.d_ino = d_ino;
      this.d_namlen = encoded_name.byteLength;
      this.d_type = type;
      this.dir_name = encoded_name;
    }
  };
  var FDFLAGS_APPEND = 1 << 0;
  var FDFLAGS_DSYNC = 1 << 1;
  var FDFLAGS_NONBLOCK = 1 << 2;
  var FDFLAGS_RSYNC = 1 << 3;
  var FDFLAGS_SYNC = 1 << 4;
  var Fdstat = class {
    write_bytes(view, ptr) {
      view.setUint8(ptr, this.fs_filetype);
      view.setUint16(ptr + 2, this.fs_flags, true);
      view.setBigUint64(ptr + 8, this.fs_rights_base, true);
      view.setBigUint64(ptr + 16, this.fs_rights_inherited, true);
    }
    constructor(filetype, flags) {
      this.fs_rights_base = 0n;
      this.fs_rights_inherited = 0n;
      this.fs_filetype = filetype;
      this.fs_flags = flags;
    }
  };
  var FSTFLAGS_ATIM = 1 << 0;
  var FSTFLAGS_ATIM_NOW = 1 << 1;
  var FSTFLAGS_MTIM = 1 << 2;
  var FSTFLAGS_MTIM_NOW = 1 << 3;
  var OFLAGS_CREAT = 1 << 0;
  var OFLAGS_DIRECTORY = 1 << 1;
  var OFLAGS_EXCL = 1 << 2;
  var OFLAGS_TRUNC = 1 << 3;
  var Filestat = class {
    write_bytes(view, ptr) {
      view.setBigUint64(ptr, this.dev, true);
      view.setBigUint64(ptr + 8, this.ino, true);
      view.setUint8(ptr + 16, this.filetype);
      view.setBigUint64(ptr + 24, this.nlink, true);
      view.setBigUint64(ptr + 32, this.size, true);
      view.setBigUint64(ptr + 38, this.atim, true);
      view.setBigUint64(ptr + 46, this.mtim, true);
      view.setBigUint64(ptr + 52, this.ctim, true);
    }
    constructor(ino, filetype, size) {
      this.dev = 0n;
      this.nlink = 0n;
      this.atim = 0n;
      this.mtim = 0n;
      this.ctim = 0n;
      this.ino = ino;
      this.filetype = filetype;
      this.size = size;
    }
  };
  var EVENTTYPE_CLOCK = 0;
  var EVENTRWFLAGS_FD_READWRITE_HANGUP = 1 << 0;
  var SUBCLOCKFLAGS_SUBSCRIPTION_CLOCK_ABSTIME = 1 << 0;
  var Subscription = class _Subscription {
    static read_bytes(view, ptr) {
      return new _Subscription(view.getBigUint64(ptr, true), view.getUint8(ptr + 8), view.getUint32(ptr + 16, true), view.getBigUint64(ptr + 24, true), view.getUint16(ptr + 36, true));
    }
    constructor(userdata, eventtype, clockid, timeout, flags) {
      this.userdata = userdata;
      this.eventtype = eventtype;
      this.clockid = clockid;
      this.timeout = timeout;
      this.flags = flags;
    }
  };
  var Event = class {
    write_bytes(view, ptr) {
      view.setBigUint64(ptr, this.userdata, true);
      view.setUint16(ptr + 8, this.error, true);
      view.setUint8(ptr + 10, this.eventtype);
    }
    constructor(userdata, error, eventtype) {
      this.userdata = userdata;
      this.error = error;
      this.eventtype = eventtype;
    }
  };
  var RIFLAGS_RECV_PEEK = 1 << 0;
  var RIFLAGS_RECV_WAITALL = 1 << 1;
  var ROFLAGS_RECV_DATA_TRUNCATED = 1 << 0;
  var SDFLAGS_RD = 1 << 0;
  var SDFLAGS_WR = 1 << 1;
  var PREOPENTYPE_DIR = 0;
  var PrestatDir = class {
    write_bytes(view, ptr) {
      view.setUint32(ptr, this.pr_name.byteLength, true);
    }
    constructor(name) {
      this.pr_name = new TextEncoder().encode(name);
    }
  };
  var Prestat = class _Prestat {
    static dir(name) {
      const prestat = new _Prestat();
      prestat.tag = PREOPENTYPE_DIR;
      prestat.inner = new PrestatDir(name);
      return prestat;
    }
    write_bytes(view, ptr) {
      view.setUint32(ptr, this.tag, true);
      this.inner.write_bytes(view, ptr + 4);
    }
  };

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

  // mobile/shared/toolchain/wasi/wasi.js
  var WASIProcExit = class extends Error {
    constructor(code) {
      super("exit with exit code " + code);
      this.code = code;
    }
  };
  var WASI = class WASI2 {
    start(instance) {
      this.inst = instance;
      try {
        instance.exports._start();
        return 0;
      } catch (e) {
        if (e instanceof WASIProcExit) {
          return e.code;
        } else {
          throw e;
        }
      }
    }
    initialize(instance) {
      this.inst = instance;
      if (instance.exports._initialize) {
        instance.exports._initialize();
      }
    }
    constructor(args, env, fds, options = {}) {
      this.args = [];
      this.env = [];
      this.fds = [];
      debug.enable(options.debug);
      this.args = args;
      this.env = env;
      this.fds = fds;
      const self2 = this;
      this.wasiImport = { args_sizes_get(argc, argv_buf_size) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        buffer.setUint32(argc, self2.args.length, true);
        let buf_size = 0;
        for (const arg of self2.args) {
          buf_size += arg.length + 1;
        }
        buffer.setUint32(argv_buf_size, buf_size, true);
        debug.log(buffer.getUint32(argc, true), buffer.getUint32(argv_buf_size, true));
        return 0;
      }, args_get(argv, argv_buf) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        const orig_argv_buf = argv_buf;
        for (let i = 0; i < self2.args.length; i++) {
          buffer.setUint32(argv, argv_buf, true);
          argv += 4;
          const arg = new TextEncoder().encode(self2.args[i]);
          buffer8.set(arg, argv_buf);
          buffer.setUint8(argv_buf + arg.length, 0);
          argv_buf += arg.length + 1;
        }
        if (debug.enabled) {
          debug.log(new TextDecoder("utf-8").decode(buffer8.slice(orig_argv_buf, argv_buf)));
        }
        return 0;
      }, environ_sizes_get(environ_count, environ_size) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        buffer.setUint32(environ_count, self2.env.length, true);
        let buf_size = 0;
        for (const environ of self2.env) {
          buf_size += new TextEncoder().encode(environ).length + 1;
        }
        buffer.setUint32(environ_size, buf_size, true);
        debug.log(buffer.getUint32(environ_count, true), buffer.getUint32(environ_size, true));
        return 0;
      }, environ_get(environ, environ_buf) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        const orig_environ_buf = environ_buf;
        for (let i = 0; i < self2.env.length; i++) {
          buffer.setUint32(environ, environ_buf, true);
          environ += 4;
          const e = new TextEncoder().encode(self2.env[i]);
          buffer8.set(e, environ_buf);
          buffer.setUint8(environ_buf + e.length, 0);
          environ_buf += e.length + 1;
        }
        if (debug.enabled) {
          debug.log(new TextDecoder("utf-8").decode(buffer8.slice(orig_environ_buf, environ_buf)));
        }
        return 0;
      }, clock_res_get(id, res_ptr) {
        let resolutionValue;
        switch (id) {
          case CLOCKID_MONOTONIC: {
            resolutionValue = 5000n;
            break;
          }
          case CLOCKID_REALTIME: {
            resolutionValue = 1000000n;
            break;
          }
          default:
            return ERRNO_NOSYS;
        }
        const view = new DataView(self2.inst.exports.memory.buffer);
        view.setBigUint64(res_ptr, resolutionValue, true);
        return ERRNO_SUCCESS;
      }, clock_time_get(id, precision, time) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        if (id === CLOCKID_REALTIME) {
          buffer.setBigUint64(time, BigInt((/* @__PURE__ */ new Date()).getTime()) * 1000000n, true);
        } else if (id == CLOCKID_MONOTONIC) {
          let monotonic_time;
          try {
            monotonic_time = BigInt(Math.round(performance.now() * 1e6));
          } catch (e) {
            monotonic_time = 0n;
          }
          buffer.setBigUint64(time, monotonic_time, true);
        } else {
          buffer.setBigUint64(time, 0n, true);
        }
        return 0;
      }, fd_advise(fd, offset, len, advice) {
        if (self2.fds[fd] != void 0) {
          return ERRNO_SUCCESS;
        } else {
          return ERRNO_BADF;
        }
      }, fd_allocate(fd, offset, len) {
        if (self2.fds[fd] != void 0) {
          return self2.fds[fd].fd_allocate(offset, len);
        } else {
          return ERRNO_BADF;
        }
      }, fd_close(fd) {
        if (self2.fds[fd] != void 0) {
          const ret = self2.fds[fd].fd_close();
          self2.fds[fd] = void 0;
          return ret;
        } else {
          return ERRNO_BADF;
        }
      }, fd_datasync(fd) {
        if (self2.fds[fd] != void 0) {
          return self2.fds[fd].fd_sync();
        } else {
          return ERRNO_BADF;
        }
      }, fd_fdstat_get(fd, fdstat_ptr) {
        if (self2.fds[fd] != void 0) {
          const { ret, fdstat } = self2.fds[fd].fd_fdstat_get();
          if (fdstat != null) {
            fdstat.write_bytes(new DataView(self2.inst.exports.memory.buffer), fdstat_ptr);
          }
          return ret;
        } else {
          return ERRNO_BADF;
        }
      }, fd_fdstat_set_flags(fd, flags) {
        if (self2.fds[fd] != void 0) {
          return self2.fds[fd].fd_fdstat_set_flags(flags);
        } else {
          return ERRNO_BADF;
        }
      }, fd_fdstat_set_rights(fd, fs_rights_base, fs_rights_inheriting) {
        if (self2.fds[fd] != void 0) {
          return self2.fds[fd].fd_fdstat_set_rights(fs_rights_base, fs_rights_inheriting);
        } else {
          return ERRNO_BADF;
        }
      }, fd_filestat_get(fd, filestat_ptr) {
        if (self2.fds[fd] != void 0) {
          const { ret, filestat } = self2.fds[fd].fd_filestat_get();
          if (filestat != null) {
            filestat.write_bytes(new DataView(self2.inst.exports.memory.buffer), filestat_ptr);
          }
          return ret;
        } else {
          return ERRNO_BADF;
        }
      }, fd_filestat_set_size(fd, size) {
        if (self2.fds[fd] != void 0) {
          return self2.fds[fd].fd_filestat_set_size(size);
        } else {
          return ERRNO_BADF;
        }
      }, fd_filestat_set_times(fd, atim, mtim, fst_flags) {
        if (self2.fds[fd] != void 0) {
          return self2.fds[fd].fd_filestat_set_times(atim, mtim, fst_flags);
        } else {
          return ERRNO_BADF;
        }
      }, fd_pread(fd, iovs_ptr, iovs_len, offset, nread_ptr) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const iovecs = Iovec.read_bytes_array(buffer, iovs_ptr, iovs_len);
          let nread = 0;
          for (const iovec of iovecs) {
            const { ret, data } = self2.fds[fd].fd_pread(iovec.buf_len, offset);
            if (ret != ERRNO_SUCCESS) {
              buffer.setUint32(nread_ptr, nread, true);
              return ret;
            }
            buffer8.set(data, iovec.buf);
            nread += data.length;
            offset += BigInt(data.length);
            if (data.length != iovec.buf_len) {
              break;
            }
          }
          buffer.setUint32(nread_ptr, nread, true);
          return ERRNO_SUCCESS;
        } else {
          return ERRNO_BADF;
        }
      }, fd_prestat_get(fd, buf_ptr) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const { ret, prestat } = self2.fds[fd].fd_prestat_get();
          if (prestat != null) {
            prestat.write_bytes(buffer, buf_ptr);
          }
          return ret;
        } else {
          return ERRNO_BADF;
        }
      }, fd_prestat_dir_name(fd, path_ptr, path_len) {
        if (self2.fds[fd] != void 0) {
          const { ret, prestat } = self2.fds[fd].fd_prestat_get();
          if (prestat == null) {
            return ret;
          }
          const prestat_dir_name = prestat.inner.pr_name;
          const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
          buffer8.set(prestat_dir_name.slice(0, path_len), path_ptr);
          return prestat_dir_name.byteLength > path_len ? ERRNO_NAMETOOLONG : ERRNO_SUCCESS;
        } else {
          return ERRNO_BADF;
        }
      }, fd_pwrite(fd, iovs_ptr, iovs_len, offset, nwritten_ptr) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const iovecs = Ciovec.read_bytes_array(buffer, iovs_ptr, iovs_len);
          let nwritten = 0;
          for (const iovec of iovecs) {
            const data = buffer8.slice(iovec.buf, iovec.buf + iovec.buf_len);
            const { ret, nwritten: nwritten_part } = self2.fds[fd].fd_pwrite(data, offset);
            if (ret != ERRNO_SUCCESS) {
              buffer.setUint32(nwritten_ptr, nwritten, true);
              return ret;
            }
            nwritten += nwritten_part;
            offset += BigInt(nwritten_part);
            if (nwritten_part != data.byteLength) {
              break;
            }
          }
          buffer.setUint32(nwritten_ptr, nwritten, true);
          return ERRNO_SUCCESS;
        } else {
          return ERRNO_BADF;
        }
      }, fd_read(fd, iovs_ptr, iovs_len, nread_ptr) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const iovecs = Iovec.read_bytes_array(buffer, iovs_ptr, iovs_len);
          let nread = 0;
          for (const iovec of iovecs) {
            const { ret, data } = self2.fds[fd].fd_read(iovec.buf_len);
            if (ret != ERRNO_SUCCESS) {
              buffer.setUint32(nread_ptr, nread, true);
              return ret;
            }
            buffer8.set(data, iovec.buf);
            nread += data.length;
            if (data.length != iovec.buf_len) {
              break;
            }
          }
          buffer.setUint32(nread_ptr, nread, true);
          return ERRNO_SUCCESS;
        } else {
          return ERRNO_BADF;
        }
      }, fd_readdir(fd, buf, buf_len, cookie, bufused_ptr) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          let bufused = 0;
          while (true) {
            const { ret, dirent } = self2.fds[fd].fd_readdir_single(cookie);
            if (ret != 0) {
              buffer.setUint32(bufused_ptr, bufused, true);
              return ret;
            }
            if (dirent == null) {
              break;
            }
            if (buf_len - bufused < dirent.head_length()) {
              bufused = buf_len;
              break;
            }
            const head_bytes = new ArrayBuffer(dirent.head_length());
            dirent.write_head_bytes(new DataView(head_bytes), 0);
            buffer8.set(new Uint8Array(head_bytes).slice(0, Math.min(head_bytes.byteLength, buf_len - bufused)), buf);
            buf += dirent.head_length();
            bufused += dirent.head_length();
            if (buf_len - bufused < dirent.name_length()) {
              bufused = buf_len;
              break;
            }
            dirent.write_name_bytes(buffer8, buf, buf_len - bufused);
            buf += dirent.name_length();
            bufused += dirent.name_length();
            cookie = dirent.d_next;
          }
          buffer.setUint32(bufused_ptr, bufused, true);
          return 0;
        } else {
          return ERRNO_BADF;
        }
      }, fd_renumber(fd, to) {
        if (self2.fds[fd] != void 0 && self2.fds[to] != void 0) {
          const ret = self2.fds[to].fd_close();
          if (ret != 0) {
            return ret;
          }
          self2.fds[to] = self2.fds[fd];
          self2.fds[fd] = void 0;
          return 0;
        } else {
          return ERRNO_BADF;
        }
      }, fd_seek(fd, offset, whence, offset_out_ptr) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const { ret, offset: offset_out } = self2.fds[fd].fd_seek(offset, whence);
          buffer.setBigInt64(offset_out_ptr, offset_out, true);
          return ret;
        } else {
          return ERRNO_BADF;
        }
      }, fd_sync(fd) {
        if (self2.fds[fd] != void 0) {
          return self2.fds[fd].fd_sync();
        } else {
          return ERRNO_BADF;
        }
      }, fd_tell(fd, offset_ptr) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const { ret, offset } = self2.fds[fd].fd_tell();
          buffer.setBigUint64(offset_ptr, offset, true);
          return ret;
        } else {
          return ERRNO_BADF;
        }
      }, fd_write(fd, iovs_ptr, iovs_len, nwritten_ptr) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const iovecs = Ciovec.read_bytes_array(buffer, iovs_ptr, iovs_len);
          let nwritten = 0;
          for (const iovec of iovecs) {
            const data = buffer8.slice(iovec.buf, iovec.buf + iovec.buf_len);
            const { ret, nwritten: nwritten_part } = self2.fds[fd].fd_write(data);
            if (ret != ERRNO_SUCCESS) {
              buffer.setUint32(nwritten_ptr, nwritten, true);
              return ret;
            }
            nwritten += nwritten_part;
            if (nwritten_part != data.byteLength) {
              break;
            }
          }
          buffer.setUint32(nwritten_ptr, nwritten, true);
          return ERRNO_SUCCESS;
        } else {
          return ERRNO_BADF;
        }
      }, path_create_directory(fd, path_ptr, path_len) {
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const path = new TextDecoder("utf-8").decode(buffer8.slice(path_ptr, path_ptr + path_len));
          return self2.fds[fd].path_create_directory(path);
        } else {
          return ERRNO_BADF;
        }
      }, path_filestat_get(fd, flags, path_ptr, path_len, filestat_ptr) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const path = new TextDecoder("utf-8").decode(buffer8.slice(path_ptr, path_ptr + path_len));
          const { ret, filestat } = self2.fds[fd].path_filestat_get(flags, path);
          if (filestat != null) {
            filestat.write_bytes(buffer, filestat_ptr);
          }
          return ret;
        } else {
          return ERRNO_BADF;
        }
      }, path_filestat_set_times(fd, flags, path_ptr, path_len, atim, mtim, fst_flags) {
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const path = new TextDecoder("utf-8").decode(buffer8.slice(path_ptr, path_ptr + path_len));
          return self2.fds[fd].path_filestat_set_times(flags, path, atim, mtim, fst_flags);
        } else {
          return ERRNO_BADF;
        }
      }, path_link(old_fd, old_flags, old_path_ptr, old_path_len, new_fd, new_path_ptr, new_path_len) {
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[old_fd] != void 0 && self2.fds[new_fd] != void 0) {
          const old_path = new TextDecoder("utf-8").decode(buffer8.slice(old_path_ptr, old_path_ptr + old_path_len));
          const new_path = new TextDecoder("utf-8").decode(buffer8.slice(new_path_ptr, new_path_ptr + new_path_len));
          const { ret, inode_obj } = self2.fds[old_fd].path_lookup(old_path, old_flags);
          if (inode_obj == null) {
            return ret;
          }
          return self2.fds[new_fd].path_link(new_path, inode_obj, false);
        } else {
          return ERRNO_BADF;
        }
      }, path_open(fd, dirflags, path_ptr, path_len, oflags, fs_rights_base, fs_rights_inheriting, fd_flags, opened_fd_ptr) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const path = new TextDecoder("utf-8").decode(buffer8.slice(path_ptr, path_ptr + path_len));
          debug.log(path);
          const { ret, fd_obj } = self2.fds[fd].path_open(dirflags, path, oflags, fs_rights_base, fs_rights_inheriting, fd_flags);
          if (ret != 0) {
            return ret;
          }
          self2.fds.push(fd_obj);
          const opened_fd = self2.fds.length - 1;
          buffer.setUint32(opened_fd_ptr, opened_fd, true);
          return 0;
        } else {
          return ERRNO_BADF;
        }
      }, path_readlink(fd, path_ptr, path_len, buf_ptr, buf_len, nread_ptr) {
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const path = new TextDecoder("utf-8").decode(buffer8.slice(path_ptr, path_ptr + path_len));
          debug.log(path);
          const { ret, data } = self2.fds[fd].path_readlink(path);
          if (data != null) {
            const data_buf = new TextEncoder().encode(data);
            if (data_buf.length > buf_len) {
              buffer.setUint32(nread_ptr, 0, true);
              return ERRNO_BADF;
            }
            buffer8.set(data_buf, buf_ptr);
            buffer.setUint32(nread_ptr, data_buf.length, true);
          }
          return ret;
        } else {
          return ERRNO_BADF;
        }
      }, path_remove_directory(fd, path_ptr, path_len) {
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const path = new TextDecoder("utf-8").decode(buffer8.slice(path_ptr, path_ptr + path_len));
          return self2.fds[fd].path_remove_directory(path);
        } else {
          return ERRNO_BADF;
        }
      }, path_rename(fd, old_path_ptr, old_path_len, new_fd, new_path_ptr, new_path_len) {
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0 && self2.fds[new_fd] != void 0) {
          const old_path = new TextDecoder("utf-8").decode(buffer8.slice(old_path_ptr, old_path_ptr + old_path_len));
          const new_path = new TextDecoder("utf-8").decode(buffer8.slice(new_path_ptr, new_path_ptr + new_path_len));
          let { ret, inode_obj } = self2.fds[fd].path_unlink(old_path);
          if (inode_obj == null) {
            return ret;
          }
          ret = self2.fds[new_fd].path_link(new_path, inode_obj, true);
          if (ret != ERRNO_SUCCESS) {
            if (self2.fds[fd].path_link(old_path, inode_obj, true) != ERRNO_SUCCESS) {
              throw "path_link should always return success when relinking an inode back to the original place";
            }
          }
          return ret;
        } else {
          return ERRNO_BADF;
        }
      }, path_symlink(old_path_ptr, old_path_len, fd, new_path_ptr, new_path_len) {
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const old_path = new TextDecoder("utf-8").decode(buffer8.slice(old_path_ptr, old_path_ptr + old_path_len));
          const new_path = new TextDecoder("utf-8").decode(buffer8.slice(new_path_ptr, new_path_ptr + new_path_len));
          return ERRNO_NOTSUP;
        } else {
          return ERRNO_BADF;
        }
      }, path_unlink_file(fd, path_ptr, path_len) {
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer);
        if (self2.fds[fd] != void 0) {
          const path = new TextDecoder("utf-8").decode(buffer8.slice(path_ptr, path_ptr + path_len));
          return self2.fds[fd].path_unlink_file(path);
        } else {
          return ERRNO_BADF;
        }
      }, poll_oneoff(in_ptr, out_ptr, nsubscriptions) {
        if (nsubscriptions === 0) {
          return ERRNO_INVAL;
        }
        if (nsubscriptions > 1) {
          debug.log("poll_oneoff: only a single subscription is supported");
          return ERRNO_NOTSUP;
        }
        const buffer = new DataView(self2.inst.exports.memory.buffer);
        const s = Subscription.read_bytes(buffer, in_ptr);
        const eventtype = s.eventtype;
        const clockid = s.clockid;
        const timeout = s.timeout;
        if (eventtype !== EVENTTYPE_CLOCK) {
          debug.log("poll_oneoff: only clock subscriptions are supported");
          return ERRNO_NOTSUP;
        }
        let getNow = void 0;
        if (clockid === CLOCKID_MONOTONIC) {
          getNow = () => BigInt(Math.round(performance.now() * 1e6));
        } else if (clockid === CLOCKID_REALTIME) {
          getNow = () => BigInt((/* @__PURE__ */ new Date()).getTime()) * 1000000n;
        } else {
          return ERRNO_INVAL;
        }
        const endTime = (s.flags & SUBCLOCKFLAGS_SUBSCRIPTION_CLOCK_ABSTIME) !== 0 ? timeout : getNow() + timeout;
        while (endTime > getNow()) {
        }
        const event = new Event(s.userdata, ERRNO_SUCCESS, eventtype);
        event.write_bytes(buffer, out_ptr);
        return ERRNO_SUCCESS;
      }, proc_exit(exit_code) {
        throw new WASIProcExit(exit_code);
      }, proc_raise(sig) {
        throw "raised signal " + sig;
      }, sched_yield() {
      }, random_get(buf, buf_len) {
        const buffer8 = new Uint8Array(self2.inst.exports.memory.buffer).subarray(buf, buf + buf_len);
        if ("crypto" in globalThis && (typeof SharedArrayBuffer === "undefined" || !(self2.inst.exports.memory.buffer instanceof SharedArrayBuffer))) {
          for (let i = 0; i < buf_len; i += 65536) {
            crypto.getRandomValues(buffer8.subarray(i, i + 65536));
          }
        } else {
          for (let i = 0; i < buf_len; i++) {
            buffer8[i] = Math.random() * 256 | 0;
          }
        }
      }, sock_recv(fd, ri_data, ri_flags) {
        throw "sockets not supported";
      }, sock_send(fd, si_data, si_flags) {
        throw "sockets not supported";
      }, sock_shutdown(fd, how) {
        throw "sockets not supported";
      }, sock_accept(fd, flags) {
        throw "sockets not supported";
      } };
    }
  };

  // mobile/shared/toolchain/wasi/fd.js
  var Fd = class {
    fd_allocate(offset, len) {
      return ERRNO_NOTSUP;
    }
    fd_close() {
      return 0;
    }
    fd_fdstat_get() {
      return { ret: ERRNO_NOTSUP, fdstat: null };
    }
    fd_fdstat_set_flags(flags) {
      return ERRNO_NOTSUP;
    }
    fd_fdstat_set_rights(fs_rights_base, fs_rights_inheriting) {
      return ERRNO_NOTSUP;
    }
    fd_filestat_get() {
      return { ret: ERRNO_NOTSUP, filestat: null };
    }
    fd_filestat_set_size(size) {
      return ERRNO_NOTSUP;
    }
    fd_filestat_set_times(atim, mtim, fst_flags) {
      return ERRNO_NOTSUP;
    }
    fd_pread(size, offset) {
      return { ret: ERRNO_NOTSUP, data: new Uint8Array() };
    }
    fd_prestat_get() {
      return { ret: ERRNO_NOTSUP, prestat: null };
    }
    fd_pwrite(data, offset) {
      return { ret: ERRNO_NOTSUP, nwritten: 0 };
    }
    fd_read(size) {
      return { ret: ERRNO_NOTSUP, data: new Uint8Array() };
    }
    fd_readdir_single(cookie) {
      return { ret: ERRNO_NOTSUP, dirent: null };
    }
    fd_seek(offset, whence) {
      return { ret: ERRNO_NOTSUP, offset: 0n };
    }
    fd_sync() {
      return 0;
    }
    fd_tell() {
      return { ret: ERRNO_NOTSUP, offset: 0n };
    }
    fd_write(data) {
      return { ret: ERRNO_NOTSUP, nwritten: 0 };
    }
    path_create_directory(path) {
      return ERRNO_NOTSUP;
    }
    path_filestat_get(flags, path) {
      return { ret: ERRNO_NOTSUP, filestat: null };
    }
    path_filestat_set_times(flags, path, atim, mtim, fst_flags) {
      return ERRNO_NOTSUP;
    }
    path_link(path, inode, allow_dir) {
      return ERRNO_NOTSUP;
    }
    path_unlink(path) {
      return { ret: ERRNO_NOTSUP, inode_obj: null };
    }
    path_lookup(path, dirflags) {
      return { ret: ERRNO_NOTSUP, inode_obj: null };
    }
    path_open(dirflags, path, oflags, fs_rights_base, fs_rights_inheriting, fd_flags) {
      return { ret: ERRNO_NOTDIR, fd_obj: null };
    }
    path_readlink(path) {
      return { ret: ERRNO_NOTSUP, data: null };
    }
    path_remove_directory(path) {
      return ERRNO_NOTSUP;
    }
    path_rename(old_path, new_fd, new_path) {
      return ERRNO_NOTSUP;
    }
    path_unlink_file(path) {
      return ERRNO_NOTSUP;
    }
  };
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

  // mobile/shared/toolchain/wasi/fs_mem.js
  var OpenFile = class extends Fd {
    fd_allocate(offset, len) {
      if (this.file.size > offset + len) {
      } else {
        const new_data = new Uint8Array(Number(offset + len));
        new_data.set(this.file.data, 0);
        this.file.data = new_data;
      }
      return ERRNO_SUCCESS;
    }
    fd_fdstat_get() {
      return { ret: 0, fdstat: new Fdstat(FILETYPE_REGULAR_FILE, 0) };
    }
    fd_filestat_set_size(size) {
      if (this.file.size > size) {
        this.file.data = new Uint8Array(this.file.data.buffer.slice(0, Number(size)));
      } else {
        const new_data = new Uint8Array(Number(size));
        new_data.set(this.file.data, 0);
        this.file.data = new_data;
      }
      return ERRNO_SUCCESS;
    }
    fd_read(size) {
      const slice = this.file.data.slice(Number(this.file_pos), Number(this.file_pos + BigInt(size)));
      this.file_pos += BigInt(slice.length);
      return { ret: 0, data: slice };
    }
    fd_pread(size, offset) {
      const slice = this.file.data.slice(Number(offset), Number(offset + BigInt(size)));
      return { ret: 0, data: slice };
    }
    fd_seek(offset, whence) {
      let calculated_offset;
      switch (whence) {
        case WHENCE_SET:
          calculated_offset = offset;
          break;
        case WHENCE_CUR:
          calculated_offset = this.file_pos + offset;
          break;
        case WHENCE_END:
          calculated_offset = BigInt(this.file.data.byteLength) + offset;
          break;
        default:
          return { ret: ERRNO_INVAL, offset: 0n };
      }
      if (calculated_offset < 0) {
        return { ret: ERRNO_INVAL, offset: 0n };
      }
      this.file_pos = calculated_offset;
      return { ret: 0, offset: this.file_pos };
    }
    fd_tell() {
      return { ret: 0, offset: this.file_pos };
    }
    fd_write(data) {
      if (this.file.readonly) return { ret: ERRNO_BADF, nwritten: 0 };
      if (this.file_pos + BigInt(data.byteLength) > this.file.size) {
        const old = this.file.data;
        this.file.data = new Uint8Array(Number(this.file_pos + BigInt(data.byteLength)));
        this.file.data.set(old);
      }
      this.file.data.set(data, Number(this.file_pos));
      this.file_pos += BigInt(data.byteLength);
      return { ret: 0, nwritten: data.byteLength };
    }
    fd_pwrite(data, offset) {
      if (this.file.readonly) return { ret: ERRNO_BADF, nwritten: 0 };
      if (offset + BigInt(data.byteLength) > this.file.size) {
        const old = this.file.data;
        this.file.data = new Uint8Array(Number(offset + BigInt(data.byteLength)));
        this.file.data.set(old);
      }
      this.file.data.set(data, Number(offset));
      return { ret: 0, nwritten: data.byteLength };
    }
    fd_filestat_get() {
      return { ret: 0, filestat: this.file.stat() };
    }
    constructor(file) {
      super();
      this.file_pos = 0n;
      this.file = file;
    }
  };
  var OpenDirectory = class extends Fd {
    fd_seek(offset, whence) {
      return { ret: ERRNO_BADF, offset: 0n };
    }
    fd_tell() {
      return { ret: ERRNO_BADF, offset: 0n };
    }
    fd_allocate(offset, len) {
      return ERRNO_BADF;
    }
    fd_fdstat_get() {
      return { ret: 0, fdstat: new Fdstat(FILETYPE_DIRECTORY, 0) };
    }
    fd_readdir_single(cookie) {
      if (debug.enabled) {
        debug.log("readdir_single", cookie);
        debug.log(cookie, this.dir.contents.keys());
      }
      if (cookie == 0n) {
        return { ret: ERRNO_SUCCESS, dirent: new Dirent(1n, this.dir.ino, ".", FILETYPE_DIRECTORY) };
      } else if (cookie == 1n) {
        return { ret: ERRNO_SUCCESS, dirent: new Dirent(2n, this.dir.parent_ino(), "..", FILETYPE_DIRECTORY) };
      }
      if (cookie >= BigInt(this.dir.contents.size) + 2n) {
        return { ret: 0, dirent: null };
      }
      const [name, entry] = Array.from(this.dir.contents.entries())[Number(cookie - 2n)];
      return { ret: 0, dirent: new Dirent(cookie + 1n, entry.ino, name, entry.stat().filetype) };
    }
    path_filestat_get(flags, path_str) {
      const { ret: path_err, path } = Path.from(path_str);
      if (path == null) {
        return { ret: path_err, filestat: null };
      }
      const { ret, entry } = this.dir.get_entry_for_path(path);
      if (entry == null) {
        return { ret, filestat: null };
      }
      return { ret: 0, filestat: entry.stat() };
    }
    path_lookup(path_str, dirflags) {
      const { ret: path_ret, path } = Path.from(path_str);
      if (path == null) {
        return { ret: path_ret, inode_obj: null };
      }
      const { ret, entry } = this.dir.get_entry_for_path(path);
      if (entry == null) {
        return { ret, inode_obj: null };
      }
      return { ret: ERRNO_SUCCESS, inode_obj: entry };
    }
    path_open(dirflags, path_str, oflags, fs_rights_base, fs_rights_inheriting, fd_flags) {
      const { ret: path_ret, path } = Path.from(path_str);
      if (path == null) {
        return { ret: path_ret, fd_obj: null };
      }
      let { ret, entry } = this.dir.get_entry_for_path(path);
      if (entry == null) {
        if (ret != ERRNO_NOENT) {
          return { ret, fd_obj: null };
        }
        if ((oflags & OFLAGS_CREAT) == OFLAGS_CREAT) {
          const { ret: ret2, entry: new_entry } = this.dir.create_entry_for_path(path_str, (oflags & OFLAGS_DIRECTORY) == OFLAGS_DIRECTORY);
          if (new_entry == null) {
            return { ret: ret2, fd_obj: null };
          }
          entry = new_entry;
        } else {
          return { ret: ERRNO_NOENT, fd_obj: null };
        }
      } else if ((oflags & OFLAGS_EXCL) == OFLAGS_EXCL) {
        return { ret: ERRNO_EXIST, fd_obj: null };
      }
      if ((oflags & OFLAGS_DIRECTORY) == OFLAGS_DIRECTORY && entry.stat().filetype !== FILETYPE_DIRECTORY) {
        return { ret: ERRNO_NOTDIR, fd_obj: null };
      }
      return entry.path_open(oflags, fs_rights_base, fd_flags);
    }
    path_create_directory(path) {
      return this.path_open(0, path, OFLAGS_CREAT | OFLAGS_DIRECTORY, 0n, 0n, 0).ret;
    }
    path_link(path_str, inode, allow_dir) {
      const { ret: path_ret, path } = Path.from(path_str);
      if (path == null) {
        return path_ret;
      }
      if (path.is_dir) {
        return ERRNO_NOENT;
      }
      const { ret: parent_ret, parent_entry, filename, entry } = this.dir.get_parent_dir_and_entry_for_path(path, true);
      if (parent_entry == null || filename == null) {
        return parent_ret;
      }
      if (entry != null) {
        const source_is_dir = inode.stat().filetype == FILETYPE_DIRECTORY;
        const target_is_dir = entry.stat().filetype == FILETYPE_DIRECTORY;
        if (source_is_dir && target_is_dir) {
          if (allow_dir && entry instanceof Directory) {
            if (entry.contents.size == 0) {
            } else {
              return ERRNO_NOTEMPTY;
            }
          } else {
            return ERRNO_EXIST;
          }
        } else if (source_is_dir && !target_is_dir) {
          return ERRNO_NOTDIR;
        } else if (!source_is_dir && target_is_dir) {
          return ERRNO_ISDIR;
        } else if (inode.stat().filetype == FILETYPE_REGULAR_FILE && entry.stat().filetype == FILETYPE_REGULAR_FILE) {
        } else {
          return ERRNO_EXIST;
        }
      }
      if (!allow_dir && inode.stat().filetype == FILETYPE_DIRECTORY) {
        return ERRNO_PERM;
      }
      parent_entry.contents.set(filename, inode);
      return ERRNO_SUCCESS;
    }
    path_unlink(path_str) {
      const { ret: path_ret, path } = Path.from(path_str);
      if (path == null) {
        return { ret: path_ret, inode_obj: null };
      }
      const { ret: parent_ret, parent_entry, filename, entry } = this.dir.get_parent_dir_and_entry_for_path(path, true);
      if (parent_entry == null || filename == null) {
        return { ret: parent_ret, inode_obj: null };
      }
      if (entry == null) {
        return { ret: ERRNO_NOENT, inode_obj: null };
      }
      parent_entry.contents.delete(filename);
      return { ret: ERRNO_SUCCESS, inode_obj: entry };
    }
    path_unlink_file(path_str) {
      const { ret: path_ret, path } = Path.from(path_str);
      if (path == null) {
        return path_ret;
      }
      const { ret: parent_ret, parent_entry, filename, entry } = this.dir.get_parent_dir_and_entry_for_path(path, false);
      if (parent_entry == null || filename == null || entry == null) {
        return parent_ret;
      }
      if (entry.stat().filetype === FILETYPE_DIRECTORY) {
        return ERRNO_ISDIR;
      }
      parent_entry.contents.delete(filename);
      return ERRNO_SUCCESS;
    }
    path_remove_directory(path_str) {
      const { ret: path_ret, path } = Path.from(path_str);
      if (path == null) {
        return path_ret;
      }
      const { ret: parent_ret, parent_entry, filename, entry } = this.dir.get_parent_dir_and_entry_for_path(path, false);
      if (parent_entry == null || filename == null || entry == null) {
        return parent_ret;
      }
      if (!(entry instanceof Directory) || entry.stat().filetype !== FILETYPE_DIRECTORY) {
        return ERRNO_NOTDIR;
      }
      if (entry.contents.size !== 0) {
        return ERRNO_NOTEMPTY;
      }
      if (!parent_entry.contents.delete(filename)) {
        return ERRNO_NOENT;
      }
      return ERRNO_SUCCESS;
    }
    fd_filestat_get() {
      return { ret: 0, filestat: this.dir.stat() };
    }
    fd_filestat_set_size(size) {
      return ERRNO_BADF;
    }
    fd_read(size) {
      return { ret: ERRNO_BADF, data: new Uint8Array() };
    }
    fd_pread(size, offset) {
      return { ret: ERRNO_BADF, data: new Uint8Array() };
    }
    fd_write(data) {
      return { ret: ERRNO_BADF, nwritten: 0 };
    }
    fd_pwrite(data, offset) {
      return { ret: ERRNO_BADF, nwritten: 0 };
    }
    constructor(dir) {
      super();
      this.dir = dir;
    }
  };
  var PreopenDirectory = class extends OpenDirectory {
    fd_prestat_get() {
      return { ret: 0, prestat: Prestat.dir(this.prestat_name) };
    }
    constructor(name, contents) {
      super(new Directory(contents));
      this.prestat_name = name;
    }
  };
  var File = class extends Inode {
    path_open(oflags, fs_rights_base, fd_flags) {
      if (this.readonly && (fs_rights_base & BigInt(RIGHTS_FD_WRITE)) == BigInt(RIGHTS_FD_WRITE)) {
        return { ret: ERRNO_PERM, fd_obj: null };
      }
      if ((oflags & OFLAGS_TRUNC) == OFLAGS_TRUNC) {
        if (this.readonly) return { ret: ERRNO_PERM, fd_obj: null };
        this.data = new Uint8Array([]);
      }
      const file = new OpenFile(this);
      if (fd_flags & FDFLAGS_APPEND) file.fd_seek(0n, WHENCE_END);
      return { ret: ERRNO_SUCCESS, fd_obj: file };
    }
    get size() {
      return BigInt(this.data.byteLength);
    }
    stat() {
      return new Filestat(this.ino, FILETYPE_REGULAR_FILE, this.size);
    }
    constructor(data, options) {
      super();
      this.data = new Uint8Array(data);
      this.readonly = !!options?.readonly;
    }
  };
  var Path = class Path2 {
    static from(path) {
      const self2 = new Path2();
      self2.is_dir = path.endsWith("/");
      if (path.startsWith("/")) {
        return { ret: ERRNO_NOTCAPABLE, path: null };
      }
      if (path.includes("\0")) {
        return { ret: ERRNO_INVAL, path: null };
      }
      for (const component of path.split("/")) {
        if (component === "" || component === ".") {
          continue;
        }
        if (component === "..") {
          if (self2.parts.pop() == void 0) {
            return { ret: ERRNO_NOTCAPABLE, path: null };
          }
          continue;
        }
        self2.parts.push(component);
      }
      return { ret: ERRNO_SUCCESS, path: self2 };
    }
    to_path_string() {
      let s = this.parts.join("/");
      if (this.is_dir) {
        s += "/";
      }
      return s;
    }
    constructor() {
      this.parts = [];
      this.is_dir = false;
    }
  };
  var Directory = class _Directory extends Inode {
    parent_ino() {
      if (this.parent == null) {
        return Inode.root_ino();
      }
      return this.parent.ino;
    }
    path_open(oflags, fs_rights_base, fd_flags) {
      return { ret: ERRNO_SUCCESS, fd_obj: new OpenDirectory(this) };
    }
    stat() {
      return new Filestat(this.ino, FILETYPE_DIRECTORY, 0n);
    }
    get_entry_for_path(path) {
      let entry = this;
      for (const component of path.parts) {
        if (!(entry instanceof _Directory)) {
          return { ret: ERRNO_NOTDIR, entry: null };
        }
        const child = entry.contents.get(component);
        if (child !== void 0) {
          entry = child;
        } else {
          debug.log(component);
          return { ret: ERRNO_NOENT, entry: null };
        }
      }
      if (path.is_dir) {
        if (entry.stat().filetype != FILETYPE_DIRECTORY) {
          return { ret: ERRNO_NOTDIR, entry: null };
        }
      }
      return { ret: ERRNO_SUCCESS, entry };
    }
    get_parent_dir_and_entry_for_path(path, allow_undefined) {
      const filename = path.parts.pop();
      if (filename === void 0) {
        return { ret: ERRNO_INVAL, parent_entry: null, filename: null, entry: null };
      }
      const { ret: entry_ret, entry: parent_entry } = this.get_entry_for_path(path);
      if (parent_entry == null) {
        return { ret: entry_ret, parent_entry: null, filename: null, entry: null };
      }
      if (!(parent_entry instanceof _Directory)) {
        return { ret: ERRNO_NOTDIR, parent_entry: null, filename: null, entry: null };
      }
      const entry = parent_entry.contents.get(filename);
      if (entry === void 0) {
        if (!allow_undefined) {
          return { ret: ERRNO_NOENT, parent_entry: null, filename: null, entry: null };
        } else {
          return { ret: ERRNO_SUCCESS, parent_entry, filename, entry: null };
        }
      }
      if (path.is_dir) {
        if (entry.stat().filetype != FILETYPE_DIRECTORY) {
          return { ret: ERRNO_NOTDIR, parent_entry: null, filename: null, entry: null };
        }
      }
      return { ret: ERRNO_SUCCESS, parent_entry, filename, entry };
    }
    create_entry_for_path(path_str, is_dir) {
      const { ret: path_ret, path } = Path.from(path_str);
      if (path == null) {
        return { ret: path_ret, entry: null };
      }
      let { ret: parent_ret, parent_entry, filename, entry } = this.get_parent_dir_and_entry_for_path(path, true);
      if (parent_entry == null || filename == null) {
        return { ret: parent_ret, entry: null };
      }
      if (entry != null) {
        return { ret: ERRNO_EXIST, entry: null };
      }
      debug.log("create", path);
      let new_child;
      if (!is_dir) {
        new_child = new File(new ArrayBuffer(0));
      } else {
        new_child = new _Directory(/* @__PURE__ */ new Map());
      }
      parent_entry.contents.set(filename, new_child);
      entry = new_child;
      return { ret: ERRNO_SUCCESS, entry };
    }
    constructor(contents) {
      super();
      this.parent = null;
      if (contents instanceof Array) {
        this.contents = new Map(contents);
      } else {
        this.contents = contents;
      }
      for (const entry of this.contents.values()) {
        if (entry instanceof _Directory) {
          entry.parent = this;
        }
      }
    }
  };
  var ConsoleStdout = class _ConsoleStdout extends Fd {
    fd_filestat_get() {
      const filestat = new Filestat(this.ino, FILETYPE_CHARACTER_DEVICE, BigInt(0));
      return { ret: 0, filestat };
    }
    fd_fdstat_get() {
      const fdstat = new Fdstat(FILETYPE_CHARACTER_DEVICE, 0);
      fdstat.fs_rights_base = BigInt(RIGHTS_FD_WRITE);
      return { ret: 0, fdstat };
    }
    fd_write(data) {
      this.write(data);
      return { ret: 0, nwritten: data.byteLength };
    }
    static lineBuffered(write) {
      const dec = new TextDecoder("utf-8", { fatal: false });
      let line_buf = "";
      return new _ConsoleStdout((buffer) => {
        line_buf += dec.decode(buffer, { stream: true });
        const lines = line_buf.split("\n");
        for (const [i, line] of lines.entries()) {
          if (i < lines.length - 1) {
            write(line);
          } else {
            line_buf = line;
          }
        }
      });
    }
    constructor(write) {
      super();
      this.ino = Inode.issue_ino();
      this.write = write;
    }
  };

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
  function elfToImage(elf) {
    if (elf.length < 52 || word(elf, 0) !== 1179403647 || elf[4] !== 1 || elf[5] !== 1) throw new Error("Expected little-endian ELF32");
    const v = new DataView(elf.buffer, elf.byteOffset, elf.byteLength);
    if (v.getUint16(16, true) !== 2 || v.getUint16(18, true) !== 243 || (word(elf, 36) & 15) !== 0) throw new Error("Expected an executable for RV32IM with soft-float ABI");
    const start = word(elf, 28), stride = v.getUint16(42, true), count = v.getUint16(44, true);
    if (stride < 32 || start + stride * count > elf.length) throw new Error("Invalid ELF program headers");
    const segments = [];
    let end = BASE;
    for (let i = 0; i < count; i++) {
      const p = start + i * stride;
      if (word(elf, p) !== 1 || !word(elf, p + 16)) continue;
      const offset = word(elf, p + 4), address = word(elf, p + 12), size = word(elf, p + 16);
      if (offset + size > elf.length || address < BASE || size > LIMIT - address || address >= LIMIT) throw new Error("ELF segment exceeds application flash");
      segments.push({ offset, address, size });
      end = Math.max(end, address + size);
    }
    const image = new Uint8Array(end - BASE);
    image.fill(255);
    for (const { offset, address, size } of segments) image.set(elf.subarray(offset, offset + size), address - BASE);
    return seal(image);
  }
  async function sha256(bytes) {
    return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256", bytes)), (x) => x.toString(16).padStart(2, "0")).join("");
  }
  function base64(bytes) {
    let value = "";
    for (let i = 0; i < bytes.length; i += 8192) value += String.fromCharCode(...bytes.subarray(i, i + 8192));
    return btoa(value);
  }
  var LocalCompiler = class {
    constructor(module, bundle, builtins) {
      this.module = module;
      this.bundle = bundle;
      this.builtins = builtins;
    }
    async build(source, profile, progress = () => {
    }) {
      if (typeof source !== "string" || !encoder.encode(source).length || encoder.encode(source).length > 49152) throw new Error("Sketch must contain 1\u201349152 bytes");
      if (!["reference-3v3", "firefly"].includes(profile)) throw new Error("Unknown board profile");
      const root = /* @__PURE__ */ new Map();
      const put = (path, data) => {
        const parts = path.split("/").filter(Boolean);
        let dir = root;
        for (const p of parts.slice(0, -1)) {
          if (!dir.has(p)) dir.set(p, new Directory(/* @__PURE__ */ new Map()));
          dir = dir.get(p).contents;
        }
        const file = new File(typeof data === "string" ? encoder.encode(data) : data);
        dir.set(parts.at(-1), file);
        return file;
      };
      for (const [path, text] of Object.entries(this.bundle.files)) put(path, text);
      put("/project/Sketch.cpp", source);
      put("/lib/builtins.a", this.builtins);
      put("/build/.keep", "");
      const log = [];
      let memory = 0;
      const run = async (args, label) => {
        progress(label);
        let output = "";
        const write = (line) => {
          if (output.length < 16e3) output += line + "\n";
        };
        const wasi = new WASI(args, ["PWD=/", "SOURCE_DATE_EPOCH=0"], [
          new OpenFile(new File([])),
          ConsoleStdout.lineBuffered(write),
          ConsoleStdout.lineBuffered(write),
          new PreopenDirectory("/", root)
        ], { debug: false });
        const instance = await WebAssembly.instantiate(this.module, { wasi_snapshot_preview1: wasi.wasiImport });
        let code;
        try {
          code = wasi.start(instance);
        } catch (error) {
          code = 1;
          if (!output) output = error.message || String(error);
        }
        memory = Math.max(memory, instance.exports.memory.buffer.byteLength);
        log.push(label + (output ? "\n" + output : ""));
        return code === 0;
      };
      const flags = [
        "--target=riscv32-unknown-elf",
        "-march=rv32im",
        "-mabi=ilp32",
        "-Os",
        "-ffreestanding",
        "-fno-exceptions",
        "-fno-rtti",
        "-fno-threadsafe-statics",
        "-fno-use-cxa-atexit",
        "-fno-pic",
        "-ffunction-sections",
        "-fdata-sections",
        "-msmall-data-limit=0",
        "-mno-relax",
        "-std=c++14",
        "-Wall",
        "-Wextra",
        "-nostdinc",
        "-isystem",
        "/usr/include",
        "-I/project"
      ];
      for (const [name, label] of [["Sketch", "Compiling sketch locally"], ["entry", "Compiling SDK entry points"]]) {
        if (!await run(["clang", ...flags, "-c", `/project/${name}.cpp`, "-o", `/build/${name}.o`], label)) return { ok: false, log: log.join("\n") };
      }
      if (!await run(["ld.lld", "-m", "elf32lriscv", "--gc-sections", "-T", "/project/app.ld", "/build/entry.o", "/build/Sketch.o", "/lib/builtins.a", "-o", "/build/Sketch.elf"], "Linking RISC-V application locally")) return { ok: false, log: log.join("\n") };
      const elf = root.get("build").contents.get("Sketch.elf")?.data;
      if (!elf?.length) return { ok: false, log: "Linker did not produce an executable" };
      const image = elfToImage(elf), uf2 = toUF2(image);
      return {
        ok: true,
        profile,
        sourceSha256: await sha256(encoder.encode(source)),
        sha256: await sha256(uf2),
        bytes: uf2.length,
        applicationBytes: image.length,
        blocks: uf2.length / 512,
        uf2: base64(uf2),
        compiler: "Clang 22.1.0 \xB7 WebAssembly \xB7 RV32IM",
        peakLinearMemory: memory,
        log: log.join("\n") + `
Built on this device \xB7 ${image.length} / 38656 flash bytes`,
        elf,
        image
      };
    }
  };

  // mobile/toolchain/worker-entry.mjs
  var compiler;
  async function load() {
    const manifest = await (await fetch("toolchain/manifest.json")).json();
    const read = async (name) => {
      const response = await fetch("toolchain/" + name);
      if (!response.ok) throw new Error("Bundled compiler asset missing: " + name);
      const data = new Uint8Array(await response.arrayBuffer());
      if (await sha256(data) !== manifest.assets[name].sha256) throw new Error("Bundled compiler integrity check failed: " + name);
      return data;
    };
    postMessage({ progress: "Loading the bundled Wasm compiler" });
    const [wasm, bundle, builtins] = await Promise.all([read("clang.wasm"), read("sdk.json"), read("builtins.a")]);
    compiler = new LocalCompiler(await WebAssembly.compile(wasm), JSON.parse(new TextDecoder().decode(bundle)), builtins);
  }
  self.onmessage = async ({ data }) => {
    const { id, source, profile } = data;
    try {
      if (!compiler) await load();
      const result = await compiler.build(source, profile, (message) => postMessage({ id, progress: message }));
      delete result.elf;
      delete result.image;
      postMessage({ id, result });
    } catch (error) {
      postMessage({ id, error: error.message || String(error) });
    }
  };
})();
