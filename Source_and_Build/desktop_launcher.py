#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
==============================================================================
Seestar AstroLab by CosmoBehemothych – Native Desktop Runner (v1.6.2)
==============================================================================
"""

import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import stat
import ctypes
import urllib.parse

try:
    from backend.credentials import CredentialStore
except ImportError:
    from credentials import CredentialStore

# [КРИТИЧЕСКИЙ ФИКС] Скрываем консольное окно, так как PyInstaller собирает в режиме --console
if sys.platform == "win32":
    try:
        ctypes.windll.user32.ShowWindow(ctypes.windll.kernel32.GetConsoleWindow(), 0)
    except Exception:
        pass

# [ASSETS] Оригинальный фото-баннер installer_header_fullwidth.bmp и иконка Seestar_AstroLab.ico находятся в Source_and_Build/assets/

# Подключение единого серверного ядра бизнес-логики PhotometryBackendEngine
try:
    from backend.astrolab_backend_core import PhotometryBackendEngine, AavsoNativeAndStorageService, get_program_converted_storage_dir, start_background_rpc_server, get_rpc_auth_token, AstroLabDiagnosticLogger, atomic_write_json, atomic_write_text
except ImportError:
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from backend.astrolab_backend_core import PhotometryBackendEngine, AavsoNativeAndStorageService, get_program_converted_storage_dir, start_background_rpc_server, get_rpc_auth_token, AstroLabDiagnosticLogger, atomic_write_json, atomic_write_text
    except ImportError:
        PhotometryBackendEngine = None
        AavsoNativeAndStorageService = None
        get_program_converted_storage_dir = None
        start_background_rpc_server = None
        get_rpc_auth_token = None
        AstroLabDiagnosticLogger = None


APP_VERSION = "1.6.2"
APP_TITLE = "Seestar AstroLab AAVSO by CosmoBehemothych – Фотометрия и Радар целей (v1.6.2)"
APP_USER_MODEL_ID = "CosmoBehemothych.SeestarAstroLab.Desktop.1.0"


if sys.platform == "win32":
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_USER_MODEL_ID)
    except Exception:
        pass


def get_base_dir():
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    d = os.path.dirname(os.path.abspath(__file__))
    if d.lower().endswith(".exe"):
        return os.path.dirname(d)
    return d


def get_html_path():
    """Only trust UI distributed with the selected source or frozen binary."""
    source = os.path.join(get_base_dir(), "pwa_mobile_and_electron")
    if not os.path.isfile(os.path.join(source, "index.html")):
        raise FileNotFoundError("Bundled application UI is missing")
    if getattr(sys, "frozen", False):
        # Refresh the complete immutable bundle, remove stale executable JS first.
        # User settings are loaded separately from APPDATA and restored by the bridge.
        runtime = os.path.join(get_persistent_data_dir(), "ui_runtime_v160", "pwa_mobile_and_electron")
        if os.path.isdir(runtime):
            shutil.rmtree(runtime)
        shutil.copytree(source, runtime)
        source = runtime
    return os.path.abspath(os.path.join(source, "index.html"))


def get_icon_path():
    base_dir = get_base_dir()
    candidates = [
        os.path.join(base_dir, "assets", "Seestar_AstroLab.ico"),
        os.path.join(os.path.dirname(base_dir), "assets", "Seestar_AstroLab.ico"),
        os.path.join(base_dir, "Source_and_Build", "assets", "Seestar_AstroLab.ico"),
        os.path.join(os.path.dirname(base_dir), "Source_and_Build", "assets", "Seestar_AstroLab.ico"),
        os.path.join(base_dir, "Seestar_AstroLab.ico"),
        os.path.join(os.path.dirname(base_dir), "Seestar_AstroLab.ico"),
    ]
    for p in candidates:
        if os.path.isfile(p):
            return os.path.abspath(p)
    return ""


def get_persistent_data_dir():
    appdata = os.environ.get("APPDATA") or os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    d = os.path.abspath(os.environ["ASTROLAB_PROFILE_DIR"]) if os.environ.get("ASTROLAB_PROFILE_DIR") else os.path.join(appdata, "Seestar_AstroLab")
    os.makedirs(d, exist_ok=True)
    return d



# Seestar's Windows SMB share is accessed only after the user chooses a source.
# The shortcut deliberately accepts local IPv4, not URLs or public hosts.
def _seestar_smb_root(value):
    import ipaddress
    raw = str(value or "").strip()
    if raw.startswith("\\\\"):
        parts = raw[2:].rstrip("\\").split("\\")
        if len(parts) not in (2, 3) or parts[-1].casefold() != "myworks" or any(
            not x or x in (".", "..") or x.endswith((".", " ", "$")) or re.search(r'[/:*?"<>|\x00-\x1f]', x)
            for x in parts
        ):
            raise ValueError("Invalid Seestar MyWorks path")
        host = parts[0]
    else:
        host = raw
        parts = [host, "EMMC Images", "MyWorks"]
    address = ipaddress.IPv4Address(host)
    nets = tuple(ipaddress.IPv4Network(x) for x in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16"))
    if not any(address in net for net in nets):
        raise ValueError("Seestar requires a local IPv4 address")
    return "\\\\" + "\\".join(parts)


def _seestar_selected_sub(root, selected):
    import ntpath
    raw = str(selected or "")
    prefix = root.rstrip("\\") + "\\"
    tail = raw[len(prefix):]
    return (raw.casefold().startswith(prefix.casefold()) and bool(tail) and
            all(x and x not in (".", "..") and not x.endswith((".", " ")) and
                not re.search(r'[/:*?"<>|\x00-\x1f]', x) for x in tail.split("\\")) and
            ntpath.basename(raw).casefold().endswith("_sub"))


def _unc_path(path):
    return str(path).startswith("\\\\")


def _seestar_root_for_selection(selected, address=None):
    raw = str(selected or "")
    if address:
        root = _seestar_smb_root(address)
    else:
        if not _unc_path(raw):
            return None
        parts = raw[2:].split("\\")
        if len(parts) >= 3 and parts[1].casefold() == "myworks":
            root = _seestar_smb_root("\\\\" + "\\".join(parts[:2]))
        elif len(parts) >= 4 and parts[2].casefold() == "myworks":
            root = _seestar_smb_root("\\\\" + "\\".join(parts[:3]))
        else:
            raise ValueError("Not a Seestar MyWorks folder")
    if not _seestar_selected_sub(root, raw):
        raise ValueError("Not a selected _sub folder")
    return root


def _seestar_check_path(root, path, *, file=False):
    """Reject reparse/symlink components from share/MyWorks to leaf."""
    root, path = pathlib.Path(root), pathlib.Path(path)
    relative = path.relative_to(root)
    current = root
    # The UNC share itself and MyWorks may both have file attributes.
    parent = root.parent
    if parent != root:
        st = os.lstat(parent)
        if not stat.S_ISDIR(st.st_mode) or stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400:
            raise OSError("Unusable source ancestor")
    components = [root]
    for part in relative.parts:
        if part in ("", ".", ".."):
            raise OSError("Invalid source component")
        current /= part
        components.append(current)
    for i, current in enumerate(components):
        st = os.lstat(current)
        regular = file and i == len(components) - 1
        if not (stat.S_ISREG(st.st_mode) if regular else stat.S_ISDIR(st.st_mode)):
            raise OSError("Unusable source component")
        if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400:
            raise OSError("Unusable source reparse point")
    return st


def _network_manifest(root, folder, recursive, extensions, ignored=None):
    """Fingerprint selected inputs; any inaccessible or linked input is rejected."""
    def fail(e): raise e
    result = {}
    _seestar_check_path(root, folder)
    for current, dirs, names in os.walk(folder, followlinks=False, onerror=fail):
        _seestar_check_path(root, current)
        if not recursive:
            dirs[:] = []
        else:
            for d in dirs:
                _seestar_check_path(root, os.path.join(current, d))
        for name in names:
            if pathlib.Path(name).suffix.lower() not in extensions:
                if ignored is not None:
                    ignored[0] += 1
                continue
            path = os.path.join(current, name)
            st = _seestar_check_path(root, path, file=True)
            if st.st_size <= 0 or len(result) >= 10000:
                raise OSError("Empty or excessive source files")
            result[os.path.relpath(path, folder)] = (st.st_size, st.st_mtime_ns, st.st_ino)
    return result


def _seestar_copy_worker(root, folder, destination, kind, ignore_csv, send):
    """Isolated process: only read chosen source; write private local temporary files."""
    try:
        if kind == "csv":
            extensions, recursive, limit = {".csv"}, True, 32 * 1024 * 1024
        else:
            extensions, recursive, limit = ({".fit", ".fits"} if ignore_csv else {".fit", ".fits", ".csv"}), False, 20 * 1024 ** 3
        ignored = [0]
        before = _network_manifest(root, folder, recursive, extensions, ignored)
        if not before:
            send.send("SEESTAR_EMPTY")
            return
        if sum(v[0] for v in before.values()) > limit or (kind == "csv" and any(v[0] > 8 * 1024 * 1024 for v in before.values())):
            send.send("SEESTAR_LIMIT")
            return
        if kind == "fits":
            fits = [n for n in before if pathlib.Path(n).suffix.lower() in {".fit", ".fits"}]
            if not fits:
                send.send("SEESTAR_EMPTY")
                return
            names = {n.casefold() for n in before}
            if not ignore_csv and any(str(pathlib.Path(n).with_suffix(".csv")).casefold() not in names for n in fits):
                send.send("SEESTAR_PAIRED_MISSING")
                return
        # Progress is presentation-only. Never expose source names or paths.
        total_bytes = sum(v[0] for v in before.values())
        copied_bytes = copied_files = 0
        import time
        last_report = time.monotonic()
        def report(stage):
            send.send(("PROGRESS", {"stage": stage, "bytesCopied": copied_bytes,
                                    "bytesTotal": total_bytes, "filesCopied": copied_files,
                                    "filesTotal": len(before)}))
        report("copy")
        for relative, expected in before.items():
            source = pathlib.Path(folder) / relative
            target = pathlib.Path(destination) / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            st = _seestar_check_path(root, source, file=True)
            if (st.st_size, st.st_mtime_ns, st.st_ino) != expected:
                raise OSError("Source changed")
            count = 0
            flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
            with os.fdopen(os.open(source, flags), "rb") as f, target.open("xb") as out:
                st = os.fstat(f.fileno())
                if (st.st_size, st.st_mtime_ns, st.st_ino) != expected:
                    raise OSError("Source changed")
                while True:
                    data = f.read(1024 * 1024)
                    if not data:
                        break
                    count += len(data)
                    if count > expected[0]:
                        raise OSError("Source grew")
                    out.write(data)
                    copied_bytes += len(data)
                    now = time.monotonic()
                    if now - last_report >= 0.2:
                        report("copy")
                        last_report = now
                st = os.fstat(f.fileno())
                if count != expected[0] or (st.st_size, st.st_mtime_ns, st.st_ino) != expected:
                    raise OSError("Incomplete source")
            st = _seestar_check_path(root, source, file=True)
            if (st.st_size, st.st_mtime_ns, st.st_ino) != expected:
                raise OSError("Source changed")
            copied_files += 1
            now = time.monotonic()
            if now - last_report >= 0.2:
                report("copy")
                last_report = now
        # A complete byte count is not yet a verified snapshot.
        report("verify")
        if before != _network_manifest(root, folder, recursive, extensions):
            raise OSError("Source changed")
        send.send(("OK", ignored[0]))
    except Exception:
        # Never pass the original SMB address/path, exception or traceback to logs/UI.
        try:
            send.send("SEESTAR_INTERRUPTED")
        except Exception:
            pass
    finally:
        send.close()


def _local_folder_start():
    """An explicit local Windows initial directory; never a remembered SMB path."""
    import ntpath
    drive = os.environ.get("SystemDrive", "C:")
    if not re.fullmatch(r"[A-Za-z]:", drive):
        drive = "C:"
    profile = os.environ.get("USERPROFILE", "")
    profile_drive, tail = ntpath.splitdrive(profile)
    if profile_drive.casefold() == drive.casefold() and tail.startswith("\\") and ntpath.isabs(profile):
        normalized = ntpath.normpath(profile)
        # Reject redirected profile ancestors before following them. If we
        # cannot establish a normal local profile, use the local system root.
        current = drive + "\\"
        try:
            for part in ntpath.splitdrive(normalized)[1].strip("\\").split("\\"):
                if not part:
                    continue
                current = ntpath.join(current, part)
                info = os.lstat(current)
                if (not stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode)
                        or getattr(info, "st_file_attributes", 0) & 0x400):
                    return drive + "\\"
            return normalized
        except OSError:
            pass
    return drive + "\\"


# pywebview 5.4 invokes JS API methods on Python worker threads, but its
# WinForms file-dialog implementation calls the Windows COM / ShowDialog APIs
# directly. A dialog owned by the application window must execute on that
# window's STA UI thread (including Cancel/X/Escape cleanup). Keep directory
# validation on the worker so an inaccessible SMB path never blocks the UI
# before the Windows dialog is displayed. All dialog types share one gate.
_NATIVE_DIALOG_GATE = threading.Lock()


def _create_native_dialog(win, dialog_type, **kwargs):
    gui = getattr(win, "gui", None)
    if sys.platform != "win32" or getattr(gui, "__name__", "") != "webview.platforms.winforms":
        return win.create_file_dialog(dialog_type, **kwargs)
    shown = getattr(getattr(win, "events", None), "shown", None)
    if shown is None or not shown.wait(20):
        raise RuntimeError("Native dialog owner not shown")
    owner = getattr(win, "native", None)
    if owner is None or owner.IsDisposed or not owner.IsHandleCreated:
        raise RuntimeError("Native dialog owner unavailable")
    # Mirror the pinned pywebview Window.create_file_dialog argument contract;
    # call its WinForms implementation only after marshalling, not the public
    # wrapper which would repeat filesystem checks on the UI. The user's
    # explicit UNC root is already scoped by the Seestar availability token;
    # let the cancellable Windows dialog resolve it rather than synchronously
    # stat'ing a potentially disconnected network share before it opens.
    from webview.util import parse_file_type
    dialog_type = getattr(dialog_type, "value", dialog_type)
    if dialog_type not in (10, 20, 30):
        raise ValueError("Invalid native dialog type")
    file_types = kwargs.get("file_types", ())
    for spec in file_types:
        parse_file_type(spec)
    directory = kwargs.get("directory", "")
    if directory and not _unc_path(directory) and not os.path.exists(directory):
        directory = ""
    args = (dialog_type, directory, kwargs.get("allow_multiple", False),
            kwargs.get("save_filename", ""), file_types, win.uid)
    if not owner.InvokeRequired:
        return gui.create_file_dialog(*args)
    from System import Action
    result, errors = [], []
    finished = threading.Event()

    def show_on_owner_thread():
        try:
            if owner.IsDisposed or not owner.IsHandleCreated:
                raise RuntimeError("Native dialog owner closed")
            result.append(gui.create_file_dialog(*args))
        except Exception as exc:
            errors.append(exc)
        finally:
            finished.set()

    # Queue the delegate, then wait using Python's Event (which releases the
    # worker's GIL). Synchronous Invoke on a Python delegate can otherwise
    # introduce a cross-thread GIL wait. The native modal pumps the owner's
    # Windows message loop; do not time out and permit a second live modal.
    owner.BeginInvoke(Action(show_on_owner_thread))
    while not finished.wait(0.25):
        if owner.IsDisposed:
            raise RuntimeError("Native dialog owner closed")
    if errors:
        raise errors[0]
    if not result:
        raise RuntimeError("Native dialog result unavailable")
    return result[0]


def _selected_dialog_path(chosen):
    # WinForms Save returns a string; Open and Folder return a tuple (or None).
    # Keep cancellation distinct from a filename and never use string[0].
    first = chosen if isinstance(chosen, str) else chosen[0] if chosen else None
    raw = str(first) if first is not None else ""
    return raw if raw.strip() else ""


def _seestar_pick_directory(win, dialog_type, address):
    if not address:
        # pywebview 5.4 accepts a directory argument. Preserve manual navigation
        # to any valid folder, but do not start a local picker on a network share.
        if sys.platform == "win32":
            return _create_native_dialog(win, dialog_type, directory=_local_folder_start()), None
        return _create_native_dialog(win, dialog_type), None
    if sys.platform != "win32":
        return None, "SEESTAR_WINDOWS_ONLY"
    try:
        root = _seestar_smb_root(address)
    except ValueError:
        return None, "SEESTAR_ADDRESS"
    # Windows owns its modal network picker. Do not separately probe the host
    # or open the share on the application/UI thread.
    try:
        selected = _create_native_dialog(win, dialog_type, directory=root)
        if not _selected_dialog_path(selected):
            return None, None
        if not _seestar_selected_sub(root, _selected_dialog_path(selected)):
            return None, "SEESTAR_FOLDER"
        return selected, None
    except Exception:
        return None, "SEESTAR_UNAVAILABLE"


def _seestar_cleanup(snapshot):
    if snapshot:
        parent = pathlib.Path(snapshot).parent
        # The temporary snapshot retains the chosen folder basename for the
        # unchanged engine; only discard the app-created temporary tree.
        target = parent if parent.name.startswith("AstroLab-Seestar-") else pathlib.Path(snapshot)
        shutil.rmtree(target, ignore_errors=True)


def _seestar_stage(bridge, root, folder, kind, ignore_csv=False, timeout=900, request_id=None, source_token=None):
    """Copy in a killable spawned worker; return local snapshot or a generic failure."""
    import multiprocessing as mp
    import tempfile
    import time
    import secrets
    cancelled = threading.Event()
    request_id = request_id if isinstance(request_id, str) and re.fullmatch(r"[A-Za-z0-9_:\-]{1,100}", request_id) else secrets.token_urlsafe(24)
    with bridge._seestar_lock:
        if source_token is not None and (not bridge._seestar_fits_source or bridge._seestar_fits_source[0] != source_token):
            return None, "SEESTAR_STALE", 0
        if bridge._seestar_transfer is not None:
            return None, "SEESTAR_BUSY", 0
        transfer_progress = {"stage": "scan"}
        bridge._seestar_transfer = (request_id, cancelled, source_token, transfer_progress)
    destination = None
    staging_parent = None
    orphaned = False
    proc = None
    recv = send = None
    code = "SEESTAR_INTERRUPTED"
    ignored = 0
    try:
        staging_parent = tempfile.mkdtemp(prefix="AstroLab-Seestar-")
        destination = os.path.join(staging_parent, os.path.basename(folder))
        os.mkdir(destination)
        ctx = mp.get_context("spawn")
        recv, send = ctx.Pipe(duplex=False)
        proc = ctx.Process(target=_seestar_copy_worker, args=(root, folder, destination, kind, ignore_csv, send), daemon=True)
        proc.start()
        send.close()
        deadline = time.monotonic() + timeout
        while not cancelled.is_set() and time.monotonic() < deadline:
            if recv.poll(0.1):
                message = recv.recv()
                if isinstance(message, tuple) and message[0] == "PROGRESS":
                    with bridge._seestar_lock:
                        if bridge._seestar_transfer and bridge._seestar_transfer[0] == request_id:
                            transfer_progress.update(message[1])
                    continue
                if isinstance(message, tuple) and message[0] == "OK":
                    code, ignored = message
                else:
                    code = message
                break
            if not proc.is_alive():
                break
        if cancelled.is_set():
            code = "SEESTAR_CANCELLED"
        elif time.monotonic() >= deadline:
            code = "SEESTAR_TIMEOUT"
    except Exception:
        code = "SEESTAR_INTERRUPTED"
    finally:
        if proc is not None and proc.pid is not None:
            proc.join(0.5)
            if proc.is_alive():
                proc.terminate()
                proc.join(3)
            if proc.is_alive():
                proc.kill()
                proc.join(3)
            if proc.is_alive():
                code = "SEESTAR_INTERRUPTED"
                # An OS-level termination failure: never use this snapshot.
                # Preserve cleanup ownership until the worker actually exits.
                orphan = staging_parent
                orphaned = True
                def cleanup_after_exit():
                    proc.join()
                    if orphan:
                        shutil.rmtree(orphan, ignore_errors=True)
                    with bridge._seestar_lock:
                        if bridge._seestar_transfer and bridge._seestar_transfer[0] == request_id:
                            bridge._seestar_transfer = None
                threading.Thread(target=cleanup_after_exit, daemon=True).start()
                destination = None
                staging_parent = None
        if recv is not None:
            recv.close()
        if send is not None:
            send.close()
        if not orphaned:
            with bridge._seestar_lock:
                bridge._seestar_transfer = None
    if code != "OK":
        if staging_parent:
            shutil.rmtree(staging_parent, ignore_errors=True)
        return None, code, 0
    return destination, None, ignored

def _seestar_availability_worker(root, send):
    """Probe only the configured MyWorks directory; no discovery or write."""
    try:
        _seestar_check_path(root, root)
        with os.scandir(root) as items:
            next(items, None)
        send.send(True)
    except Exception:
        try:
            send.send(False)
        except Exception:
            pass
    finally:
        send.close()


def _seestar_probe_read(root, timeout=10):
    """Read-only SMB availability in an isolated process with bounded wait."""
    import multiprocessing as mp
    ctx = mp.get_context("spawn")
    recv, send = ctx.Pipe(duplex=False)
    proc = ctx.Process(target=_seestar_availability_worker, args=(root, send), daemon=True)
    available = False
    try:
        proc.start()
        send.close()
        if recv.poll(timeout):
            available = recv.recv() is True
    except Exception:
        available = False
    finally:
        if proc.pid is not None:
            proc.join(.2)
            if proc.is_alive():
                proc.terminate()
                proc.join(2)
            if proc.is_alive():
                proc.kill()
                proc.join(2)
            if proc.is_alive():
                available = False
        recv.close()
        send.close()
    return available


def _seestar_picker_address(bridge, token):
    """Only a recent successful probe of the saved IP permits the Wi-Fi shortcut."""
    import time
    if not token:
        return None, None
    with bridge._seestar_lock:
        current = bridge._seestar_probe_token
        if not current or token != current[0] or current[2] != bridge._seestar_config_revision or time.monotonic() - current[3] > 30:
            return None, "SEESTAR_CHECK_REQUIRED"
        return current[1], None



class AstroLabDiskBridge:
    r"""
    Нативный мост сохранения состояния на жёсткий диск Windows:
    сохраняет OBSCODE и базу «Мои наблюдения» в `%APPDATA%\\Seestar_AstroLab\\user_persistent_store.json`
    и обновляет `user_persistent_store.js` рядом с `index.html`.
    """
    def __init__(self, html_file_path):
        self._lock = threading.Lock()
        self._seestar_lock = threading.Lock()
        self._folder_picker_active = False
        self._seestar_transfer = None
        self._fits_progress = {}
        self._seestar_fits_source = None
        self._seestar_probe_token = None
        self._seestar_probe_active = False
        self._seestar_config_revision = 0
        self.data_dir = get_persistent_data_dir()
        self._credentials = CredentialStore(os.path.join(self.data_dir, "credentials.dpapi.json"))
        self.json_path = os.path.join(self.data_dir, "user_persistent_store.json")
        self.js_path = os.path.join(os.path.dirname(os.path.abspath(html_file_path)), "user_persistent_store.js")
        self._store = self._load_from_disk()
        # Legacy profile keys (when present) are never exposed via get_all_store
        # or the executable JS mirror. Retain the old JSON copy only if DPAPI
        # migration cannot be verified; retry on the next launch.
        self._legacy_credentials = {}
        for key in list(self._store):
            normalized = re.sub(r"[^a-z0-9]", "", str(key).lower())
            if normalized in {"aavsotargettoolapikey","aavsoaidapitoken"}:
                value = self._store.pop(key)
                if isinstance(value,str) and value.strip():
                    kind = "target_tool" if normalized=="aavsotargettoolapikey" else "aid"
                    result = self._credentials.migrate(kind,value)
                    if not result.get("legacySafeToDelete"):
                        self._legacy_credentials[key] = (kind,value)
            elif normalized in {"aavsoapitoken","githubtoken","rpctoken"}:
                self._store.pop(key,None)
        self._increment_launch_counter()
        self._save_to_disk()
        # The marker is consumed only after both persistent JSON and UI mirror
        # have been written successfully. If either fails, next launch can retry.
        if self._installer_marker_to_remove:
            try:
                os.remove(self._installer_marker_to_remove)
            except OSError:
                pass

    def _increment_launch_counter(self):
        try:
            cnt = int(self._store.get("seestar_donate_launch_count", "0") or 0) + 1
        except Exception:
            cnt = 1
        self._store["seestar_donate_launch_count"] = str(cnt)
        self._store["seestar_host_counted_this_launch"] = "1" 

    def _load_from_disk(self):
        store = {}
        if os.path.isfile(self.json_path):
            try:
                with open(self.json_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    store.update(data)
            except (OSError, ValueError) as exc:
                raise RuntimeError("Settings file is unreadable; preserved instead of overwriting") from exc
        # The latest installer selection overrides prior settings exactly once.
        # Subsequent normal launches keep the user's in-app language preference.
        self._installer_marker_to_remove = None
        supported = {"en", "ru", "es", "de", "fr", "zh", "cs", "ber"}

        def valid_lang(value):
            v = str(value or "").strip().lower()
            return v if v in supported else ""

        profile_marker = os.path.join(self.data_dir, "installer_lang.txt")
        marker_paths = [profile_marker]
        if getattr(sys, "frozen", False):
            marker_paths.insert(0, os.path.join(os.path.dirname(sys.executable), "installer_language.txt"))
        installer_lang = ""
        latest_token = str(store.get("seestar_installer_language_generation", ""))
        marker_choices = []
        legacy_lang = ""
        for marker_path in marker_paths:
            try:
                with open(marker_path, "r", encoding="utf-8-sig") as f:
                    content = f.read(128).strip()
                lang, separator, generation = content.partition("|")
                lang = valid_lang(lang)
                if not lang:
                    continue
                if marker_path == profile_marker:
                    self._installer_marker_to_remove = marker_path
                if separator and re.fullmatch(r"[0-9]{14}", generation):
                    marker_choices.append((generation, lang))
                elif not separator:
                    legacy_lang = lang
            except OSError:
                continue
        if marker_choices:
            generation, requested_lang = marker_choices[0]
            token = f"{requested_lang}|{generation}"
            if token != latest_token:
                installer_lang = requested_lang
                store["seestar_installer_language_generation"] = token

        # Compatibility with first launches of older installers.
        if not installer_lang and not valid_lang(store.get("seestar_user_lang")):
            installer_lang = legacy_lang
            if not installer_lang and not marker_choices:
                base_d = get_base_dir()
                exe_d = os.path.dirname(os.path.abspath(sys.argv[0])) if sys.argv else base_d
                for candidate in (os.path.join(exe_d, "user_settings.json"),
                                  os.path.join(base_d, "user_settings.json"),
                                  os.path.join(self.data_dir, "user_settings.json")):
                    try:
                        with open(candidate, "r", encoding="utf-8") as f:
                            settings = json.load(f)
                        installer_lang = valid_lang(settings.get("installer_lang") or settings.get("lang"))
                        if installer_lang:
                            break
                    except (OSError, ValueError, AttributeError):
                        continue
        user_chosen_lang = (
            installer_lang
            or valid_lang(store.get("seestar_user_lang"))
            or valid_lang(store.get("seestar_lang"))
            or valid_lang(store.get("lang"))
            or "en"
        )
        for lang_key in ("lang", "seestar_lang", "seestar_user_lang"):
            store[lang_key] = user_chosen_lang
        store.pop("installer_lang", None)
        try:
            if AavsoNativeAndStorageService:
                conv_db = AavsoNativeAndStorageService.load_storage_db()
                store["seestar_converted_photometry_db_v1"] = json.dumps(conv_db, ensure_ascii=False)
                store["seestar_converted_storage_dir"] = get_program_converted_storage_dir()
        except Exception:
            pass
        return store

    def _save_to_disk(self):
        # Never silently report a successful settings write when JSON or mirror failed.
        legacy = getattr(self,"_legacy_credentials",{})
        disk = dict(self._store)
        disk.update({k:v for k,(_,v) in legacy.items()})
        atomic_write_json(self.json_path, disk)
        self._write_sync_js()

    def _write_sync_js(self):
        # Private local network address is exposed only by the explicit Settings API.
        public_store = {k:v for k,v in self._store.items() if k != "seestar_wifi_ip"}
        payload = json.dumps(public_store, ensure_ascii=False, allow_nan=False)
        js_code = f"window.__SEESTAR_DISK_STORE__ = {payload};\n"
        atomic_write_text(self.js_path, js_code)

    def save_store_item(self, key, val):
        with self._lock:
            previous = dict(self._store)
            k_str = str(key)
            v_str = str(val)
            # Native credential storage is separate from the executable JavaScript mirror.
            if re.sub(r"[^a-z0-9]", "", k_str.lower()) in {"aavsotargettoolapikey","aavsoapitoken","aavsoaidapitoken","githubtoken","rpctoken","seestarwifiip"}:
                return False
            self._store[k_str] = v_str
            if k_str in ("lang", "seestar_lang", "seestar_user_lang"):
                for lang_key in ("lang", "seestar_lang", "seestar_user_lang"):
                    self._store[lang_key]=v_str
                self._store.pop("installer_lang", None)
            try:
                self._save_to_disk()
            except Exception:
                self._store = previous
                raise
        return True

    def remove_store_item(self, key):
        if re.sub(r"[^a-z0-9]", "", str(key).lower()) == "seestarwifiip":
            return False
        with self._lock:
            previous = dict(self._store)
            self._store.pop(str(key), None)
            try:
                self._save_to_disk()
            except Exception:
                self._store = previous
                raise
        return True


    def get_rpc_token(self):
        return get_rpc_auth_token() if get_rpc_auth_token else ""

    def get_all_store(self):
        with self._lock:
            return {k:v for k,v in self._store.items() if k != "seestar_wifi_ip"}

    def backend_get_scope_profile(self, code="S50"):
        if PhotometryBackendEngine:
            return PhotometryBackendEngine.get_scope_profile(code)
        return {}

    def backend_preview_csv(self, payload):
        if PhotometryBackendEngine and isinstance(payload, dict):
            return PhotometryBackendEngine.preview_and_verify_csv(
                csv_text=payload.get("csvText", ""),
                simbad_loaded=bool(payload.get("simbadLoaded", False)),
                catalog_star=payload.get("catalogStar", ""),
                catalog_ra=payload.get("catalogRa"),
                catalog_dec=payload.get("catalogDec"),
                catalog_kmag=payload.get("catalogKmag"), scope_model=payload.get("scopeModel", "S50"),
            )
        return {}

    def backend_convert_csv(self, payload):
        if PhotometryBackendEngine:
            return PhotometryBackendEngine.convert_export_payload(payload)
        return {"ok":False,"errorCode":"BACKEND_UNAVAILABLE","error":"Photometry backend unavailable"}

    def backend_verify_file(self, content):
        if PhotometryBackendEngine:
            return PhotometryBackendEngine.verify_converted_aavso_file(content)
        return {}

    def backend_save_scientific_csv(self, payload):
        """Confirm an actual local save before any journal entry or WebObs launch.

        This bridge is not a scientific validator: processFile obtains its
        content from convert_export_payload first. Recheck the Extended file
        structure here, keep diagnostic reports separate, and never write on
        cancellation or fall back to an unconfirmed browser download.
        """
        try:
            if not isinstance(payload, dict) or PhotometryBackendEngine is None:
                return {"ok": False, "errorCode": "INVALID_EXPORT"}
            from backend.export_contract import is_private_webobs_preview, contains_transformed_v_export, V_TRANSFORM_TEMPORARILY_DISABLED
            content = payload.get("content")
            suggested = str(payload.get("fileName") or "Seestar_AAVSO.csv")
            if is_private_webobs_preview(content, suggested):
                return {"ok":False,"errorCode":"INVALID_EXPORT"}
            if (not isinstance(content, str) or not content or
                    pathlib.Path(suggested).name != suggested or
                    pathlib.PureWindowsPath(suggested).name != suggested or
                    pathlib.Path(suggested).suffix.lower() != ".csv" or
                    suggested.upper().startswith("TEST_NOT_FOR_AAVSO_")):
                return {"ok": False, "errorCode": "INVALID_EXPORT"}
            if not PhotometryBackendEngine.verify_converted_aavso_file(content).get("valid"):
                return {"ok": False, "errorCode": "INVALID_EXPORT"}
            if contains_transformed_v_export(content):
                return {"ok":False,"errorCode":V_TRANSFORM_TEMPORARILY_DISABLED}
            win = getattr(self, "_window", None)
            if win is None:
                return {"ok": False, "errorCode": "PICKER_UNAVAILABLE"}
            import webview as _wv
            fd_enum = getattr(_wv, "FileDialog", None)
            dialog_type = getattr(fd_enum, "SAVE", None) if fd_enum is not None else getattr(_wv, "SAVE_DIALOG", 30)
            chosen, pick_error = self._pick_dialog_once("save", "local", lambda: (
                _create_native_dialog(win, dialog_type, save_filename=suggested, file_types=("CSV (*.csv)",)), None))
            if pick_error:
                return {"ok": False, "errorCode": "SEESTAR_BUSY" if pick_error == "SEESTAR_BUSY" else "SAVE_FAILED"}
            if not chosen or not _selected_dialog_path(chosen):
                return {"ok": False, "cancelled": True}
            path = pathlib.Path(chosen if isinstance(chosen, str) else chosen[0])
            # Keep the exact path confirmed by the native dialog; appending an
            # extension afterwards could silently overwrite a different file.
            if (path.suffix.lower() != ".csv" or
                    path.name.upper().startswith("TEST_NOT_FOR_AAVSO_") or
                    is_private_webobs_preview(filename=path.name)):
                return {"ok": False, "errorCode": "INVALID_FILENAME"}
            atomic_write_text(path, content)
            return {"ok": True, "fileName": path.name}
        except Exception:
            # Do not expose a path, observation contents, or credentials in logs.
            return {"ok": False, "errorCode": "SAVE_FAILED"}

    def backend_open_webobs(self):
        """Dispatch only the fixed official URL to the default external browser.

        No observation content, file path, token, or credentials are passed.
        """
        try:
            import webbrowser
            if webbrowser.open("https://apps.aavso.org/v2/data/submit/photometry/?preview=false", new=2):
                return {"ok": True}
        except Exception:
            pass
        return {"ok": False, "errorCode": "WEBOBS_OPEN_FAILED"}

    def backend_save_converted_session(self, payload):
        if AavsoNativeAndStorageService and isinstance(payload, dict):
            res = AavsoNativeAndStorageService.save_converted_session(
                star_name=payload.get("star", ""),
                obscode=payload.get("obscode", ""),
                scope_model=payload.get("scopeModel", "S50"),
                file_name=payload.get("fileName", "Seestar_AAVSO.csv"),
                aavso_csv_content=payload.get("content", ""),
                points=payload.get("points"),
            )
            if not res.get("ok"):
                return res
            try:
                db_data = AavsoNativeAndStorageService.load_storage_db()
                res["db"] = db_data
                with self._lock:
                    self._store["seestar_converted_photometry_db_v1"] = json.dumps(db_data, ensure_ascii=False)
                    self._save_to_disk()
            except Exception as exc:
                res["mirrorWarning"] = "History was saved but the UI cache could not be refreshed: " + str(exc)
            return res
        return {"ok": False, "error": "Backend storage service unavailable"}

    def backend_import_legacy_archive(self, payload):
        """Read selected file locally and append to the authoritative native archive."""
        if AavsoNativeAndStorageService is None or not isinstance(payload,dict):
            return {"ok":False,"errorCode":"IMPORT_UNAVAILABLE"}
        res=AavsoNativeAndStorageService.import_legacy_archive(payload.get("content"),payload.get("fileName"))
        if res.get("ok"):
            try:
                with self._lock:
                    # Reload the latest atomic native snapshot instead of writing a stale UI mirror back.
                    res["db"]=AavsoNativeAndStorageService.load_storage_db()
                    self._store["seestar_converted_photometry_db_v1"]=json.dumps(res["db"],ensure_ascii=False)
                    self._save_to_disk()
            except Exception:
                res["mirrorWarning"]=True
        return res

    def backend_conversion_journal(self, payload):
        if not AavsoNativeAndStorageService or not isinstance(payload, dict):
            return {"ok": False, "errorCode": "JOURNAL_UNAVAILABLE"}
        res = AavsoNativeAndStorageService.journal_action(
            action=payload.get("action", "list"), session_id=payload.get("id", ""),
            status=payload.get("status", ""), undo_token=payload.get("undoToken", ""))
        if res.get("ok") and "db" in res:
            try:
                with self._lock:
                    self._store["seestar_converted_photometry_db_v1"] = json.dumps(res["db"], ensure_ascii=False)
                    self._save_to_disk()
            except Exception:
                res["mirrorWarning"] = True
        return res

    def backend_reset_all_user_data(self):
        """Explicit confirmed UI reset, not an ordinary tracker-row deletion."""
        if AavsoNativeAndStorageService is None:
            return {"ok": False, "errorCode": "RESET_UNAVAILABLE"}
        res = AavsoNativeAndStorageService.reset_all_user_data()
        if not res.get("ok"):
            return {"ok": False, "errorCode": "RESET_FAILED"}
        with self._lock:
            try:
                self._store["seestar_converted_photometry_db_v1"] = json.dumps(
                    {"version": APP_VERSION, "sessions": [], "points": []})
                self._store["seestar_obs_tracker_db_v1"] = "[]"
                self._store.pop("seestar_obs_tracker_v1", None)
                self._store.pop("seestar_recent_actions_v1", None)
                self._save_to_disk()
            except Exception as exc:
                if AstroLabDiagnosticLogger:
                    AstroLabDiagnosticLogger.log_exception("RESET_PARTIAL", "Archive reset, profile sync failed", exc)
                return {"ok": False, "errorCode": "RESET_PARTIAL"}
        return {"ok": True}

    def backend_get_converted_history(self, star=""):
        if AavsoNativeAndStorageService:
            return AavsoNativeAndStorageService.get_converted_history(star)
        return {"ok": False, "hasData": False, "points": [], "error": "Сервис истории недоступен"}

    def backend_get_credential_status(self):
        return self._credentials.status()

    def backend_set_credential(self,payload):
        if not isinstance(payload,dict):
            return {"ok":False,"errorCode":"INVALID_CREDENTIAL"}
        kind=payload.get("kind")
        if payload.get("clear") is True:
            result=self._credentials.clear(kind)
        elif payload.get("migrate") is True:
            result=self._credentials.migrate(kind,payload.get("value"))
        else:
            result=self._credentials.set(kind,payload.get("value"))
        # Explicit saved replacement or confirmed deletion makes old plaintext
        # obsolete. A migration failure or empty Save must never delete it.
        cleanup = result.get("ok") and (result.get("cleared") or
            (result.get("persisted") and payload.get("migrate") is not True and
             isinstance(payload.get("value"),str) and payload["value"].strip()))
        if cleanup:
            with self._lock:
                old=getattr(self,"_legacy_credentials",{})
                self._legacy_credentials={k:v for k,v in old.items() if v[0]!=kind}
                if self._legacy_credentials!=old:
                    try:
                        self._save_to_disk()
                    except Exception:
                        self._legacy_credentials=old
                        result["legacyCleanupWarning"]=True
        return result

    def backend_diagnose_public_catalogues(self):
        if AavsoNativeAndStorageService:
            return AavsoNativeAndStorageService.diagnose_public_catalogues()
        return {"ok": False, "rows": []}

    def backend_fetch_live_star_dossier(self, payload):
        if AavsoNativeAndStorageService and isinstance(payload, dict):
            return AavsoNativeAndStorageService.fetch_live_star_dossier(payload.get("star", ""))
        return {"ok":False,"gotAnyOnline":False,"sourceStatus":{}}

    def backend_query_aavso_star(self, payload):
        if AavsoNativeAndStorageService and isinstance(payload, dict):
            return AavsoNativeAndStorageService.query_aavso_star(
                star_name=payload.get("star", ""),
                scope_model=payload.get("scopeModel", "S50"),
                api_token=payload.get("apiToken") or self._credentials.get("aid"),
            )
        return {"ok": False, "error": "Backend AAVSO resolver unavailable"}

    def backend_check_github_latest_release(self, payload=None):
        p = payload if isinstance(payload, dict) else {}
        return AavsoNativeAndStorageService.check_github_latest_release(p.get("currentVersion") or APP_VERSION)

    def backend_fetch_live_aavso_campaign_targets(self, payload=None):
        if AavsoNativeAndStorageService:
            p = payload if isinstance(payload, dict) else {}
            return AavsoNativeAndStorageService.fetch_live_aavso_campaign_targets(
                max_stars=int(p.get("maxStars", 25) or 25)
            )
        return {"ok": False, "notices": [], "targets": [], "error": "Backend unavailable"}

    def backend_fetch_aavso_target_tool_targets(self, payload=None):
        if AavsoNativeAndStorageService:
            p = payload if isinstance(payload, dict) else {}
            return AavsoNativeAndStorageService.fetch_aavso_target_tool_targets(
                api_key=p.get("apiKey") or self._credentials.get("target_tool"),
                obs_section=p.get("obsSection", "all"),
            )
        return {"ok": False, "targets": [], "count": 0, "error": "Backend unavailable"}

    def backend_fetch_aavso_light_curve(self, payload):
        if AavsoNativeAndStorageService and isinstance(payload, dict):
            try:
                return AavsoNativeAndStorageService.fetch_aavso_light_curve(
                    star_name=payload.get("star", ""),
                    days_back=int(payload.get("daysBack", 180) or 180),
                    api_token=payload.get("apiToken") or self._credentials.get("aid"),
                    user_obscode=payload.get("obscode", ""),
                )
            except Exception as e:
                if AstroLabDiagnosticLogger:
                    AstroLabDiagnosticLogger.log_exception("BRIDGE_AAVSO_CURVE", "Unhandled error in backend_fetch_aavso_light_curve", e)
                return {"ok": False, "hasAavsoData": False, "error": str(e), "otherObserversPoints": [], "userAavsoPoints": []}
        return {"ok": False, "hasAavsoData": False, "otherObserversPoints": [], "userAavsoPoints": []}

    def backend_get_diagnostic_logging_enabled(self):
        if AstroLabDiagnosticLogger:
            return AstroLabDiagnosticLogger.get_log_status()
        return {"ok": True, "enabled": False, "exportDir": ""}

    def backend_set_diagnostic_logging_enabled(self, payload=None):
        if AstroLabDiagnosticLogger:
            en = bool((payload or {}).get("enabled", False)) if isinstance(payload, dict) else bool(payload)
            return AstroLabDiagnosticLogger.set_enabled(en)
        return {"ok": False, "enabled": False}

    def backend_clear_diagnostic_log(self):
        if AstroLabDiagnosticLogger:
            return AstroLabDiagnosticLogger.clear_log()
        return {"ok": False, "error": "Diagnostic logger unavailable"}

    def backend_choose_diagnostic_log_dir(self):
        if not AstroLabDiagnosticLogger:
            return {"ok": False, "error": "Diagnostic logger unavailable"}
        try:
            import webview as _wv
            win = getattr(self, "_window", None) or (_wv.windows[0] if getattr(_wv, "windows", None) else None)
            if not win:
                return {"ok": False, "error": "Window unavailable", "exportDir": AstroLabDiagnosticLogger.get_export_dir()}
            init_dir = AstroLabDiagnosticLogger.get_export_dir()
            dialog_type = getattr(_wv, "FOLDER_DIALOG", 20)
            chosen, pick_error = self._pick_dialog_once("diagnostic", "local", lambda: (
                _create_native_dialog(win, dialog_type, directory=init_dir), None))
            if pick_error:
                return {"ok": False, "errorCode": pick_error, "exportDir": init_dir}
            if _selected_dialog_path(chosen):
                folder = _selected_dialog_path(chosen).strip()
                res = AstroLabDiagnosticLogger.set_export_dir(folder)
                res["cancelled"] = False
                return res
            return {"ok": True, "cancelled": True, "exportDir": init_dir}
        except Exception as e:
            return {"ok": False, "error": str(e), "exportDir": AstroLabDiagnosticLogger.get_export_dir()}

    def backend_log_frontend_event(self, payload=None):
        if AstroLabDiagnosticLogger and isinstance(payload, dict):
            if not AstroLabDiagnosticLogger.is_enabled():
                return {"ok": True, "skipped": True}
            AstroLabDiagnosticLogger.log_event(
                level=payload.get("level", "INFO"),
                category=payload.get("category", "FRONTEND_JS"),
                message=payload.get("message", ""),
                details=payload.get("details"),
            )
            return {"ok": True}
        return {"ok": False}

    def backend_export_diagnostic_report(self, payload=None):
        if AstroLabDiagnosticLogger:
            try:
                snap = payload if isinstance(payload, dict) else None
                target_dir = snap.get("targetDir") if isinstance(snap, dict) else None
                res = AstroLabDiagnosticLogger.export_diagnostic_report(snap, target_dir=target_dir)
                if res.get("ok") and res.get("path") and sys.platform == "win32":
                    try:
                        subprocess.Popen(["explorer", "/select,", os.path.normpath(res["path"])])
                    except Exception:
                        pass
                return res
            except Exception as e:
                return {"ok": False, "error": str(e)}
        return {"ok": False, "error": "Diagnostic logger unavailable"}

    def backend_open_logs_folder(self):
        try:
            folder = AstroLabDiagnosticLogger.get_log_dir() if AstroLabDiagnosticLogger else self.data_dir
            os.makedirs(folder, exist_ok=True)
            if sys.platform == "win32":
                os.startfile(folder)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
            return {"ok": True, "path": folder}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def backend_choose_calibration_path(self, kind="dark", pick_folder=False):
        try:
            import webview as _wv
            win = getattr(self, "_window", None) or (_wv.windows[0] if getattr(_wv, "windows", None) else None)
            if win is None:
                return {"ok": False, "cancelled": False, "error": "Window unavailable"}
            fd_enum = getattr(_wv, "FileDialog", None)
            if pick_folder:
                dialog_type = getattr(fd_enum, "FOLDER", None) if fd_enum is not None else getattr(_wv, "FOLDER_DIALOG", 20)
                file_types = ()
            else:
                dialog_type = getattr(fd_enum, "OPEN", None) if fd_enum is not None else getattr(_wv, "OPEN_DIALOG", 10)
                file_types = ("FITS files (*.fit;*.fits)", "All files (*.*)")
            if dialog_type is None:
                dialog_type = getattr(_wv, "FOLDER_DIALOG", 20) if pick_folder else getattr(_wv, "OPEN_DIALOG", 10)
            chosen, pick_error = self._pick_dialog_once("calibration", "local", lambda: (
                _create_native_dialog(win, dialog_type, file_types=file_types), None))
            if pick_error:
                return {"ok": False, "cancelled": False, "errorCode": pick_error, "kind": kind}
            if _selected_dialog_path(chosen):
                return {"ok": True, "cancelled": False, "path": _selected_dialog_path(chosen).strip(), "kind": kind}
            return {"ok": False, "cancelled": True, "kind": kind}
        except Exception as e:
            return {"ok": False, "cancelled": False, "error": str(e), "kind": kind}

    def backend_get_seestar_ip(self):
        with self._lock:
            address = str(self._store.get("seestar_wifi_ip", ""))
        return {"ok": True, "ip": address, "configured": bool(address)}

    def backend_save_seestar_ip(self, address):
        import ipaddress
        raw = str(address or "").strip()
        if raw:
            try:
                address = str(ipaddress.IPv4Address(raw))
                _seestar_smb_root(address)
            except ValueError:
                return {"ok": False, "errorCode": "SEESTAR_ADDRESS"}
        else:
            address = ""
        with self._lock:
            previous = dict(self._store)
            if address:
                self._store["seestar_wifi_ip"] = address
            else:
                self._store.pop("seestar_wifi_ip", None)
            try:
                # IP is a native-only preference, so the public JS mirror is unchanged.
                disk = dict(self._store)
                disk.update({k:v for k,(_,v) in getattr(self,"_legacy_credentials",{}).items()})
                atomic_write_json(self.json_path,disk)
            except Exception:
                self._store = previous
                return {"ok": False, "errorCode": "SEESTAR_SAVE_FAILED"}
            with self._seestar_lock:
                self._seestar_config_revision += 1
                self._seestar_probe_token = None
        return {"ok": True, "configured": bool(address)}

    def backend_check_seestar_availability(self):
        import secrets
        import time
        if sys.platform != "win32":
            return {"ok": False, "available": False, "errorCode": "SEESTAR_WINDOWS_ONLY"}
        with self._lock:
            address = str(self._store.get("seestar_wifi_ip", ""))
            with self._seestar_lock:
                if not address:
                    self._seestar_probe_token = None
                    return {"ok": True, "configured": False, "available": False}
                if self._seestar_probe_active:
                    return {"ok": False, "configured": True, "available": False, "errorCode": "SEESTAR_BUSY"}
                revision = self._seestar_config_revision
                self._seestar_probe_token = None
                self._seestar_probe_active = True
        available = False
        try:
            root = _seestar_smb_root(address)
            available = _seestar_probe_read(root)
        except Exception:
            available = False
        with self._seestar_lock:
            self._seestar_probe_active = False
            if revision != self._seestar_config_revision:
                return {"ok": False, "configured": True, "available": False, "errorCode": "SEESTAR_STALE"}
            if not available:
                return {"ok": False, "configured": True, "available": False, "errorCode": "SEESTAR_UNAVAILABLE"}
            token = "seestar-check:" + secrets.token_urlsafe(24)
            self._seestar_probe_token = (token, address, revision, time.monotonic())
            return {"ok": True, "configured": True, "available": True, "token": token}

    def backend_cancel_seestar_transfer(self, request_id=None):
        with self._seestar_lock:
            transfer = self._seestar_transfer
            if not transfer or transfer[0] != request_id:
                return {"ok": False}
            transfer[1].set()
            return {"ok": True}

    def backend_release_seestar_source(self, token):
        with self._seestar_lock:
            if self._seestar_fits_source and token == self._seestar_fits_source[0]:
                self._seestar_fits_source = None
                if self._seestar_transfer and self._seestar_transfer[2] == token:
                    self._seestar_transfer[1].set()
                return {"ok": True}
            return {"ok": False}

    def backend_seestar_transfer_status(self, request_id=None):
        with self._seestar_lock:
            transfer = self._seestar_transfer
            if transfer and transfer[0] == request_id:
                return {"active": True, "stage": "cancelling"} if transfer[1].is_set() else {"active": True, **transfer[3]}
            return {"active": False}

    def backend_fits_progress_status(self, request_id=None):
        """Read only scoped, ephemeral counts; never return filenames or results."""
        if not isinstance(request_id, str):
            return {"active": False}
        with self._seestar_lock:
            transfer = self._seestar_transfer
            if transfer and transfer[0] == request_id:
                return {"active": True, "stage": "cancelling"} if transfer[1].is_set() else {"active": True, **transfer[3]}
            row = getattr(self, "_fits_progress", {}).get(request_id)
            return {"active": True, **row} if row is not None else {"active": False}

    def _pick_folder_once(self, win, dialog_type, address, kind):
        return self._pick_dialog_once(kind, "wifi" if address else "local",
                                      lambda: _seestar_pick_directory(win, dialog_type, address))

    def _pick_dialog_once(self, kind, origin, choose):
        """One process-wide native modal; log lifecycle only, never paths.

        A completed modal (success, cancel, close, exception) releases the gate.
        A timer only reports a wait: never release an open Windows modal.
        """
        import time
        def log(level, state, elapsed=None):
            if AstroLabDiagnosticLogger:
                try:
                    details = {"kind": kind, "origin": origin, "state": state}
                    if elapsed is not None:
                        details["ms"] = round(elapsed * 1000)
                    AstroLabDiagnosticLogger.log_event(level, "SOURCE_PICKER", state, details)
                except Exception:
                    pass
        started = time.monotonic()
        done = threading.Event()
        timer = None
        outcome = "error"
        if not _NATIVE_DIALOG_GATE.acquire(blocking=False):
            log("WARNING", "busy")
            return None, "SEESTAR_BUSY"
        try:
            self._folder_picker_active = True
            log("INFO", "opened_request")
            def pending():
                if not done.is_set():
                    log("WARNING", "still_waiting_for_windows", time.monotonic()-started)
            timer = threading.Timer(20, pending)
            timer.daemon = True
            timer.start()
            selected, error = choose()
            outcome = "error" if error else "selected" if _selected_dialog_path(selected) else "cancelled"
            return selected, error
        except Exception:
            return None, "SEESTAR_UNAVAILABLE" if origin == "wifi" else "PICKER_UNAVAILABLE"
        finally:
            try:
                done.set()
                if timer is not None:
                    timer.cancel()
                log("WARNING" if outcome == "error" else "INFO", outcome, time.monotonic()-started)
            finally:
                self._folder_picker_active = False
                _NATIVE_DIALOG_GATE.release()

    def backend_choose_csv_folder(self, seestar_check_token=None, seestar_request_id=None):
        """Read only CSV files from a user-selected native folder into the local UI.

        No browser upload prompt, HTTP requests or general arbitrary-path API.
        Reject oversize batches rather than silently truncating scientific input.
        """
        snapshot = None
        network = bool(seestar_check_token)
        seestar_address, access_error = _seestar_picker_address(self, seestar_check_token)
        if access_error:
            return {"ok": False, "errorCode": access_error}
        try:
            import webview as _wv
            win = getattr(self, "_window", None) or (_wv.windows[0] if getattr(_wv, "windows", None) else None)
            if win is None:
                return {"ok": False, "errorCode": "PICKER_UNAVAILABLE"}
            fd_enum = getattr(_wv, "FileDialog", None)
            dialog_type = getattr(fd_enum, "FOLDER", None) if fd_enum is not None else None
            if dialog_type is None:
                dialog_type = getattr(_wv, "FOLDER_DIALOG", 20)
            chosen, pick_error = self._pick_folder_once(win, dialog_type, seestar_address, "csv")
            if pick_error:
                return {"ok": False, "errorCode": pick_error}
            if not _selected_dialog_path(chosen):
                return {"ok": False, "cancelled": True}
            folder = os.path.abspath(_selected_dialog_path(chosen))
            network = network or _unc_path(folder)
            if network:
                try:
                    root = _seestar_root_for_selection(folder, seestar_address)
                except ValueError:
                    return {"ok": False, "errorCode": "SEESTAR_FOLDER"}
                snapshot, error, network_ignored = _seestar_stage(self, root, folder, "csv", request_id=seestar_request_id)
                if error:
                    return {"ok": False, "errorCode": error, "cancelled": error == "SEESTAR_CANCELLED"}
                folder = snapshot
            files = []
            ignored = network_ignored if network else 0
            total_bytes = 0

            def walk_error(exc):
                raise exc

            def is_link_or_reparse(path):
                st = os.lstat(path)
                return (stat.S_ISLNK(st.st_mode) or
                        bool(getattr(st, "st_file_attributes", 0) & 0x400))

            for current, dirs, names in os.walk(folder, followlinks=False, onerror=walk_error):
                dirs[:] = sorted(d for d in dirs if not is_link_or_reparse(os.path.join(current, d)))
                for name in sorted(names):
                    path = os.path.join(current, name)
                    if is_link_or_reparse(path) or not os.path.isfile(path) or not name.lower().endswith(".csv"):
                        ignored += 1
                        continue
                    if len(files) >= 10000:
                        return {"ok": False, "errorCode": "CSV_FOLDER_LIMIT"}
                    # Limit individual files and complete bridge payload.
                    with open(path, "rb") as f:
                        data = f.read(8 * 1024 * 1024 + 1)
                    total_bytes += len(data)
                    if len(data) > 8 * 1024 * 1024 or total_bytes > 32 * 1024 * 1024:
                        return {"ok": False, "errorCode": "CSV_FOLDER_LIMIT"}
                    # Normalize Windows CRLF (and legacy CR) like text-mode CSV reading.
                    # The native bridge and browser parser must receive the same rows.
                    text = data.decode("utf-8-sig", errors="strict").replace("\r\n", "\n").replace("\r", "\n")
                    files.append({"name": name, "text": text})
            return {"ok": True, "cancelled": False, "files": files, "ignoredNonCsvCount": ignored, "networkSource": network}
        except (OSError, UnicodeError) as exc:
            if not network and AstroLabDiagnosticLogger:
                AstroLabDiagnosticLogger.log_exception("CSV_FOLDER", "CSV folder read failed", exc)
            return {"ok": False, "errorCode": "SEESTAR_INTERRUPTED" if seestar_address or locals().get("network") else "CSV_FOLDER_READ"}
        except Exception as exc:
            if not network and AstroLabDiagnosticLogger:
                AstroLabDiagnosticLogger.log_exception("CSV_FOLDER", "Native folder picker failed", exc)
            return {"ok": False, "errorCode": "SEESTAR_INTERRUPTED" if network else "PICKER_UNAVAILABLE"}
        finally:
            _seestar_cleanup(snapshot)

    def backend_choose_fits_folder(self, seestar_check_token=None):
        network = bool(seestar_check_token)
        seestar_address, access_error = _seestar_picker_address(self, seestar_check_token)
        if access_error:
            return {"ok": False, "errorCode": access_error}
        try:
            import webview as _wv
            win = getattr(self, "_window", None) or (_wv.windows[0] if getattr(_wv, "windows", None) else None)
            if win is None:
                return {"ok": False, "cancelled": False, "error": "Window unavailable"}
            fd_enum = getattr(_wv, "FileDialog", None)
            dialog_type = getattr(fd_enum, "FOLDER", None) if fd_enum is not None else None
            if dialog_type is None:
                dialog_type = getattr(_wv, "FOLDER_DIALOG", 20)
            chosen, pick_error = self._pick_folder_once(win, dialog_type, seestar_address, "fits")
            if pick_error:
                return {"ok": False, "errorCode": pick_error}
            if _selected_dialog_path(chosen):
                folder = _selected_dialog_path(chosen).strip()
                network = network or _unc_path(folder)
                if network:
                    import secrets
                    try:
                        root = _seestar_root_for_selection(folder, seestar_address)
                    except ValueError:
                        return {"ok": False, "errorCode": "SEESTAR_FOLDER"}
                    token = "seestar-smb:" + secrets.token_urlsafe(24)
                    with self._seestar_lock:
                        if self._seestar_transfer and self._seestar_transfer[2]:
                            self._seestar_transfer[1].set()
                        self._seestar_fits_source = (token, root, folder)
                    return {"ok": True, "cancelled": False, "folder": token, "networkSource": True}
                # Invalidate old network source if the user explicitly chose local files.
                if getattr(self,"_seestar_fits_source",None):
                    self.backend_release_seestar_source(self._seestar_fits_source[0])
                return {"ok": True, "cancelled": False, "folder": folder}
            return {"ok": False, "cancelled": True}
        except Exception as e:
            if network:
                return {"ok": False, "errorCode": "SEESTAR_UNAVAILABLE"}
            if AstroLabDiagnosticLogger:
                AstroLabDiagnosticLogger.log_event("ERROR", "PRO_FITS", "Folder picker failed")
            return {"ok": False, "cancelled": False, "errorCode": "PICKER_UNAVAILABLE"}

    def backend_analyze_fits_folder(self, payload=None):
        snapshot = None
        network = False
        p = payload if isinstance(payload, dict) else {}
        requested_id = p.get("progressRequestId") or p.get("seestarRequestId")
        progress_id = requested_id if isinstance(requested_id, str) and re.fullmatch(r"[A-Za-z0-9_:\-]{1,100}", requested_id) else None
        progress_row = {"stage": "prepare"}
        if progress_id:
            with self._seestar_lock:
                if not hasattr(self, "_fits_progress"):
                    self._fits_progress = {}
                self._fits_progress[progress_id] = progress_row

        def report_progress(stage, **counts):
            if progress_id:
                with self._seestar_lock:
                    if self._fits_progress.get(progress_id) is progress_row:
                        progress_row.clear()
                        progress_row.update(stage=stage, **counts)
        try:
            _bd = os.path.join(get_base_dir(), "backend")
            if os.path.isdir(_bd) and _bd not in sys.path:
                sys.path.insert(0, _bd)
            try:
                import numpy  # noqa: F401
            except ImportError:
                return {
                    "ok": False,
                    "error": "Для прямой обработки FITS требуется библиотека NumPy. Установите в командной строке: pip install numpy pillow (или используйте сборку .exe из GitHub Releases)."
                }
            import fits_photometry_engine as fpe
            folder = str(p.get("folder", "")).strip()
            network = _unc_path(folder) or folder.startswith(("//", "seestar-smb:"))
            if not folder:
                return {"ok": False, "error": "No folder path provided"}
            adu_ceiling = float(p.get("aduCeiling", fpe.DEFAULT_ADU_CEILING) or fpe.DEFAULT_ADU_CEILING)
            ap_mult = float(p.get("apertureMult", 1.6) or 1.6)
            bin_min = float(p.get("binMinutes", 0.0) or 0.0)
            max_prev = int(p.get("maxPreviewFrames", 250) or 250)
            ignore_csv = bool(p.get("ignoreCsv", False))
            dark_path = str(p.get("darkPath", "") or "").strip()
            flat_path = str(p.get("flatPath", "") or "").strip()
            use_vsp_wcs = bool(p.get("useVspWcs", True))
            star_name_hint = str(p.get("starNameHint", "") or "").strip()
            tmag_raw = p.get("targetMagHint")
            target_mag_hint = float(tmag_raw) if (tmag_raw is not None and str(tmag_raw).strip() != "") else None
            custom_stars = p.get("customStars") if isinstance(p.get("customStars"), dict) else None
            reject_cfg = p.get("rejectCfg") if isinstance(p.get("rejectCfg"), dict) else None
            color_coeff_tg = float(p.get("colorCoeffTg", 0.0) or 0.0)
            tbv_raw = p.get("targetBv")
            target_bv = float(tbv_raw) if (tbv_raw is not None and str(tbv_raw).strip() != "") else None
            if _unc_path(folder) or folder.startswith("//"):
                return {"ok": False, "errorCode": "SEESTAR_FOLDER", "error": "SEESTAR_FOLDER"}
            network = folder.startswith("seestar-smb:")
            if network:
                if any(_unc_path(x) or x.startswith("//") for x in (dark_path, flat_path)):
                    return {"ok": False, "errorCode": "SEESTAR_CALIBRATION_LOCAL", "error": "SEESTAR_CALIBRATION_LOCAL"}
                source = self._seestar_fits_source
                if not source or folder != source[0]:
                    return {"ok": False, "errorCode": "SEESTAR_FOLDER", "error": "SEESTAR_FOLDER"}
                snapshot, error, _ = _seestar_stage(self, source[1], source[2], "fits", ignore_csv, request_id=progress_id or source[0], source_token=source[0])
                if error:
                    return {"ok": False, "errorCode": error, "error": error, "cancelled": error == "SEESTAR_CANCELLED"}
                if self._seestar_fits_source != source:
                    return {"ok": False, "errorCode": "SEESTAR_STALE", "error": "SEESTAR_STALE"}
                folder = snapshot
            report_progress("prepare")
            res = fpe.analyze_fits_folder(
                folder,
                adu_ceiling=adu_ceiling,
                aperture_mult=ap_mult,
                bin_minutes=bin_min,
                max_preview_frames=max_prev,
                generate_previews=True,
                ignore_csv=ignore_csv,
                dark_path=dark_path,
                flat_path=flat_path,
                use_vsp_wcs=use_vsp_wcs,
                star_name_hint=star_name_hint,
                target_mag_hint=target_mag_hint,
                custom_stars=custom_stars,
                reject_cfg=reject_cfg,
                color_coeff_tg=color_coeff_tg,
                target_bv=target_bv,
                target_catalog=PhotometryBackendEngine.verified_fits_target(p.get("targetCatalog")) if PhotometryBackendEngine else None,
                gain_e_per_adu=float(p["gainEPerAdu"]) if p.get("gainEPerAdu") is not None else None,
                color_calibration_verified=p.get("colorCalibrationVerified") is True,
                progress=report_progress,
            )
            if network and self._seestar_fits_source != source:
                return {"ok": False, "errorCode": "SEESTAR_STALE", "error": "SEESTAR_STALE"}
            if network and (res.get("invalid_frames_count", 0) or res.get("invalid_frames")):
                return {"ok": False, "errorCode": "SEESTAR_INTERRUPTED", "error": "SEESTAR_INTERRUPTED"}
            if not network and AstroLabDiagnosticLogger:
                AstroLabDiagnosticLogger.log_event(
                    "INFO" if res.get("ok") else "WARNING",
                    "PRO_FITS",
                    f"analyze_fits_folder ok={res.get('ok')} frames={res.get('frames_processed', 0)} ms={res.get('total_ms', 0)} err={res.get('error', '')}"
                )
            return res
        except Exception as e:
            if not network and AstroLabDiagnosticLogger:
                AstroLabDiagnosticLogger.log_event("ERROR", "PRO_FITS", f"analyze_fits_folder exception: {e}")
            if locals().get("network"):
                return {"ok": False, "errorCode": "SEESTAR_INTERRUPTED", "error": "SEESTAR_INTERRUPTED"}
            return {"ok": False, "error": str(e)}
        finally:
            if snapshot:
                shutil.rmtree(snapshot, ignore_errors=True)
            if progress_id:
                with self._seestar_lock:
                    if self._fits_progress.get(progress_id) is progress_row:
                        del self._fits_progress[progress_id]

    def backend_open_converted_storage_folder(self):
        try:
            folder = get_program_converted_storage_dir() if get_program_converted_storage_dir else self.data_dir
            os.makedirs(folder, exist_ok=True)
            if sys.platform == "win32":
                os.startfile(folder)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", folder])
            else:
                subprocess.Popen(["xdg-open", folder])
            return {"ok": True, "path": folder}
        except Exception as e:
            return {"ok": False, "error": str(e)}


def apply_win32_window_icon(window_title, icon_path):
    if sys.platform != "win32" or not icon_path or not os.path.isfile(icon_path):
        return

    import time
    import ctypes

    def _worker():
        WM_SETICON = 0x0080
        IMAGE_ICON = 1
        LR_LOADFROMFILE = 0x0010
        ICON_SMALL = 0
        ICON_BIG = 1
        GCLP_HICON = -14

        for _ in range(80):
            time.sleep(0.1)
            hwnd = ctypes.windll.user32.FindWindowW(None, window_title)
            if hwnd:
                try:
                    hBig = ctypes.windll.user32.LoadImageW(None, icon_path, IMAGE_ICON, 48, 48, LR_LOADFROMFILE)
                    hSmall = ctypes.windll.user32.LoadImageW(None, icon_path, IMAGE_ICON, 16, 16, LR_LOADFROMFILE)
                    if hBig:
                        ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_BIG, hBig)
                        try:
                            ctypes.windll.user32.SetClassLongPtrW(hwnd, GCLP_HICON, hBig)
                        except Exception:
                            pass
                    if hSmall:
                        ctypes.windll.user32.SendMessageW(hwnd, WM_SETICON, ICON_SMALL, hSmall)
                except Exception:
                    pass
                break

    t = threading.Thread(target=_worker, daemon=True)
    t.start()


def try_install_pywebview():
    """The official bundle ships dependencies; source builds use locked build instructions."""
    return False



_APP_MUTEX_HANDLE = None

def _acquire_running_app_mutex():
    """Windows mutex prevents concurrent writers to a single user's state."""
    global _APP_MUTEX_HANDLE
    if sys.platform == "win32":
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.CreateMutexW.restype = ctypes.c_void_p
        k32.CreateMutexW.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_wchar_p]
        _APP_MUTEX_HANDLE = k32.CreateMutexW(None, False, "Local\\SeestarAstroLabAAVSO_Running_Mutex")
        if not _APP_MUTEX_HANDLE:
            return False
        if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
            k32.CloseHandle(ctypes.c_void_p(_APP_MUTEX_HANDLE)); _APP_MUTEX_HANDLE=None
            return False
    lock_file = os.path.join(get_persistent_data_dir(), "running_instance.lock")
    atomic_write_json(lock_file, {"pid":os.getpid(),"version":APP_VERSION})
    import atexit
    def _cleanup_running_lock():
        global _APP_MUTEX_HANDLE
        try:
            if os.path.exists(lock_file): os.remove(lock_file)
        except OSError:
            pass
        if sys.platform == "win32" and _APP_MUTEX_HANDLE:
            ctypes.windll.kernel32.CloseHandle(ctypes.c_void_p(_APP_MUTEX_HANDLE)); _APP_MUTEX_HANDLE=None
    atexit.register(_cleanup_running_lock)
    return True


def main():
    if AstroLabDiagnosticLogger:
        AstroLabDiagnosticLogger.init_session("desktop_launcher")
        _orig_excepthook = sys.excepthook
        def _diag_excepthook(exc_type, exc_value, exc_tb):
            try:
                AstroLabDiagnosticLogger.log_exception("UNCAUGHT_PYTHON", "Uncaught exception in desktop_launcher", exc_value)
            except Exception:
                pass
            _orig_excepthook(exc_type, exc_value, exc_tb)
        sys.excepthook = _diag_excepthook
    if not _acquire_running_app_mutex():
        return
    # Native JS bridge handles the desktop application. Optional authenticated loopback is opt-in.
    rpc_server = start_background_rpc_server(18765) if start_background_rpc_server and os.environ.get("ASTROLAB_ENABLE_LOOPBACK_RPC") == "1" else None
    html_file = get_html_path()
    icon_file = get_icon_path()

    if not os.path.isfile(html_file):
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror("Ошибка Seestar AstroLab", f"Файл интерфейса не найден:\n{html_file}")
            root.destroy()
        except Exception:
            pass
        sys.exit(1)

    # Инициализируем постоянное файловое хранилище ДО создания окна WebView2
    try:
        disk_bridge = AstroLabDiskBridge(html_file)
    except (OSError, RuntimeError, ValueError) as exc:
        if AstroLabDiagnosticLogger:
            AstroLabDiagnosticLogger.log_exception("SETTINGS_START_ERR", "Settings not overwritten", exc)
        # Show a native error rather than proceeding with destroyed state.
        if sys.platform == "win32":
            ctypes.windll.user32.MessageBoxW(None, str(exc), "Seestar AstroLab", 0x10)
        return

    try:
        import webview
    except ImportError:
        if try_install_pywebview():
            try:
                import webview
            except ImportError:
                webview = None
        else:
            webview = None

    if not webview:
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showinfo(
                "Требуется pywebview",
                "Для запуска десктопного окна выполните в командной строке:\n\n"
                "pip install pywebview"
            )
            root.destroy()
        except Exception:
            pass
        sys.exit(1)

    window_title = "Seestar AstroLab AAVSO by CosmoBehemothych — " + {
        "ru": "Фотометрия и радар целей", "en": "Photometry and target radar",
        "es": "Fotometría y radar de objetivos", "de": "Photometrie und Zielradar",
        "fr": "Photométrie et radar de cibles", "zh": "测光与观测目标雷达",
        "cs": "Fotometrie a radar cílů", "ber": "Asektazal n tafat d uradar n yitran",
    }.get(disk_bridge.get_all_store().get("lang"), "Photometry and target radar") + f" (v{APP_VERSION})"
    apply_win32_window_icon(window_title, icon_file)

    # [RU] Очищаем дисковый HTTP/JS-кэш WebView2 перед открытием окна, чтобы обновления интерфейса
    #      (astrolab_view_template.js, astrolab_engine_bridge.js, astrolab_styles.css) всегда загружались свежими!
    # [EN] Purge WebView2 disk cache before creating the window so updated JS/CSS bundles always load fresh.
    try:
        import shutil as _shutil
        _wv_root = os.path.join(get_persistent_data_dir(), "WebView2_Storage", "EBWebView", "Default")
        for _cache_sub in ("Cache", "Code Cache", "GPUCache", "Service Worker", "DawnCache"):
            _cp = os.path.join(_wv_root, _cache_sub)
            if os.path.isdir(_cp):
                _shutil.rmtree(_cp, ignore_errors=True)
    except Exception:
        pass

    window = webview.create_window(
        title=window_title,
        url=pathlib.Path(html_file).as_uri(),
        js_api=disk_bridge,
        width=1380,
        height=920,
        min_size=(640, 480),
        confirm_close=False,
        text_select=True,
        zoomable=True
    )

    disk_bridge._window = window

    def _on_loaded():
        try:
            url = window.get_current_url()
            expected = pathlib.Path(html_file).as_uri()
            if url != expected:
                # Privileged native window is exclusively the trusted application.
                window.load_url(expected)
                return
        except Exception:
            return
        try:
            if get_rpc_auth_token and rpc_server is not None:
                tok_js = json.dumps(get_rpc_auth_token())
                window.evaluate_js(f"window.__ASTROLAB_RPC_TOKEN = {tok_js};")
        except Exception:
            pass
        try:
            saved_data = disk_bridge.get_all_store()
            if saved_data:
                payload = json.dumps(saved_data, ensure_ascii=False)
                window.evaluate_js(f"if (window.__restoreFromDiskStore) window.__restoreFromDiskStore({payload});")
        except Exception:
            pass

    try:
        window.events.loaded += _on_loaded
    except Exception:
        pass

    wv_storage_dir = os.path.join(get_persistent_data_dir(), "WebView2_Storage")
    os.makedirs(wv_storage_dir, exist_ok=True)

    # КРИТИЧЕСКОЕ ИСПРАВЛЕНИЕ ПУНКТОВ 2 и 3: private_mode=False и постоянный storage_path!
    def _on_closed():
        try:
            if rpc_server is not None:
                threading.Thread(target=rpc_server.shutdown, daemon=True).start()
                rpc_server.server_close()
        except Exception:
            pass
        try:
            lock_file = os.path.join(get_persistent_data_dir(), "running_instance.lock")
            if os.path.exists(lock_file):
                os.remove(lock_file)
        except Exception:
            pass
        try:
            sys.stdout.flush()
            sys.stderr.flush()
        except Exception:
            pass
        # Do not bypass finally/atexit; webview.start returns on window close.

    try:
        window.events.closed += _on_closed
    except Exception:
        pass

    try:
        webview.start(gui="edgechromium", debug=False, private_mode=False, storage_path=wv_storage_dir)
    except TypeError:
        try:
            webview.start(gui="edgechromium", debug=False, private_mode=False)
        except TypeError:
            webview.start(gui="edgechromium", debug=False)

    _on_closed()




# =============================================================================
# КРИПТОГРАФИЧЕСКАЯ МЕТКА АВТОРСТВА (COSMOBEHEMOTHYCH ANTI-PLAGIARISM SEAL)
# =============================================================================
_CBH_AUTHOR_FINGERPRINT = "CBH-ASTROLAB-AAVSO-2026-9F8E4A21-7C3D-B601"
_CBH_ENC_SEAL_B64 = "eorFisSKzorBisKKx4rHisKKwHqK+orKis2K+orKisuKxIr4isCKwnpyFQgTHRMUGxZ6Gw8OEhUICRITCnoKCBUVHHNQisWL2oriiuGK5Irsiu+K54riiu9gegk/PykuOyh6GykuKDUWOzh6GxsMCRV6cixrdGp0anq42s56isWK74vaiuiK6ovVeoroiu+L2ovbiuKL1XNQisqK6IvYiuSL2nqK4nqK5YvaiuqK6IrkiuSK64rhiuqK7orqi9iK74rhi9Zgehk1KTc1GD8yPzc1LjIjOTJQHTMuEi84YHoyLi4qKWB1dT0zLjIvOHQ5NTd1GTUpNzUYPzI/NzUuMiM5MlAYNTUpLiNgejIuLiopYHV1ODU1KS4jdC41dTk1KTc1OD8yPzc1LjIjOTJQivyK4ovei9qK5IroiuSK43qK5IvYiuWK74vdiuqL2IrkiuB6chsvLjI1KHocMzQ9PygqKDM0LnNgehkYEncbCQ4IFRYbGHcbGwwJFXdoamhsd2McYh9uG2hrd20ZaR53GGxqa1CKyovai9+K4ovYiu+K4IvYi9mL2orqYHqKyIrqi9qK4orqiueL2HpsenKK+orqiu6K6ovaeovciu+K4YrviuN6GxsMCRV6cXqK/IrviueL2IvaiuqK4YvWiueK6ovVeoveiuSL2IrkiuaK74vYi9qK4ovdiu+L24rgiuqL1XqK4YrqiuuK5IvaiuqL2Irki9qK4ovVegk/PykuOyh6CWlqdQlpagoIFXUJb2p1CW9qCggVcw=="
_CBH_SEAL_SHA256 = "b53bea58d23a07b1b2f1f3cb184915ec0bc2894fddf779c3e9582b5a1fb90dcc"


def verify_cosmobehemothych_authorship() -> dict:
    """Декодирует скрытую XOR+Base64 цифровую подпись автора разработки (CosmoBehemothych)."""
    import base64 as _b64
    raw = bytes(b ^ 90 for b in _b64.b64decode(_CBH_ENC_SEAL_B64))
    return {
        "author": "CosmoBehemothych",
        "github": "https://github.com/CosmoBehemothych",
        "boosty": "https://boosty.to/cosmobehemothych",
        "fingerprint": _CBH_AUTHOR_FINGERPRINT,
        "sha256": _CBH_SEAL_SHA256,
        "certificate": raw.decode("utf-8", errors="replace"),
    }


if __name__ == "__main__":
    # PyInstaller onefile must intercept multiprocessing worker arguments.
    import multiprocessing
    multiprocessing.freeze_support()
    main()
