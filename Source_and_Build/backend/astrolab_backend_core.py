#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
================================================================================
Seestar AstroLab AAVSO v1.6.0-alpha — Unified Python Backend Core (Single Source of Truth)
Author: CosmoBehemothych (https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO)
================================================================================
Централизованное серверное/бэкенд-ядро бизнес-логики приложения:
1. Единый расчёт угловых полей зрения и фокусных расстояний телескопов ZWO Seestar
   (S30 f=150мм, S30PRO f=160мм, S50 f=250мм, S50PRO f=250мм) относительно поля
   обзора неба DSS2 (2.40° × 2.40°, 340×340 px).
2. Единая таблица 88 созвездий МАС (IAU) и нормализация идентификаторов переменных
   звёзд для каталогов CDS SIMBAD, AAVSO VSX и AAVSO VSP.
3. Единый эталонный каталог 45 приоритетных целей AAVSO Alert Notices с фильтрацией
   по проницающей способности конкретной модели телескопа.
4. Единый сетевой движок параллельного опроса зеркал CDS SIMBAD TAP, VizieR APASS DR9
   и AAVSO VSP API с локальным кэшированием (TTL 3600 с).
5. Единый научный алгоритм автоматического подбора непеременной контрольной звезды
   (Check Star: KNAME / KMAG) в оптимальном коридоре 9.5–13.5 mag.
6. Единый конвейер валидации и конвертации CSV фотометрии ZWO Seestar в международный
   формат AAVSO Extended (#TYPE=EXTENDED, #OBSTYPE=CCD, расчёт JD_Mid, фильтрация
   Non-reference star, строгий запрет самокопирования координат из CSV в поля SIMBAD,
   жёсткая блокировка при критическом расхождении координат > 0.05°).
7. Единый репозиторий «Мои наблюдения» и постоянное хранилище настроек пользователя.
================================================================================
"""

from __future__ import annotations

import base64
import datetime
import hashlib
import hmac
import tempfile
import bisect
import uuid

try:
    from backend.export_contract import angular_separation_deg, check_fits_metadata, finite_number, safe_field, is_private_webobs_preview, V_TRANSFORM_TEMPORARILY_DISABLED
except ImportError:
    from export_contract import angular_separation_deg, check_fits_metadata, finite_number, safe_field, is_private_webobs_preview, V_TRANSFORM_TEMPORARILY_DISABLED

try:
    from backend.csv_schema import (
        SeestarCsvSchemaError,
        parse_seestar_csv_header_and_rows,
        get_col,
        compute_percentile,
        compute_saturation_threshold,
        detect_rolling_mad_3sigma_outliers,
        validate_frame_timing,
        recalibrate_per_frame_seestar_csvs,
    )
    from backend.rpc_server import (
        RPC_AUTH_TOKEN,
        MAX_RPC_BODY_BYTES,
        get_rpc_auth_token,
        is_allowed_rpc_origin as _is_allowed_rpc_origin,
        build_rpc_handler_class,
        start_rpc_server,
    )
except ImportError:
    from csv_schema import (
        SeestarCsvSchemaError,
        parse_seestar_csv_header_and_rows,
        get_col,
        compute_percentile,
        compute_saturation_threshold,
        detect_rolling_mad_3sigma_outliers,
        validate_frame_timing,
        recalibrate_per_frame_seestar_csvs,
    )
    from rpc_server import (
        RPC_AUTH_TOKEN,
        MAX_RPC_BODY_BYTES,
        get_rpc_auth_token,
        is_allowed_rpc_origin as _is_allowed_rpc_origin,
        build_rpc_handler_class,
        start_rpc_server,
    )
import json
import secrets
import math
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import subprocess
import shutil
import socket
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Callable, Dict, List, Optional, Tuple

APP_VERSION = "1.6.1"


def atomic_write_text(path: str, content: str) -> None:
    """Publish complete file only after flush/fsync; preserve old data on failure."""
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".astrolab-write-", dir=directory)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def atomic_write_json(path: str, data: Any) -> None:
    atomic_write_text(path, json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False))



# =============================================================================
# BUILT-IN DIAGNOSTIC LOGGER (v1.6.0-alpha Hotfix3) — Secret-Safe Live Telemetry
# =============================================================================
import logging as _logging
from logging.handlers import RotatingFileHandler as _RotatingFileHandler
import platform as _platform
import ssl as _ssl
import threading as _threading
import traceback as _traceback


class AstroLabDiagnosticLogger:
    """
    Потокобезопасный диагностический логгер Seestar AstroLab AAVSO.
    Пишет события бэкенда и фронтенда в %LOCALAPPDATA%/SeestarAstroLab/logs/astrolab_debug.log,
    автоматически маскирует API-ключи/токены и умеет экспортировать готовый .txt отчёт.
    """
    _lock = _threading.Lock()
    _logger = None
    _initialized = False

    _SECRET_PATTERNS = [
        (re.compile(r"(ghp_[A-Za-z0-9_]{16,}|github_pat_[A-Za-z0-9_]{20,})"), "***GITHUB_TOKEN_REDACTED***"),
        (re.compile(r'''(?i)(["']?authorization["']?\s*[:=]\s*["']?(?:bearer|token|basic)\s+)([^\s,;"'<>]+)'''), r"\1***REDACTED***"),
        (re.compile(r'''(?i)(["']?(?:api[_-]?key|api[_-]?token|apikey|apitoken|access[_-]?token|secret|password|x-astrolab-token)["']?\s*[:=]\s*["']?)([^\s,;"'<>]+)'''), r"\1***REDACTED***"),
    ]
    _SECRET_KEYS = {"authorization","apikey","apitoken","accesstoken","secret","password","xastrolabtoken","rpctoken","token","githubtoken"}

    @classmethod
    def _redact_structure(cls, value: Any) -> Any:
        if isinstance(value, dict):
            return {k: ("***REDACTED***" if re.sub(r"[^a-z0-9]", "", str(k).lower()) in cls._SECRET_KEYS else cls._redact_structure(v)) for k,v in value.items()}
        if isinstance(value, list):
            return [cls._redact_structure(v) for v in value]
        if isinstance(value, str):
            return cls._redact_string(value)
        return value

    @classmethod
    def _redact_string(cls, s: str) -> str:
        for pat,repl in cls._SECRET_PATTERNS:
            s=pat.sub(repl,s)
        return s

    @classmethod
    def sanitize_text(cls, value: Any) -> str:
        if isinstance(value, (dict,list)):
            return json.dumps(cls._redact_structure(value),ensure_ascii=False,default=str)
        s = "" if value is None else str(value)
        try:
            obj=json.loads(s)
            if isinstance(obj,(dict,list)):
                return json.dumps(cls._redact_structure(obj), ensure_ascii=False, default=str)
        except (ValueError,TypeError):
            pass
        return cls._redact_string(s)

    @classmethod
    def get_log_dir(cls) -> str:
        env_dir = os.environ.get("ASTROLAB_LOG_DIR", "").strip()
        if env_dir:
            os.makedirs(env_dir, exist_ok=True)
            return env_dir
        if os.name == "nt":
            base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
            log_dir = os.path.join(base, "SeestarAstroLab", "logs")
        else:
            log_dir = os.path.join(os.path.expanduser("~"), ".local", "share", "SeestarAstroLab", "logs")
        os.makedirs(log_dir, exist_ok=True)
        return log_dir

    @classmethod
    def get_log_file_path(cls) -> str:
        return os.path.join(cls.get_log_dir(), "astrolab_debug.log")

    @classmethod
    def get_config_file_path(cls) -> str:
        return os.path.join(cls.get_log_dir(), "diag_config.json")

    @classmethod
    def _load_config(cls) -> Dict[str, Any]:
        cfg_path = cls.get_config_file_path()
        try:
            if os.path.isfile(cfg_path):
                with open(cfg_path, "r", encoding="utf-8") as cf:
                    data = json.load(cf)
                if isinstance(data, dict):
                    return data
        except Exception:
            pass
        return {}

    @classmethod
    def _save_config(cls, data: Dict[str, Any]) -> None:
        cfg_path = cls.get_config_file_path()
        os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
        atomic_write_json(cfg_path, data)

    @classmethod
    def is_enabled(cls) -> bool:
        """Проверяет, включена ли запись диагностического лога (по умолчанию выключена)."""
        if os.environ.get("ASTROLAB_FORCE_DIAG_LOG", "").strip() in ("1", "true", "TRUE"):
            return True
        return bool(cls._load_config().get("enabled", False))

    @classmethod
    def set_enabled(cls, enabled: bool) -> Dict[str, Any]:
        try:
            with cls._lock:
                cfg = cls._load_config()
                cfg["enabled"] = bool(enabled)
                cls._save_config(cfg)
                if not enabled:
                    cls._close_handlers_unlocked()
            if enabled:
                cls.init_session("user_enabled")
            return {"ok": True, "enabled": bool(enabled), "exportDir": cls.get_export_dir()}
        except Exception as e:
            return {"ok": False, "enabled": bool(enabled), "error": str(e)}

    @classmethod
    def get_export_dir(cls) -> str:
        """Возвращает выбранную пользователем папку для сохранения отчёта лога (или Desktop по умолчанию)."""
        custom = str(cls._load_config().get("export_dir", "") or "").strip()
        if custom and os.path.isdir(custom):
            return custom
        desktop_dir = os.path.join(os.path.expanduser("~"), "Desktop")
        if os.path.isdir(desktop_dir):
            return desktop_dir
        return cls.get_log_dir()

    @classmethod
    def set_export_dir(cls, folder_path: str) -> Dict[str, Any]:
        clean_dir = str(folder_path or "").strip()
        try:
            if clean_dir:
                os.makedirs(clean_dir, exist_ok=True)
                if not os.path.isdir(clean_dir):
                    return {"ok": False, "error": f"Not a directory: {clean_dir}"}
            with cls._lock:
                cfg = cls._load_config()
                cfg["export_dir"] = clean_dir
                cls._save_config(cfg)
            return {"ok": True, "exportDir": cls.get_export_dir()}
        except Exception as e:
            return {"ok": False, "error": str(e), "exportDir": cls.get_export_dir()}

    @classmethod
    def _close_handlers_unlocked(cls) -> None:
        lg = cls._logger or _logging.getLogger("SeestarAstroLabDiag")
        for h in list(lg.handlers):
            try:
                h.flush()
            except Exception:
                pass
            try:
                h.close()
            except Exception:
                pass
            try:
                lg.removeHandler(h)
            except Exception:
                pass
        cls._logger = None
        cls._initialized = False

    @classmethod
    def clear_log(cls) -> Dict[str, Any]:
        """Удаляет старый диагностический лог (включая ротированные копии) и начинает запись заново."""
        deleted = 0
        errors: List[str] = []
        try:
            with cls._lock:
                cls._close_handlers_unlocked()
                base_log = cls.get_log_file_path()
                candidates = [base_log] + [f"{base_log}.{i}" for i in range(1, 10)]
                for fp in candidates:
                    if os.path.isfile(fp):
                        try:
                            os.remove(fp)
                            deleted += 1
                        except Exception as rem_err:
                            errors.append(f"{os.path.basename(fp)}: {rem_err}")
            if cls.is_enabled():
                cls.init_session("log_cleared")
            return {
                "ok": len(errors) == 0,
                "deletedCount": deleted,
                "enabled": cls.is_enabled(),
                "logFile": cls.get_log_file_path(),
                "error": "; ".join(errors) if errors else "",
            }
        except Exception as e:
            return {"ok": False, "deletedCount": deleted, "enabled": cls.is_enabled(), "error": str(e)}

    @classmethod
    def get_log_status(cls) -> Dict[str, Any]:
        log_path = cls.get_log_file_path()
        exists = os.path.isfile(log_path)
        size_bytes = os.path.getsize(log_path) if exists else 0
        return {
            "ok": True,
            "enabled": cls.is_enabled(),
            "logFile": log_path,
            "logDir": cls.get_log_dir(),
            "exportDir": cls.get_export_dir(),
            "exists": exists,
            "sizeBytes": size_bytes,
        }

    @classmethod
    def _ensure_logger(cls):
        if cls._logger is not None:
            return cls._logger
        with cls._lock:
            if cls._logger is not None:
                return cls._logger
            lg = _logging.getLogger("SeestarAstroLabDiag")
            lg.setLevel(_logging.DEBUG)
            lg.propagate = False
            if not lg.handlers:
                log_file = cls.get_log_file_path()
                handler = _RotatingFileHandler(
                    log_file,
                    maxBytes=2 * 1024 * 1024,
                    backupCount=3,
                    encoding="utf-8",
                )
                fmt = _logging.Formatter("[%(asctime)s.%(msecs)03d] [%(levelname)s] %(message)s", datefmt="%Y-%m-%d %H:%M:%S")
                handler.setFormatter(fmt)
                lg.addHandler(handler)
            cls._logger = lg
            return lg

    @classmethod
    def init_session(cls, entry_point: str = "desktop") -> str:
        if not cls.is_enabled():
            return cls.get_log_file_path()
        lg = cls._ensure_logger()
        if not cls._initialized:
            cls._initialized = True
            certifi_ver = "not-installed"
            try:
                import certifi as _certifi_chk
                certifi_ver = f"ok ({_certifi_chk.where()})"
            except Exception as _ce:
                certifi_ver = f"error ({_ce})"
            proxy_keys = [k for k in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy") if os.environ.get(k)]
            cls.log_event(
                "INFO",
                "SESSION",
                f"=== Seestar AstroLab AAVSO v{APP_VERSION} started ({entry_point}) ===",
                {
                    "os": f"{_platform.system()} {_platform.release()} ({_platform.machine()})",
                    "python": _platform.python_version(),
                    "openssl": getattr(_ssl, "OPENSSL_VERSION", "unknown"),
                    "certifi": certifi_ver,
                    "proxy_env_keys": proxy_keys,
                    "log_file": cls.get_log_file_path(),
                },
            )
        return cls.get_log_file_path()

    @classmethod
    def log_event(cls, level: str, category: str, message: str, details: Any = None) -> None:
        try:
            if not cls.is_enabled():
                return
            lg = cls._ensure_logger()
            lvl_name = str(level or "INFO").upper()
            lvl_map = {
                "DEBUG": _logging.DEBUG,
                "INFO": _logging.INFO,
                "WARN": _logging.WARNING,
                "WARNING": _logging.WARNING,
                "ERROR": _logging.ERROR,
                "CRITICAL": _logging.CRITICAL,
            }
            num_lvl = lvl_map.get(lvl_name, _logging.INFO)
            safe_cat = re.sub(r"[^A-Z0-9_/-]", "", str(category or "APP").upper()) or "APP"
            safe_msg = cls.sanitize_text(message)
            if details is not None:
                try:
                    if isinstance(details, (dict, list)):
                        det_str = json.dumps(details, ensure_ascii=False, default=str)
                    else:
                        det_str = str(details)
                except Exception:
                    det_str = repr(details)
                safe_det = cls.sanitize_text(det_str)
                if len(safe_det) > 2000:
                    safe_det = safe_det[:2000] + "...[truncated]"
                line = f"[{safe_cat}] {safe_msg} | {safe_det}"
            else:
                line = f"[{safe_cat}] {safe_msg}"
            lg.log(num_lvl, line)
            for h in lg.handlers:
                try:
                    h.flush()
                except Exception:
                    pass
        except Exception:
            pass

    @classmethod
    def log_exception(cls, category: str, message: str, exc: BaseException) -> None:
        tb = "".join(_traceback.format_exception(type(exc), exc, exc.__traceback__))
        cls.log_event("ERROR", category, f"{message}: {exc}", tb)

    @classmethod
    def export_diagnostic_report(
        cls,
        frontend_snapshot: Optional[Dict[str, Any]] = None,
        target_dir: Optional[str] = None,
        target_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        if cls.is_enabled():
            cls.init_session("export")
        log_path = cls.get_log_file_path()
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S")
        report_name = f"AstroLab_Diagnostic_Report_{stamp}.txt"

        if target_path and str(target_path).strip():
            out_path = str(target_path).strip()
            os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        else:
            chosen_dir = str(target_dir or "").strip()
            if chosen_dir:
                os.makedirs(chosen_dir, exist_ok=True)
            else:
                chosen_dir = cls.get_export_dir()
                os.makedirs(chosen_dir, exist_ok=True)
            out_path = os.path.join(chosen_dir, report_name)

        log_lines: List[str] = []
        if os.path.isfile(log_path):
            try:
                with open(log_path, "r", encoding="utf-8", errors="replace") as lf:
                    log_lines = lf.readlines()[-900:]
            except Exception as e:
                log_lines = [f"[Failed to read log file: {e}]\n"]

        header_lines = [
            "==============================================================================",
            f"  SEESTAR ASTROLAB AAVSO — DIAGNOSTIC ERROR REPORT (v{APP_VERSION})",
            f"  Generated (UTC): {datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')}",
            "==============================================================================",
            f"OS:       {_platform.system()} {_platform.release()} ({_platform.version()})",
            f"Python:   {_platform.python_version()}",
            f"OpenSSL:  {getattr(_ssl, 'OPENSSL_VERSION', 'unknown')}",
            f"Log File: {log_path}",
            "Secrets:  All API keys, tokens & Authorization headers are automatically redacted.",
            "",
        ]

        if isinstance(frontend_snapshot, dict) and frontend_snapshot:
            header_lines.append("--- FRONTEND STATE & RECENT JS EVENTS ---")
            header_lines.append(cls.sanitize_text(json.dumps(frontend_snapshot, ensure_ascii=False, indent=2, default=str)))
            header_lines.append("")

        header_lines.append(f"--- BACKEND & FRONTEND LIVE LOG (last {len(log_lines)} lines) ---")
        body = "\n".join(header_lines) + "\n" + cls.sanitize_text("".join(log_lines))

        with open(out_path, "w", encoding="utf-8") as rf:
            rf.write(body)

        cls.log_event("INFO", "DIAG_EXPORT", f"Diagnostic report saved: {out_path}", {"lines": len(log_lines)})
        return {
            "ok": True,
            "path": out_path,
            "exportDir": os.path.dirname(os.path.abspath(out_path)),
            "logPath": log_path,
            "lineCount": len(log_lines),
        }
CRITICAL_COORD_DIFF_DEG = 0.05
EXACT_COORD_MATCH_DEG = 0.00001
DSS2_SURVEY_FOV_DEG = 2.40
DSS2_VIEWPORT_PX = 340
CACHE_TTL_SECONDS = 3600
# Independent official identity cache, process-local; never populated by Radar.
IDENTITY_CACHE_MAX_AGE_SECONDS = 30*86400

# ==============================================================================
# 1. ФИЗИЧЕСКИЕ ПРОФИЛИ ОПТИКИ ТЕЛЕСКОПОВ ZWO SEESTAR (ЕДИНЫЙ ЭТАЛОН)
# ==============================================================================
SCOPE_PROFILES: Dict[str, Dict[str, Any]] = {
    "S30": {
        "code": "S30",
        "name": "ZWO Seestar S30",
        "shortName": "Seestar S30",
        "apertureMm": 30,
        "focalMm": 150,
        "fovDegW": 2.127,
        "fovDegH": 1.196,
        "fovStr": "2.13°×1.20°",
        "resPx": "1920×1080",
        "pixelScale": 3.988,
        "skySurveyFovDeg": DSS2_SURVEY_FOV_DEG,
        "frameRect": { "x": 20, "y": 86, "w": 301, "h": 169 },
        "vspFovArcmin": 147,
        "vspFallbackFovArcmin": 65,
        "vspCentralOnly": False,
        "pixelPitchUm": 2.9,
        "sensor": "Sony IMX662 (FHD)",
        "magMin": 4.0,
        "magLimit": 13.5,
        "optCheckMin": 8.5,
        "optCheckMax": 12.8,
        "recExp": "10 с",
    },
    "S30PLUS": {
        "code": "S30PLUS",
        "name": "ZWO Seestar S30 Plus",
        "shortName": "Seestar S30 PLUS",
        "apertureMm": 30,
        "focalMm": 160,
        "fovDegW": 2.658,
        "fovDegH": 1.495,
        "fovStr": "2.66°×1.50°",
        "resPx": "2560×1440",
        "pixelScale": 3.739,
        "skySurveyFovDeg": DSS2_SURVEY_FOV_DEG,
        "frameRect": { "x": -18, "y": 64, "w": 377, "h": 212 },
        "vspFovArcmin": 180,
        "vspFallbackFovArcmin": 110,
        "vspCentralOnly": True,
        "pixelPitchUm": 2.9,
        "sensor": "SC485SL (2K, 1/1.8\")",
        "magMin": 3.8,
        "magLimit": 13.8,
        "optCheckMin": 8.5,
        "optCheckMax": 13.0,
        "recExp": "10–20 с",
    },
    "S30PRO": {
        "code": "S30PRO",
        "name": "ZWO Seestar S30 Pro",
        "shortName": "Seestar S30PRO",
        "apertureMm": 30,
        "focalMm": 160,
        "fovDegW": 3.986,
        "fovDegH": 2.243,
        "fovStr": "3.99°×2.24°",
        "resPx": "3840×2160",
        "pixelScale": 3.739,
        "skySurveyFovDeg": DSS2_SURVEY_FOV_DEG,
        "frameRect": { "x": -112, "y": 11, "w": 565, "h": 318 },
        "vspFovArcmin": 180,
        "vspFallbackFovArcmin": 100,
        "vspCentralOnly": True,
        "pixelPitchUm": 2.9,
        "sensor": "Sony IMX585 (4K)",
        "magMin": 3.5,
        "magLimit": 14.2,
        "optCheckMin": 8.5,
        "optCheckMax": 13.2,
        "recExp": "10–15 с",
    },
    "S50": {
        "code": "S50",
        "name": "ZWO Seestar S50",
        "shortName": "Seestar S50",
        "apertureMm": 50,
        "focalMm": 250,
        "fovDegW": 0.718,
        "fovDegH": 1.276,
        "fovStr": "0.72°×1.28°",
        "resPx": "1080×1920",
        "pixelScale": 2.393,
        "skySurveyFovDeg": DSS2_SURVEY_FOV_DEG,
        "frameRect": { "x": 119, "y": 80, "w": 102, "h": 181 },
        "vspFovArcmin": 88,
        "vspFallbackFovArcmin": 60,
        "vspCentralOnly": False,
        "pixelPitchUm": 2.9,
        "sensor": "Sony IMX462 (FHD)",
        "magMin": 4.0,
        "magLimit": 14.5,
        "optCheckMin": 9.5,
        "optCheckMax": 13.5,
        "recExp": "10–20 с",
    },
    "S50PRO": {
        "code": "S50PRO",
        "name": "ZWO Seestar S50 Pro",
        "shortName": "Seestar S50PRO",
        "apertureMm": 50,
        "focalMm": 260,
        "fovDegW": 2.454,
        "fovDegH": 1.38,
        "fovStr": "2.45°×1.38°",
        "resPx": "3840×2160",
        "pixelScale": 2.301,
        "skySurveyFovDeg": DSS2_SURVEY_FOV_DEG,
        "frameRect": { "x": -4, "y": 73, "w": 348, "h": 195 },
        "vspFovArcmin": 169,
        "vspFallbackFovArcmin": 65,
        "vspCentralOnly": False,
        "pixelPitchUm": 2.9,
        "sensor": "OmniVision OS08B10 (4K)",
        "magMin": 4.0,
        "magLimit": 15.2,
        "optCheckMin": 9.5,
        "optCheckMax": 14.0,
        "recExp": "10–30 с",
    },
}


# ==============================================================================
# 2. ТАБЛИЦА 88 СОЗВЕЗДИЙ МАС (IAU) И КАТАЛОГ ЗЕРКАЛ SIMBAD / VIZIER
# ==============================================================================
CONSTELLATION_GENITIVES: Dict[str, str] = {
    "andromedae": "And", "antliae": "Ant", "apodis": "Aps", "aquarii": "Aqr",
    "aquilae": "Aql", "arae": "Ara", "arietis": "Ari", "aurigae": "Aur",
    "bootis": "Boo", "caeli": "Cae", "camelopardalis": "Cam", "cancri": "Cnc",
    "canum venaticorum": "CVn", "canis majoris": "CMa", "canis minoris": "CMi",
    "capricorni": "Cap", "carinae": "Car", "cassiopeiae": "Cas", "centauri": "Cen",
    "cephei": "Cep", "ceti": "Cet", "chamaeleontis": "Cha", "circini": "Cir",
    "columbae": "Col", "comae berenices": "Com", "coronae australis": "CrA",
    "coronae borealis": "CrB", "corvi": "Crv", "crateris": "Crt", "crucis": "Cru",
    "cygni": "Cyg", "delphini": "Del", "doradus": "Dor", "draconis": "Dra",
    "equulei": "Equ", "eridani": "Eri", "fornacis": "For", "geminorum": "Gem",
    "gruis": "Gru", "herculis": "Her", "horologii": "Hor", "hydrae": "Hya",
    "hydri": "Hyi", "indi": "Ind", "lacertae": "Lac", "leonis": "Leo",
    "leonis minoris": "LMi", "leporis": "Lep", "librae": "Lib", "lupi": "Lup",
    "lyncis": "Lyn", "lyrae": "Lyr", "mensae": "Men", "microscopii": "Mic",
    "monocerotis": "Mon", "muscae": "Mus", "normae": "Nor", "octantis": "Oct",
    "ophiuchi": "Oph", "orionis": "Ori", "pavonis": "Pav", "pegasi": "Peg",
    "persei": "Per", "phoenicis": "Phe", "pictoris": "Pic", "piscium": "Psc",
    "piscis austrini": "PsA", "puppis": "Pup", "pyxidis": "Pyx", "reticuli": "Ret",
    "sagittae": "Sge", "sagittarii": "Sgr", "scorpii": "Sco", "sculptoris": "Scl",
    "scuti": "Sct", "serpentis": "Ser", "sextantis": "Sex", "tauri": "Tau",
    "telescopii": "Tel", "trianguli": "Tri", "trianguli australis": "TrA",
    "tucanae": "Tuc", "ursae majoris": "UMa", "ursae minoris": "UMi",
    "velorum": "Vel", "virginis": "Vir", "volantis": "Vol", "vulpeculae": "Vul",
}
for _abbr in list(CONSTELLATION_GENITIVES.values()):
    CONSTELLATION_GENITIVES[_abbr.lower()] = _abbr

SIMBAD_MIRRORS: List[Dict[str, str]] = [
    {"name": "CDS Strasbourg (FR)", "base": "https://simbad.cds.unistra.fr/simbad/sim-tap/sync"},
    {"name": "CfA Harvard (US)", "base": "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync"},
    {"name": "CDS Mirror (EU)", "base": "https://simbad.u-strasbg.fr/simbad/sim-tap/sync"},
]

VIZIER_MIRRORS: List[Dict[str, str]] = [
    {"name": "VizieR Strasbourg", "base": "https://tapvizier.cds.unistra.fr/TAPVizieR/tap/sync"},
    {"name": "VizieR Harvard", "base": "https://tapvizier.cfa.harvard.edu/TAPVizieR/tap/sync"},
]


# ==============================================================================
# 3. ЯДРО АСТРОНОМИЧЕСКИХ ВЫЧИСЛЕНИЙ И ВАЛИДАЦИИ (PhotometryBackendEngine)
# ==============================================================================
class PhotometryBackendEngine:
    """Единый серверный движок астрономических расчётов, валидации и конвертации CSV."""

    _cache_lock = threading.Lock()
    _network_cache: Dict[str, Tuple[float, Any]] = {}
    # Only the native official resolver can populate this bounded, process-local
    # cache. An arbitrary client boolean or a Radar record is not a credential.
    _identity_lock = threading.Lock()
    _catalog_identity_cache: Dict[str, Dict[str, Any]] = {}

    @classmethod
    def _remember_catalog_identity(cls, result):
        if not isinstance(result,dict) or result.get("ok") is not True: return None
        try:
            name=safe_field(result.get("main_id"),allow_na=False)
            ra,dec=finite_number(result.get("ra")),finite_number(result.get("dec"))
            angular_separation_deg(ra,dec,ra,dec)
            stamp=finite_number(result.get("identity_retrieved_at"))
            if not 0 <= time.time()-stamp <= IDENTITY_CACHE_MAX_AGE_SECONDS: return None
            source=str(result.get("source") or "")
            if not re.fullmatch(r"(?:AAVSO (?:API v2 \(Stars\)|VSX(?: Direct| Catalog| api\.object| \([^)]{1,100}\))?|VSP (?:API|HTTPS))|CDS SIMBAD(?: TAP)? \([^)]{1,100}\))", source): return None
            item={"name":name,"ra_deg":ra,"dec_deg":dec,"source":source,"retrieved_at":stamp,"auid":str(result.get("auid") or ""),"chartid":str(result.get("chartid") or "") if result.get("vsp_source")=="AAVSO VSP HTTPS" else ""}
            key=cls.get_canonical_star_key(name)
            with cls._identity_lock:
                for stale in [k for k,x in cls._catalog_identity_cache.items() if time.time()-x["retrieved_at"]>IDENTITY_CACHE_MAX_AGE_SECONDS]: cls._catalog_identity_cache.pop(stale,None)
                if len(cls._catalog_identity_cache)>=512: cls._catalog_identity_cache.pop(next(iter(cls._catalog_identity_cache)))
                cls._catalog_identity_cache[key]=item
            return dict(item)
        except (ValueError,TypeError,OverflowError): return None

    @classmethod
    def verified_catalog_identity(cls, name, ra, dec):
        """Resolve identity only from the actual official resolver's current cache."""
        try:
            key=cls.get_canonical_star_key(name)
            with cls._identity_lock: item=dict(cls._catalog_identity_cache.get(key,{}))
            if not item or not 0<=time.time()-item["retrieved_at"]<=IDENTITY_CACHE_MAX_AGE_SECONDS:return None
            if angular_separation_deg(ra,dec,item["ra_deg"],item["dec_deg"])>0.1/3600:return None
            return item
        except (ValueError,TypeError,KeyError,OverflowError): return None

    @classmethod
    def verified_fits_target(cls, candidate):
        """Reject unchecked Radar/manual/client identities at the native FITS boundary."""
        if not isinstance(candidate,dict) or candidate.get("verified") is not True:return None
        name=candidate.get("id") or candidate.get("name")
        item=cls.verified_catalog_identity(name,candidate.get("ra_deg"),candidate.get("dec_deg"))
        if not item and name and str(candidate.get("source") or "") in {"AAVSO VSX Catalog","CDS SIMBAD (CDS Strasbourg)","CDS SIMBAD (IDIA)","CDS SIMBAD (CfA Harvard)","AAVSO VSP HTTPS"}:
            AavsoNativeAndStorageService.query_aavso_star(name)
            item=cls.verified_catalog_identity(name,candidate.get("ra_deg"),candidate.get("dec_deg"))
        if not item:return None
        return {**item,"id":item["name"],"verified":True,"chartid":item["chartid"] if candidate.get("chartid")==item["chartid"] else None}

    @classmethod
    def get_scope_profile(cls, code: Optional[str] = "S50") -> Dict[str, Any]:
        key = str(code or "S50").strip().upper()
        prof = dict(SCOPE_PROFILES.get(key, SCOPE_PROFILES["S50"]))
        sky_deg = float(prof.get("skySurveyFovDeg", DSS2_SURVEY_FOV_DEG))
        w_px = int((float(prof["fovDegW"]) / sky_deg) * DSS2_VIEWPORT_PX + 0.5)
        h_px = int((float(prof["fovDegH"]) / sky_deg) * DSS2_VIEWPORT_PX + 0.5)
        x_px = math.floor((DSS2_VIEWPORT_PX - w_px) / 2.0 + 0.5)
        y_px = math.floor((DSS2_VIEWPORT_PX - h_px) / 2.0 + 0.5)
        prof["frameRect"] = {"x": x_px, "y": y_px, "w": w_px, "h": h_px}
        prof["frameExtendsBeyondSurvey"] = w_px > DSS2_VIEWPORT_PX or h_px > DSS2_VIEWPORT_PX
        return prof

    # ==========================================================================
    # [RU] ОПТИМИЗАЦИЯ ПРОИЗВОДИТЕЛЬНОСТИ ДЛЯ БУДУЩИХ РАЗРАБОТЧИКОВ:
    #   1) Таблица родительных падежей 88 созвездий IAU (_SORTED_CONSTELLATION_GENITIVES)
    #      предварительно сортируется по убыванию длины ключа 1 раз при загрузке класса,
    #      исключая повторный вызов sorted(...) при каждой проверке Star ID.
    #   2) Скомпилированы регулярные выражения (_RE_STAR_PREFIX, _RE_MULTI_SPACE, _RE_NON_ALNUM)
    #      и добавлен потокобезопасный in-memory кэш (_star_norm_cache, _canonical_key_cache)
    #      для мгновенного O(1) сопоставления имен звезд при пакетной обработке CSV.
    # [EN] DEVELOPER PERFORMANCE OPTIMIZATION NOTE:
    #   1) Pre-sorted IAU 88 constellation genitive pairs (_SORTED_CONSTELLATION_GENITIVES)
    #      once at class initialization instead of calling sorted() on every Star ID lookup.
    #   2) Pre-compiled regex patterns and added in-memory memoization caches
    #      (_star_norm_cache, _canonical_key_cache) for O(1) Star ID normalization.
    # ==========================================================================
    _SORTED_CONSTELLATION_GENITIVES: List[Tuple[str, str]] = sorted(
        CONSTELLATION_GENITIVES.items(), key=lambda x: -len(x[0])
    )
    _RE_STAR_PREFIX = re.compile(r"^(?:V\*\s*|NAME\s*|\*\s*)", flags=re.I)
    _RE_MULTI_SPACE = re.compile(r"\s+")
    _RE_KEY_SEP = re.compile(r"[\s_\-]+")
    _star_norm_cache: Dict[Tuple[str, str], str] = {}
    _canonical_key_cache: Dict[str, str] = {}

    @classmethod
    def clean_star_token(cls, raw_name: Optional[str]) -> str:
        if not raw_name:
            return ""
        s = cls._RE_STAR_PREFIX.sub("", str(raw_name).strip())
        s = cls._RE_MULTI_SPACE.sub(" ", s).strip()
        return s

    @classmethod
    def normalize_star_for_vsp(cls, raw_name: Optional[str], catalog_main_id: Optional[str] = None) -> str:
        cache_key = (str(raw_name or ""), str(catalog_main_id or ""))
        cached = cls._star_norm_cache.get(cache_key)
        if cached is not None:
            return cached

        candidate = cls.clean_star_token(catalog_main_id or raw_name or "")
        if not candidate:
            return ""
        lower = candidate.lower()
        result = candidate
        for gen_full, abbr in cls._SORTED_CONSTELLATION_GENITIVES:
            if lower.endswith(" " + gen_full):
                prefix = candidate[: -(len(gen_full) + 1)].strip()
                if len(prefix) == 1 and prefix.isalpha():
                    prefix = prefix.upper()
                elif len(prefix) == 2 and prefix.isalpha() and prefix[0].upper() in "RSTUVWXYZ":
                    prefix = prefix.upper()
                result = f"{prefix} {abbr}"
                break

        if len(cls._star_norm_cache) > 4096:
            cls._star_norm_cache.clear()
        cls._star_norm_cache[cache_key] = result
        return result

    @classmethod
    def get_canonical_star_key(cls, raw_name: Optional[str]) -> str:
        raw_str = str(raw_name or "")
        cached = cls._canonical_key_cache.get(raw_str)
        if cached is not None:
            return cached
        norm = cls.normalize_star_for_vsp(raw_str)
        res = cls._RE_KEY_SEP.sub("", norm).upper()
        if len(cls._canonical_key_cache) > 4096:
            cls._canonical_key_cache.clear()
        cls._canonical_key_cache[raw_str] = res
        return res

    @classmethod
    def are_same_star(cls, name_a: Optional[str], name_b: Optional[str]) -> bool:
        ka = cls.get_canonical_star_key(name_a)
        kb = cls.get_canonical_star_key(name_b)
        return bool(ka and kb and ka == kb)

    @classmethod
    def compare_star_ids(cls, file_star_id: Optional[str], ui_star_id: Optional[str]) -> Dict[str, str]:
        f_raw = str(file_star_id or "").strip()
        u_raw = str(ui_star_id or "").strip()
        f_norm = cls.normalize_star_for_vsp(f_raw)
        u_norm = cls.normalize_star_for_vsp(u_raw)
        if not f_raw or not u_raw:
            return {"status": "missing", "canonicalFile": f_norm, "canonicalUi": u_norm}
        if f_raw.lower() == u_raw.lower():
            return {"status": "ok", "canonicalFile": f_norm, "canonicalUi": u_norm}
        if cls.are_same_star(f_raw, u_raw):
            return {"status": "warn", "canonicalFile": f_norm, "canonicalUi": u_norm}
        return {"status": "bad", "canonicalFile": f_norm, "canonicalUi": u_norm}

    @classmethod
    def check_coord_diff(cls, ui_val: Optional[float], file_val: Optional[float]) -> Dict[str, Any]:
        try:
            u = float(ui_val)
            f = float(file_val)
            if math.isnan(u) or math.isnan(f):
                return {"status": "missing", "diff": None}
        except (TypeError, ValueError):
            return {"status": "missing", "diff": None}
        diff = abs(u - f)
        if diff > 180.0:
            diff = abs(((u - f + 180.0) % 360.0) - 180.0)
        if diff < EXACT_COORD_MATCH_DEG:
            return {"status": "ok", "diff": diff}
        if diff <= CRITICAL_COORD_DIFF_DEG:
            return {"status": "warn", "diff": diff}
        return {"status": "bad", "diff": diff}

    @classmethod
    def pick_check_star(
        cls,
        photometry: List[Dict[str, Any]],
        target_auid: Optional[str] = None,
        opt_min: float = 9.5,
        opt_max: float = 13.5,
    ) -> Optional[Dict[str, Any]]:
        if not photometry or not isinstance(photometry, list):
            return None
        filter_priority = ["V", "TG", "G", "B", "R", "Ic"]
        candidates = []
        for star in photometry:
            if not isinstance(star, dict):
                continue
            auid = str(star.get("auid") or "").strip()
            if not auid or (target_auid and auid.upper() == str(target_auid).strip().upper()):
                continue
            bands = star.get("bands") or []
            chosen_mag = None
            chosen_err = 0.02
            for f_name in filter_priority:
                for b in bands:
                    if str(b.get("band") or "").upper() == f_name.upper():
                        try:
                            chosen_mag = float(b["mag"])
                            chosen_err = float(b.get("error") or 0.02)
                            break
                        except (KeyError, TypeError, ValueError):
                            pass
                if chosen_mag is not None:
                    break
            if chosen_mag is None:
                continue
            if 6.5 <= chosen_mag <= 15.2:
                in_opt = opt_min <= chosen_mag <= opt_max
                mid_opt = (opt_min + opt_max) / 2.0
                score = (0 if in_opt else 100) + abs(chosen_mag - mid_opt) + chosen_err * 10.0
                candidates.append({"auid": auid, "mag": chosen_mag, "err": chosen_err, "score": score})
        if not candidates:
            return None
        candidates.sort(key=lambda c: c["score"])
        return candidates[0]

    # ==========================================================================
    # [RU] УСТОЙЧИВЫЙ ПАРСЕР CSV SEESTAR И ФОРМАТИРОВАНИЕ ПОЛЯ NOTES (ПУНКТЫ 1–4 РЕВЬЮ):
    #   Для будущих разработчиков:
    #   1) _split_dirty_csv_line() устойчиво разбирает строки с лишними пробелами,
    #      обрамляющими кавычками и нестандартными разделителями (',' или ';' после Excel).
    #   2) validate_obscode() проверяет как отсутствие пустых значений / 'NA', так и
    #      соответствие формату кода наблюдателя AAVSO (3–5 заглавных букв/цифр ^[A-Z0-9]{3,5}$).
    #   3) build_safe_aavso_notes() документирует структуру поля NOTES:
    #      UTC (время кадра) | EXP (выдержка, с) | SNR (сигнал/шум) | RefStars (число опорных звезд) |
    #      RawMag (исходный блеск) | RawErr (исходная ошибка) | RA/DEC | X/Y (координаты на матрице),
    #      удаляет запрещенные запятые и гарантирует соблюдение лимита длины поля AAVSO WebObs (<= 150 симв.).
    # [EN] RESILIENT SEESTAR CSV PARSER & AAVSO NOTES FIELD BUILDER (REVIEW ITEMS 1-4):
    #   Developer note:
    #   1) _split_dirty_csv_line() handles extra whitespace, quotes, and ';' or ',' delimiters.
    #   2) validate_obscode() checks non-empty/'NA' and validates AAVSO 3-5 char alphanumeric format.
    #   3) build_safe_aavso_notes() documents all NOTES keys, strips commas, and enforces
    #      the AAVSO Extended File Format length limit (<= 150 chars).
    # ==========================================================================
    _RE_OBSCODE_FORMAT = re.compile(r"^[A-Z0-9]{3,5}$")
    MAX_AAVSO_NOTES_LEN = 150

    @staticmethod
    def _split_dirty_csv_line(raw_line: str) -> List[str]:
        line = (raw_line or "").strip()
        if not line:
            return []
        delim = ";" if (line.count(";") >= 18 and line.count(",") < 5) else ","
        return [c.strip().strip('"').strip("'").strip() for c in line.split(delim)]

    @classmethod
    def validate_obscode(cls, obscode: str) -> Dict[str, Any]:
        clean = str(obscode or "").strip().upper()
        if not clean or clean == "NA":
            return {
                "valid": False,
                "strictFormatOk": False,
                "cleaned": clean,
                "warning": "Код наблюдателя (OBSCODE) не указан или равен NA.",
            }
        strict_ok = bool(cls._RE_OBSCODE_FORMAT.match(clean))
        warn_msg = (
            ""
            if strict_ok
            else f"Код наблюдателя «{clean}» отличается от стандартного формата AAVSO (обычно 3–5 заглавных латинских букв/цифр)."
        )
        return {
            "valid": True,
            "strictFormatOk": strict_ok,
            "cleaned": clean,
            "warning": warn_msg,
        }

    @classmethod
    def build_safe_aavso_notes(
        cls,
        utc_val: str,
        exp_val: str,
        snr_val: str,
        ref_stars: str,
        raw_mag: str,
        raw_err: str,
        ra_val: str,
        dec_val: str,
        x_val: str,
        y_val: str,
        max_len: int = 150,
    ) -> str:
        def _clean_token(v: Any, max_val_len: int = 22) -> str:
            s = str(v if v is not None else "").replace(",", ".").replace("|", "/").replace("\n", " ").replace("\r", " ").strip()
            return s[:max_val_len]

        items = [
            f"UTC={_clean_token(utc_val, 19)}",
            f"EXP={_clean_token(exp_val, 8)}",
            f"SNR={_clean_token(snr_val, 10)}",
            f"RefStars={_clean_token(ref_stars, 6)}",
            f"RawMag={_clean_token(raw_mag, 10)}",
            f"RawErr={_clean_token(raw_err, 10)}",
            f"RA={_clean_token(ra_val, 10)}",
            f"DEC={_clean_token(dec_val, 10)}",
            f"X={_clean_token(x_val, 8)}",
            f"Y={_clean_token(y_val, 8)}",
        ]
        acc: List[str] = []
        cur_len = 0
        for part in items:
            add_len = len(part) + (1 if acc else 0)
            if cur_len + add_len <= max_len:
                acc.append(part)
                cur_len += add_len
            else:
                break
        return "|".join(acc) if acc else "Seestar"

    @classmethod
    def extract_first_seestar_row(cls, csv_text: str) -> Optional[Dict[str, Any]]:
        detected_delim = cls.detect_csv_delimiter(csv_text)
        try:
            col_map, data_rows, _ = parse_seestar_csv_header_and_rows(
                csv_text,
                lambda ln: cls._split_dirty_csv_line(ln) if detected_delim == "," else cls.split_csv_row(ln, detected_delim),
            )
        except SeestarCsvSchemaError:
            return None
        for _line_no, cols in data_rows:
            row_type = get_col(cols, col_map, "type").lower()
            if row_type == "non-reference star":
                try:
                    jd_s = float(get_col(cols, col_map, "jd_start").replace(",", "."))
                    jd_e_raw = get_col(cols, col_map, "jd_end").replace(",", ".")
                    jd_e = float(jd_e_raw) if jd_e_raw else jd_s
                    ra_raw = get_col(cols, col_map, "ra").replace(",", ".")
                    dec_raw = get_col(cols, col_map, "dec").replace(",", ".")
                    return {
                        "starId": get_col(cols, col_map, "name"),
                        "ra": float(ra_raw) if ra_raw else 0.0,
                        "dec": float(dec_raw) if dec_raw else 0.0,
                        "mag": float(get_col(cols, col_map, "mag").replace(",", ".")),
                        "merr": float(get_col(cols, col_map, "merr").replace(",", ".")),
                        "utc": get_col(cols, col_map, "utc"),
                        "jdStart": jd_s,
                        "jdEnd": jd_e,
                    }
                except (TypeError, ValueError):
                    continue
        return None

    @staticmethod
    def detect_csv_delimiter(csv_text: str) -> str:
        """Автоопределение разделителя CSV (',' / ';' / '\\t') для Excel и Siril."""
        for raw_line in (csv_text or "").splitlines():
            ln = raw_line.strip()
            if not ln or ln.startswith("#"):
                continue
            sc = ln.count(";")
            cm = ln.count(",")
            tb = ln.count("\t")
            if sc > cm and sc >= 3:
                return ";"
            if tb > cm and tb >= 3:
                return "\t"
            return ","
        return ","

    @staticmethod
    def split_csv_row(line: str, delimiter: str) -> List[str]:
        if delimiter == ",":
            return [c.strip() for c in line.split(",")]
        return [c.strip() for c in next(_csv.reader([line], delimiter=delimiter))]

    @staticmethod
    def detect_site_coords_in_csv(csv_text: str, delimiter: str = ",") -> Optional[Dict[str, Any]]:
        """Вариант В (AMASS): автообнаружение координат места съёмки SITELAT/SITELONG в заголовке или колонках CSV."""
        lines = (csv_text or "").splitlines()
        lat_found, lon_found = None, None
        for ln in lines[:15]:
            s = ln.strip()
            m_lat = re.search(r"(?i)\b(?:SITELAT|OBS_LAT|LATITUDE)\s*[:=]\s*([+-]?\d+(?:\.\d+)?)", s)
            m_lon = re.search(r"(?i)\b(?:SITELONG|SITELON|OBS_LON|LONGITUDE)\s*[:=]\s*([+-]?\d+(?:\.\d+)?)", s)
            if m_lat:
                lat_found = float(m_lat.group(1))
            if m_lon:
                lon_found = float(m_lon.group(1))
        if lat_found is not None and lon_found is not None and -90.0 <= lat_found <= 90.0 and -180.0 <= lon_found <= 180.0:
            return {"lat": round(lat_found, 5), "lon": round(lon_found, 5), "source": "header"}

        # Check column names in header row
        header_idx = -1
        header_cols = []
        for idx, ln in enumerate(lines[:10]):
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            cols = [c.strip().upper() for c in PhotometryBackendEngine.split_csv_row(s, delimiter)]
            if any(k in cols for k in ("SITELAT", "OBS_LAT", "LAT")) and any(k in cols for k in ("SITELONG", "SITELON", "OBS_LON", "LON")):
                header_idx = idx
                header_cols = cols
                break
        if header_idx >= 0 and header_idx + 1 < len(lines):
            lat_i = next((i for i, c in enumerate(header_cols) if c in ("SITELAT", "OBS_LAT", "LAT")), -1)
            lon_i = next((i for i, c in enumerate(header_cols) if c in ("SITELONG", "SITELON", "OBS_LON", "LON")), -1)
            for row_ln in lines[header_idx + 1:header_idx + 6]:
                if not row_ln.strip():
                    continue
                rc = PhotometryBackendEngine.split_csv_row(row_ln.strip(), delimiter)
                if lat_i >= 0 and lon_i >= 0 and max(lat_i, lon_i) < len(rc):
                    try:
                        lv = float(rc[lat_i].replace(",", "."))
                        lo = float(rc[lon_i].replace(",", "."))
                        if -90.0 <= lv <= 90.0 and -180.0 <= lo <= 180.0:
                            return {"lat": round(lv, 5), "lon": round(lo, 5), "source": "csv_column"}
                    except ValueError:
                        continue
        return None

    @staticmethod
    def compute_airmass_pickering(jd: float, ra_deg: Optional[float], dec_deg: Optional[float], lat_deg: Optional[float], lon_deg: Optional[float]) -> str:
        """
        Вычисляет воздушную массу AMASS по формуле Pickering (2002):
          X = 1 / sin(h + 244 / (165 + 47 * h^1.1))
        Строгое научное правило AAVSO: если координаты не заданы или высота h <= 5° -> возвращает 'na'.
        """
        try:
            if ra_deg is None or dec_deg is None or lat_deg is None or lon_deg is None:
                return "na"
            jd_f = float(jd)
            ra_f = float(ra_deg)
            dec_f = float(dec_deg)
            lat_f = float(lat_deg)
            lon_f = float(lon_deg)
            if not all(math.isfinite(v) for v in (jd_f, ra_f, dec_f, lat_f, lon_f)):
                return "na"
            if not (-90.0 <= lat_f <= 90.0 and -180.0 <= lon_f <= 180.0):
                return "na"
            # GMST in degrees (USNO approximation, accurate to <0.1 arcmin)
            d_ut = jd_f - 2451545.0
            gmst = (280.46061837 + 360.98564736629 * d_ut) % 360.0
            lst = (gmst + lon_f) % 360.0
            ha_rad = math.radians((lst - ra_f + 540.0) % 360.0 - 180.0)
            lat_rad = math.radians(lat_f)
            dec_rad = math.radians(dec_f)
            sin_alt = math.sin(lat_rad) * math.sin(dec_rad) + math.cos(lat_rad) * math.cos(dec_rad) * math.cos(ha_rad)
            sin_alt = max(-1.0, min(1.0, sin_alt))
            alt_deg = math.degrees(math.asin(sin_alt))
            if alt_deg <= 5.0:
                return "na"
            denom = math.sin(math.radians(alt_deg + 244.0 / (165.0 + 47.0 * (alt_deg ** 1.1))))
            if denom <= 0.0:
                return "na"
            amass = 1.0 / denom
            if not math.isfinite(amass) or amass < 1.0 or amass > 10.0:
                return "na"
            return f"{amass:.3f}"
        except Exception:
            return "na"

    @staticmethod
    def detect_mad_3sigma_outliers(mags: List[float], window: int = 9) -> Dict[str, Any]:
        """Определяет статистические выбросы относительно скользящей медианы (> max(0.06, 3 * 1.4826 * local_MAD))."""
        return detect_rolling_mad_3sigma_outliers(mags, window=window)

    @classmethod
    def compute_calibration_guard_metrics(cls, csv_text: str, scope_model: str = "S50") -> Dict[str, Any]:
        """Извлекает из сырого CSV Seestar метрики для «Калибровочного сторожа»:
        5-й процентиль ярчайших точек (максимум блеска), медиану, выдержку (EXP, сек),
        число опорных звёзд (RefStars) и флаги рисков с учётом модели телескопа и формулы 2.5*log10(EXP/10)."""
        mags: List[float] = []
        merrs: List[float] = []
        snrs: List[float] = []
        ref_stars_list: List[int] = []
        exp_secs: List[float] = []
        detected_delim = cls.detect_csv_delimiter(csv_text)
        try:
            col_map, data_rows, _ = parse_seestar_csv_header_and_rows(
                csv_text,
                lambda ln: cls.split_csv_row(ln, detected_delim),
            )
        except SeestarCsvSchemaError as schema_err:
            return {
                "schemaError": str(schema_err),
                "medianMag": None,
                "brightestP05Mag": None,
                "medianRefStars": None,
                "minRefStars": None,
                "medianExpSec": None,
                "saturationThresholdMag": compute_saturation_threshold(scope_model, 10.0),
                "saturationRisk": False,
                "smallEnsembleRisk": False,
                "scopeModel": scope_model,
            }

        for _line_no, cols in data_rows:
            if get_col(cols, col_map, "type").lower() == "non-reference star":
                try:
                    mv = float(get_col(cols, col_map, "mag").replace(",", "."))
                    if math.isfinite(mv):
                        mags.append(mv)
                except (ValueError, TypeError):
                    pass
                try:
                    me = float(get_col(cols, col_map, "merr").replace(",", "."))
                    if math.isfinite(me) and me > 0:
                        merrs.append(me)
                except (ValueError, TypeError):
                    pass
                try:
                    sv = float(get_col(cols, col_map, "snr").replace(",", "."))
                    if math.isfinite(sv) and sv > 0:
                        snrs.append(sv)
                except (ValueError, TypeError):
                    pass
                try:
                    rf_raw = get_col(cols, col_map, "ref_stars")
                    if rf_raw:
                        rf_val = int(float(rf_raw.replace(",", ".")))
                        if rf_val >= 0:
                            ref_stars_list.append(rf_val)
                except (ValueError, TypeError):
                    pass
                try:
                    exp_raw = get_col(cols, col_map, "exp").lower().replace("s", "").replace(",", ".")
                    if exp_raw:
                        ev = float(exp_raw)
                        if math.isfinite(ev) and ev > 0:
                            exp_secs.append(ev)
                except (ValueError, TypeError):
                    pass

        def _median(arr):
            if not arr:
                return None
            s = sorted(arr)
            n = len(s)
            return s[n // 2] if n % 2 == 1 else 0.5 * (s[n // 2 - 1] + s[n // 2])

        med_mag = _median(mags)
        p05_mag = compute_percentile(mags, 5.0)
        med_ref = _median(ref_stars_list)
        min_ref = min(ref_stars_list) if ref_stars_list else None
        med_exp = _median(exp_secs)

        # Порог риска перенасыщения матрицы Seestar с учётом модели и выдержки (mag_p05 < base_10s + 2.5*log10(EXP/10))
        sat_limit = compute_saturation_threshold(scope_model, med_exp if med_exp is not None else 10.0)
        eval_mag = p05_mag if p05_mag is not None else med_mag
        saturation_risk = bool(eval_mag is not None and eval_mag < sat_limit)
        small_ensemble_risk = bool((med_ref is not None and med_ref < 3) or (min_ref is not None and min_ref < 3))

        med_merr = _median(merrs)
        med_snr = _median(snrs)
        photon_floor = (1.0857 / med_snr) if (med_snr is not None and med_snr > 0) else None
        zp_ratio = (med_merr / photon_floor) if (med_merr is not None and photon_floor and photon_floor > 0) else None
        zp_inflation_risk = bool(
            med_snr is not None and med_snr >= 50.0 and
            med_merr is not None and med_merr >= 0.08 and
            zp_ratio is not None and zp_ratio >= 5.0
        )

        return {
            "medianMag": round(med_mag, 4) if med_mag is not None else None,
            "brightestP05Mag": round(p05_mag, 4) if p05_mag is not None else None,
            "medianRefStars": int(round(med_ref)) if med_ref is not None else None,
            "minRefStars": int(min_ref) if min_ref is not None else None,
            "medianExpSec": round(med_exp, 1) if med_exp is not None else None,
            "medianMerr": round(med_merr, 4) if med_merr is not None else None,
            "medianSnr": round(med_snr, 1) if med_snr is not None else None,
            "photonNoiseFloor": round(photon_floor, 4) if photon_floor is not None else None,
            "zpInflationRatio": round(zp_ratio, 1) if zp_ratio is not None else None,
            "zpInflationRisk": zp_inflation_risk,
            "saturationThresholdMag": sat_limit,
            "saturationRisk": saturation_risk,
            "smallEnsembleRisk": small_ensemble_risk,
            "scopeModel": scope_model,
        }

    @classmethod
    def preview_and_verify_csv(
        cls,
        csv_text: str,
        simbad_loaded: bool,
        catalog_star: str = "",
        catalog_ra: Optional[float] = None,
        catalog_dec: Optional[float] = None,
        catalog_kmag: Optional[float] = None,
        calc_amass: bool = False,
        site_lat: Optional[float] = None,
        site_lon: Optional[float] = None,
        clip_outliers_3sigma: bool = False,
        scope_model: str = "S50",
    ) -> Dict[str, Any]:
        """
        Выполняет серверный разбор CSV-файла Seestar по заголовкам и строгую сверку с эталоном SIMBAD.
        КРИТИЧЕСКОЕ ПРАВИЛО: Если simbad_loaded=False, колонка SIMBAD остаётся пустой ('— (Не загружено)')
        и НИКОГДА не копирует значения из CSV-файла Seestar!
        """
        detected_delim = cls.detect_csv_delimiter(csv_text)
        try:
            col_map, data_rows, _ = parse_seestar_csv_header_and_rows(
                csv_text,
                lambda ln: cls._split_dirty_csv_line(ln) if detected_delim == "," else cls.split_csv_row(ln, detected_delim),
            )
        except SeestarCsvSchemaError as schema_err:
            return {
                "hasData": False,
                "isCriticalMismatch": False,
                "mismatchReasons": [],
                "pointsCount": 0,
                "errorCode": "UNKNOWN_CSV_SCHEMA",
                "schemaError": str(schema_err),
                "missingColumns": schema_err.missing_columns,
            }

        first_row = cls.extract_first_seestar_row(csv_text)
        if not first_row:
            return {
                "hasData": False,
                "isCriticalMismatch": False,
                "mismatchReasons": [],
                "pointsCount": 0,
            }

        points = []
        for _line_no, cols in data_rows:
            if get_col(cols, col_map, "type").lower() == "non-reference star":
                try:
                    jd_s = float(get_col(cols, col_map, "jd_start").replace(",", "."))
                    jd_e_raw = get_col(cols, col_map, "jd_end").replace(",", ".")
                    jd_e = float(jd_e_raw) if jd_e_raw else None
                    try:
                        exp = finite_number(get_col(cols,col_map,"exp").lower().replace("s","").replace(",","."))
                    except (TypeError,ValueError): exp=None
                    timing = validate_frame_timing(jd_s,jd_e,exp)
                    if not timing.get("valid"): continue
                    jd_mid = (jd_s + timing["jdEndEffective"]) / 2.0
                    mag = float(get_col(cols, col_map, "mag").replace(",", "."))
                    merr = float(get_col(cols, col_map, "merr").replace(",", "."))
                    points.append({"jd": round(jd_mid, 6), "mag": round(mag, 4), "merr": round(merr, 4), "utc": get_col(cols, col_map, "utc")})
                except (TypeError, ValueError):
                    continue

        if not simbad_loaded or not catalog_star or catalog_ra is None or catalog_dec is None:
            return {
                "hasData": True,
                "simbadLoaded": False,
                "firstRow": first_row,
                "pointsCount": len(points),
                "points": points,
                "isCriticalMismatch": False,
                "mismatchReasons": [],
            }

        star_cmp = cls.compare_star_ids(first_row["starId"], catalog_star)
        ra_cmp = cls.check_coord_diff(catalog_ra, first_row["ra"])
        dec_cmp = cls.check_coord_diff(catalog_dec, first_row["dec"])

        reasons: List[str] = []
        mismatch_count=0
        for line_no,cols in data_rows:
            if get_col(cols,col_map,"type").lower()!="non-reference star": continue
            reason=""
            if not cls.are_same_star(get_col(cols,col_map,"name"), catalog_star):
                reason=f"Row {line_no}: target identity differs from catalog"
            else:
                try:
                    sep=angular_separation_deg(get_col(cols,col_map,"ra"),get_col(cols,col_map,"dec"),catalog_ra,catalog_dec)
                    if sep>CRITICAL_COORD_DIFF_DEG:reason=f"Row {line_no}: angular separation {sep:.5f}° exceeds {CRITICAL_COORD_DIFF_DEG}°"
                except (TypeError,ValueError):reason=f"Row {line_no}: invalid or missing target coordinates"
            if reason:
                mismatch_count+=1
                if len(reasons)<10: reasons.append(reason)
        if mismatch_count>10:reasons.append(f"{mismatch_count-10} more mismatched target rows")

        return {
            "hasData": True,
            "simbadLoaded": True,
            "firstRow": first_row,
            "pointsCount": len(points),
            "points": points,
            "starComparison": star_cmp,
            "raComparison": ra_cmp,
            "decComparison": dec_cmp,
            "isCriticalMismatch": len(reasons) > 0,
            "mismatchReasons": reasons,
        }

    @classmethod
    def convert_export_payload(cls, payload: Any) -> Dict[str, Any]:
        """The only public export adapter for native WebView and RPC."""
        if not isinstance(payload, dict):
            return {"ok": False, "errorCode": "INVALID_PAYLOAD", "error": "Expected object payload"}
        source = payload.get("datasetSource")
        if payload.get("transformed") is True or str(payload.get("filterCode") or payload.get("filter_code") or "").strip().upper()=="V":
            return {"ok":False,"errorCode":V_TRANSFORM_TEMPORARILY_DISABLED,"error":V_TRANSFORM_TEMPORARILY_DISABLED}
        if source not in {"fits_pro", "seestar_per_frame"}:
            return {"ok": False, "errorCode": "EXPORT_SOURCE_REQUIRED", "error": "Only verified per-frame Seestar or calibrated FITS measurements may be exported. Summary and demonstration data are laboratory-only."}
        try:
            if payload.get("simbadLoaded") is not True:
                raise ValueError("An independently verified catalog target is required")
            ra = finite_number(payload.get("catalogRa")); dec = finite_number(payload.get("catalogDec"))
            angular_separation_deg(ra, dec, ra, dec)
            star = safe_field(payload.get("catalogStar"), allow_na=False)
            if not cls.are_same_star(star, payload.get("starid")):
                raise ValueError("Selected target differs from the verified catalog identity")
            # Never elevate frontend-provided coordinates, AUID, chart or 'loaded'
            # boolean to native scientific authority. A matching official lookup
            # from the native resolver is required, including its original position.
            if not cls.verified_catalog_identity(star,ra,dec):
                supplied=payload.get("catalogIdentity")
                if isinstance(supplied,dict) and supplied.get("verified") is True and str(supplied.get("source") or "") in {"AAVSO VSX Catalog","CDS SIMBAD (CDS Strasbourg)","CDS SIMBAD (IDIA)","CDS SIMBAD (CfA Harvard)","AAVSO VSP HTTPS"}:
                    AavsoNativeAndStorageService.query_aavso_star(star,payload.get("scopeModel","S50"))
                if not cls.verified_catalog_identity(star,ra,dec):
                    raise ValueError("Target identity not independently confirmed by the catalog; load SIMBAD + VSP again")
            csv_text = payload.get("csvText", "")
            if not isinstance(csv_text, str) or len(csv_text.encode("utf-8")) > MAX_RPC_BODY_BYTES:
                raise ValueError("CSV must be a bounded text value")
            if source == "seestar_per_frame":
                inputs = payload.get("perFrameFiles")
                if not isinstance(inputs, list) or not inputs or len(inputs) > 5000:
                    raise ValueError("Original per-frame CSV files are required; a summary CSV cannot be relabelled as per-frame data")
                raw_texts = [x.get("text") if isinstance(x, dict) else x for x in inputs]
                if not all(isinstance(x, str) and x.strip() for x in raw_texts) or sum(len(x.encode("utf-8")) for x in raw_texts) > MAX_RPC_BODY_BYTES:
                    raise ValueError("Invalid or oversized per-frame CSV input")
                # The raw instrument format has no Source or explicit derived midpoint field.
                # Reject reprocessed/export CSVs before invoking the recalibrator.
                for raw in raw_texts:
                    line = next((ln for ln in raw.lstrip("\ufeff").splitlines() if ln.strip() and not ln.startswith("#")), "")
                    delim = cls.detect_csv_delimiter(line)
                    raw_headers = {str(v).strip().lower().replace("_", " ") for v in cls.split_csv_row(line, delim)}
                    if raw_headers & {"source", "jd mid", "exp mid(jd)"}:
                        raise ValueError("Derived data cannot be relabelled as raw per-frame CSV")
                # Backend owns the corrected measurements. Never export the frontend's derived text as authoritative.
                rec = recalibrate_per_frame_seestar_csvs(raw_texts, target_name_hint=star, target_ra_deg=ra, target_dec_deg=dec)
                csv_text = rec.get("csvText", "")
                if not rec.get("framesProcessed"):
                    raise ValueError("No valid per-frame reference ensemble found")
                metrics = cls.compute_calibration_guard_metrics(csv_text, payload.get("scopeModel", "S50"))
                if any(metrics.get(k) for k in ("saturationRisk", "smallEnsembleRisk", "zpInflationRisk")):
                    return {"ok": False, "errorCode": "QUALITY_GATE", "error": "Per-frame recalibration failed the saturation/ensemble/uncertainty quality gate. Use FITS with verified non-saturated reference stars.", "qualityMetrics": metrics}
            return cls.convert_seestar_csv_to_aavso_extended(
                csv_text=csv_text, obscode=payload.get("obscode", ""), starid_ui=payload.get("starid", ""),
                chart=payload.get("chart", "na"), ra_ui=payload.get("ra", ""), dec_ui=payload.get("dec", ""),
                scope_model=payload.get("scopeModel", "S50"), simbad_loaded=True, catalog_star=star,
                catalog_ra=ra, catalog_dec=dec, calc_amass=payload.get("calcAmass") is True,
                site_lat=payload.get("siteLat"), site_lon=payload.get("siteLon"),
                clip_outliers_3sigma=payload.get("clipOutliers3Sigma") is True,
                selected_sessions=payload.get("selectedSessions"), dataset_source=source,
                observation_metadata=payload.get("observationMetadata"), save_to_history=False,
            )
        except (ValueError, TypeError, KeyError) as exc:
            return {"ok": False, "errorCode": "EXPORT_CONTRACT", "error": str(exc)}

    @classmethod
    def convert_seestar_csv_to_aavso_extended(
        cls,
        csv_text: str,
        obscode: str,
        starid_ui: str,
        chart: str = "na",
        kname: str = "na",
        kmag: str = "na",
        ra_ui: str = "",
        dec_ui: str = "",
        scope_model: str = "S50",
        simbad_loaded: bool = False,
        catalog_star: str = "",
        catalog_ra: Optional[float] = None,
        catalog_dec: Optional[float] = None,
        calc_amass: bool = False,
        site_lat: Optional[float] = None,
        site_lon: Optional[float] = None,
        clip_outliers_3sigma: bool = False,
        selected_sessions: Optional[List[int]] = None,
        filter_code: str = "TG",
        transformed: bool = False,
        mtype: str = "STD",
        uncalibrated_differential: bool = False,
        allow_uncalibrated: bool = False,
        dataset_source: Optional[str] = None,
        observation_metadata: Optional[List[Dict[str, Any]]] = None,
        save_to_history: bool = True,
    ) -> Dict[str, Any]:
        """
        Конвертирует сырой CSV фотометрии Seestar в стандарт AAVSO Extended (#OBSTYPE=CCD).
        Читает колонки строго по заголовкам, не отбрасывает старые ночи без проверки базы,
        использует скользящий 3σ MAD, проверяет порядок времени (jd_end >= jd_start) и логирует ошибки диска.
        """
        # A new V transformation is temporarily prohibited even if the caller
        # bypasses the GUI or supplies a formerly eligible FITS result.
        if transformed or str(filter_code or "").strip().upper() == "V":
            return {"ok":False,"errorCode":V_TRANSFORM_TEMPORARILY_DISABLED,"error":V_TRANSFORM_TEMPORARILY_DISABLED}
        if isinstance(observation_metadata,list) and any(isinstance(m,dict) and (m.get("transformed") is True or str(m.get("filter") or "").strip().upper()=="V") for m in observation_metadata):
            return {"ok":False,"errorCode":V_TRANSFORM_TEMPORARILY_DISABLED,"error":V_TRANSFORM_TEMPORARILY_DISABLED}
        strict = dataset_source is not None
        if strict and dataset_source not in {"fits_pro", "seestar_per_frame"}:
            return {"ok": False, "errorCode": "EXPORT_SOURCE_REQUIRED", "error": "Unverified measurement source"}
        try:
            obs_clean = safe_field(obscode, allow_na=False, max_length=32).upper()
            safe_field(starid_ui, allow_na=False)
            safe_field(chart or "na")
            if catalog_star:
                safe_field(catalog_star, allow_na=False)
        except ValueError as exc:
            return {"ok": False, "errorCode": "NO_OBSCODE" if not obscode else "EXPORT_FIELD_INVALID", "error": str(exc)}
        if strict and (not simbad_loaded or not catalog_star or catalog_ra is None or catalog_dec is None):
            return {"ok": False, "errorCode": "CATALOG_REQUIRED", "error": "Verified catalog target required"}
        if strict and not cls.verified_catalog_identity(catalog_star,catalog_ra,catalog_dec):
            return {"ok":False,"errorCode":"CATALOG_REQUIRED","error":"Target identity not independently confirmed by the catalog"}
        if strict and not cls.are_same_star(catalog_star, starid_ui):
            return {"ok": False, "errorCode": "CRITICAL_MISMATCH", "error": "Selected target differs from verified catalog"}
        if dataset_source == "fits_pro" and (not isinstance(observation_metadata, list) or not observation_metadata):
            return {"ok": False, "errorCode": "FITS_PROVENANCE_REQUIRED", "error": "FITS export requires per-observation metadata"}
        if dataset_source == "seestar_per_frame" and observation_metadata:
            return {"ok": False, "errorCode": "SOURCE_MISMATCH", "error": "FITS provenance cannot be used for per-frame CSV export"}
        meta_index = {}
        if dataset_source == "fits_pro":
            try:
                for m in observation_metadata:
                    if not isinstance(m, dict):
                        raise ValueError("invalid FITS metadata")
                    key = round(finite_number(m.get("jd_mid")), 6)
                    if key in meta_index:
                        raise ValueError("ambiguous duplicate FITS observation time")
                    meta_index[key] = m
            except (TypeError, ValueError) as exc:
                return {"ok": False, "errorCode": "FITS_PROVENANCE_INVALID", "error": str(exc)}
        if not obs_clean or obs_clean.upper() == "NA":
            return {"ok": False, "errorCode": "NO_OBSCODE", "error": "Не указан личный код наблюдателя #OBSCODE"}

        if uncalibrated_differential and not allow_uncalibrated:
            return {
                "ok": False,
                "errorCode": "UNCALIBRATED_DIFFERENTIAL",
                "error": "Дифференциальная фотометрия без каталожного нуль-пункта (VSP/CSV) не может быть выгружена как STD в AAVSO.",
            }
        eff_filt = str(filter_code or ("V" if transformed else "TG")).strip().upper() or "TG"
        if transformed and eff_filt == "TG":
            eff_filt = "V"
        eff_trans = "YES" if transformed else "NO"
        eff_mtype = "DIF" if uncalibrated_differential else (str(mtype or "STD").strip().upper() or "STD")

        detected_delim = cls.detect_csv_delimiter(csv_text)
        try:
            col_map, data_rows, _has_header = parse_seestar_csv_header_and_rows(
                csv_text,
                lambda ln: cls._split_dirty_csv_line(ln) if detected_delim == "," else cls.split_csv_row(ln, detected_delim),
            )
        except SeestarCsvSchemaError as schema_err:
            return {
                "ok": False,
                "errorCode": "UNKNOWN_CSV_SCHEMA",
                "error": str(schema_err),
                "missingColumns": schema_err.missing_columns,
            }

        # Resolve optional derived fields without changing the existing CSV schema aliases.
        first_line = next((ln for ln in csv_text.splitlines() if ln.strip() and not ln.startswith("#")), "")
        header_fields = cls.split_csv_row(first_line, detected_delim)
        normalized_headers = {str(v).strip().lower().replace("_", " "): i for i,v in enumerate(header_fields)}
        source_col = normalized_headers.get("source")
        mid_col = normalized_headers.get("jd mid", normalized_headers.get("exp mid(jd)"))
        if strict and dataset_source == "fits_pro" and source_col is None:
            return {"ok":False,"errorCode":"FITS_PROVENANCE_REQUIRED","error":"FITS CSV source column missing"}
        if strict and dataset_source == "seestar_per_frame" and (source_col is None or any(
            len(cols) <= source_col or str(cols[source_col]).strip() != "SEESTAR_PAIRED_CSV" for _, cols in data_rows
        )):
            return {"ok":False,"errorCode":"SOURCE_MISMATCH","error":"Expected backend-recalibrated SEESTAR_PAIRED_CSV rows"}
        if not strict and source_col is not None and any(len(cols) > source_col and str(cols[source_col]).upper().startswith("FITS_") for _,cols in data_rows):
            return {"ok":False,"errorCode":"FITS_PROVENANCE_REQUIRED","error":"FITS data requires the source-aware export adapter"}

        prof = cls.get_scope_profile(scope_model)
        canonical_target = cls.normalize_star_for_vsp(catalog_star or starid_ui)

        out_lines = [
            "#TYPE=EXTENDED",
            f"#OBSCODE={obs_clean}",
            f"#SOFTWARE={prof['name']}",
            "#DELIM=,",
            "#DATE=JD",
            "#OBSTYPE=CCD",
            "#STARID,DATE,MAG,MERR,FILT,TRANS,MTYPE,CNAME,CMAG,KNAME,KMAG,AMASS,GROUP,CHART,NOTES",
        ]

        obs_validation = cls.validate_obscode(obs_clean)
        count = 0
        skipped = 0
        bad = 0
        dup_removed_count = 0
        rounding_warnings = 0
        empty_jd_end_warnings = 0
        invalid_time_order_count = 0
        exp_duration_mismatch_count = 0
        first_utc = None
        first_raw_star = None
        diffs = []
        removed_old_summary = []
        timing_warnings: List[str] = []

        # [RU] Загружаем реально сконвертированные точки из Converted_Photometry_Storage (без эвристики «старых ночей»!)
        # [EN] Load genuinely converted points from Converted_Photometry_Storage (NO silent old-night heuristic!)
        existing_db_jds: Dict[Tuple[str,str,str,str], List[float]] = {}
        storage_load_warning = ""
        try:
            _db = AavsoNativeAndStorageService.load_storage_db()
            for _pt in _db.get("points", []):
                if _pt.get("jd") is not None:
                    if not canonical_target or cls.are_same_star(_pt.get("star"), canonical_target):
                        key = (archive_band_value(_pt.get("band", _pt.get("filt", _pt.get("filter")))), str(_pt.get("obscode", "")).upper(), str(_pt.get("scope", "S50")).upper(), str(_pt.get("source", "legacy")))
                        existing_db_jds.setdefault(key, []).append(float(_pt["jd"]))
            for values in existing_db_jds.values():
                values.sort()
        except Exception as db_exc:
            storage_load_warning = f"Не удалось прочитать локальную базу Converted_Photometry_Storage: {db_exc}"
            try:
                AstroLabDiagnosticLogger.log_exception("STORAGE_LOAD_ERR", storage_load_warning, db_exc)
            except Exception as _bg_exc:
                try:
                    AstroLabDiagnosticLogger.log_exception("BACKEND_HANDLED_ERR", "Handled backend exception", _bg_exc)
                except Exception:
                    pass

        # [RU] Первый проход: собираем валидные целевые строки (для разбивки на ночи и скользящего 3σ MAD)
        # [EN] Pass 1: gather valid target rows for multi-night session metadata & rolling 3-sigma MAD
        from decimal import Decimal, ROUND_HALF_UP, InvalidOperation
        parsed_candidates: List[Dict[str, Any]] = []
        for line_no, cols in data_rows:
            if get_col(cols, col_map, "type").lower() != "non-reference star":
                skipped += 1
                continue
            try:
                row_star = get_col(cols, col_map, "name")
                safe_field(row_star, allow_na=False)
                if canonical_target and not cls.are_same_star(row_star, canonical_target):
                    return {"ok": False, "errorCode": "CRITICAL_MISMATCH", "error": f"Row {line_no}: target identity differs from selected target", "mismatchReasons": [row_star]}
                if simbad_loaded and catalog_star and catalog_ra is not None and catalog_dec is not None:
                    try:
                        separation = angular_separation_deg(get_col(cols, col_map, "ra"), get_col(cols, col_map, "dec"), catalog_ra, catalog_dec)
                    except (ValueError, TypeError):
                        return {"ok":False,"errorCode":"CRITICAL_MISMATCH","error":f"Row {line_no}: missing or invalid coordinates"}
                    if separation > CRITICAL_COORD_DIFF_DEG:
                        return {"ok": False, "errorCode": "CRITICAL_MISMATCH", "error": f"Row {line_no}: target angular separation {separation:.5f}° exceeds {CRITICAL_COORD_DIFF_DEG}°"}
                mag_raw = get_col(cols, col_map, "mag")
                err_raw = get_col(cols, col_map, "merr")
                mag_orig = float(mag_raw.replace(",", "."))
                err_orig = float(err_raw.replace(",", "."))
                if (
                    math.isnan(mag_orig) or math.isnan(err_orig)
                    or math.isinf(mag_orig) or math.isinf(err_orig)
                    or err_orig <= 0.0 or err_orig >= 1.0
                ):
                    bad += 1
                    continue

                jd_start_str = get_col(cols, col_map, "jd_start").replace(",", ".")
                jd_end_raw = get_col(cols, col_map, "jd_end").replace(",", ".")
                jd_start = float(jd_start_str)
                jd_end_opt = float(jd_end_raw) if jd_end_raw else None

                exp_raw = get_col(cols, col_map, "exp")
                exp_sec_val = None
                try:
                    _ev = float(exp_raw.lower().replace("s", "").replace(",", "."))
                    if math.isfinite(_ev) and _ev > 0:
                        exp_sec_val = _ev
                except (TypeError, ValueError):
                    exp_sec_val = None

                t_check = validate_frame_timing(jd_start, jd_end_opt, exp_sec_val)
                if not t_check["valid"]:
                    if t_check["reason"] == "jd_end_before_jd_start":
                        invalid_time_order_count += 1
                    bad += 1
                    continue
                if t_check["emptyEnd"]:
                    empty_jd_end_warnings += 1
                if t_check["expMismatch"]:
                    exp_duration_mismatch_count += 1

                jd_end_eff = t_check["jdEndEffective"]
                try:
                    jd_mid_dec = (
                        (Decimal(str(jd_start)) + Decimal(str(jd_end_eff))) / Decimal("2")
                    ).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
                except (InvalidOperation, ValueError):
                    bad += 1
                    continue

                row_fields = (eff_filt, eff_trans, eff_mtype, "ENSEMBLE", "na", "na", "na", str(chart or "na").strip() or "na")
                row_source = "legacy" if not strict else dataset_source
                row_meta = None
                if strict and dataset_source == "fits_pro":
                    try:
                        if mid_col is not None and mid_col < len(cols) and str(cols[mid_col]).strip():
                            explicit_mid = finite_number(cols[mid_col]);
                            if not jd_start - 1e-6 <= explicit_mid <= jd_end_eff + 1e-6:
                                raise ValueError("FITS weighted midpoint outside exposure interval")
                            jd_mid_dec = Decimal(str(explicit_mid)).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
                        candidates = [m for k in (round(float(jd_mid_dec) + d, 6) for d in (0,-1e-6,1e-6)) if (m := meta_index.get(k)) is not None and abs(float(m["jd_mid"])-float(jd_mid_dec)) <= 1e-6]
                        if len(candidates) != 1:
                            raise ValueError("FITS metadata missing or ambiguous for CSV observation")
                        row_meta = candidates[0]
                        row_source = str(row_meta.get("source", ""))
                        csv_source = str(cols[source_col]).strip() if source_col is not None and source_col < len(cols) else ""
                        if not csv_source:
                            raise ValueError("FITS row missing source")
                        row_fields = check_fits_metadata(row_meta, cls.are_same_star, catalog_star, catalog_ra, catalog_dec, mag_orig, err_orig, float(jd_mid_dec), jd_start, jd_end_eff, CRITICAL_COORD_DIFF_DEG, csv_source)
                    except (TypeError, ValueError, KeyError) as exc:
                        return {"ok": False,"errorCode":"FITS_PROVENANCE_INVALID","error":f"Row {line_no}: {exc}"}
                elif strict and dataset_source == "seestar_per_frame":
                    try:
                        refs = finite_number(get_col(cols, col_map, "ref_stars"))
                        if mid_col is None or mid_col >= len(cols) or abs(finite_number(cols[mid_col]) - float(jd_mid_dec)) > 1.1e-6:
                            raise ValueError("backend recalculated midpoint differs from exposure interval")
                        if refs < 3 or exp_sec_val is None:
                            raise ValueError("fewer than three usable reference stars or missing exposure")
                        if mag_orig < compute_saturation_threshold(scope_model, exp_sec_val):
                            raise ValueError("target brightness exceeds model-based saturation guard; inspect FITS instead")
                        if t_check["expMismatch"] or (not jd_end_raw and exp_sec_val is None):
                            raise ValueError("invalid or inconsistent exposure timing")
                    except (ValueError, TypeError) as exc:
                        return {"ok": False, "errorCode": "QUALITY_GATE", "error": f"Row {line_no}: {exc}"}
                parsed_candidates.append({
                    "row_fields": row_fields, "row_source": row_source, "row_meta": row_meta,
                    "line_no": line_no,
                    "cols": cols,
                    "mag_orig": mag_orig,
                    "err_orig": err_orig,
                    "mag_raw": mag_raw,
                    "err_raw": err_raw,
                    "jd_start_str": jd_start_str,
                    "jd_end_str": jd_end_raw or jd_start_str,
                    "jd_mid": str(jd_mid_dec),
                    "jd_mid_float": float(jd_mid_dec),
                })
            except (TypeError, ValueError):
                bad += 1

        if dataset_source == "fits_pro" and (bad or len(parsed_candidates) != len(meta_index)):
            return {"ok":False,"errorCode":"FITS_PROVENANCE_INVALID","error":"FITS export rows and metadata must match one-to-one; invalid rows cannot be silently ignored"}

        # [RU] Группировка по ночам (ΔJD > 0.35 сут) — только для информирования и явного выбора пользователя
        # [EN] Group into observing nights (ΔJD > 0.35d) strictly for metadata & explicit user selection
        sessions_meta: List[Dict[str, Any]] = []
        row_session_idx: Dict[int, int] = {}
        if parsed_candidates:
            indexed_sorted = sorted(enumerate(parsed_candidates), key=lambda kv: kv[1]["jd_mid_float"])
            sess_groups: List[List[int]] = [[indexed_sorted[0][0]]]
            for _k in range(1, len(indexed_sorted)):
                prev_jd = parsed_candidates[indexed_sorted[_k - 1][0]]["jd_mid_float"]
                cur_jd = parsed_candidates[indexed_sorted[_k][0]]["jd_mid_float"]
                if cur_jd - prev_jd > 0.35:
                    sess_groups.append([indexed_sorted[_k][0]])
                else:
                    sess_groups[-1].append(indexed_sorted[_k][0])
            for s_idx, grp in enumerate(sess_groups):
                jds_g = [parsed_candidates[i]["jd_mid_float"] for i in grp]
                first_u = get_col(parsed_candidates[grp[0]]["cols"], col_map, "utc")
                date_label = first_u.split(" ")[0] if first_u else f"Night {s_idx + 1}"
                sessions_meta.append({
                    "index": s_idx,
                    "date": date_label,
                    "count": len(grp),
                    "jdMin": round(min(jds_g), 6),
                    "jdMax": round(max(jds_g), 6),
                })
                for i in grp:
                    row_session_idx[i] = s_idx

        selected_sessions_set = set(selected_sessions) if selected_sessions is not None else None

        # [RU] Скользящий 3σ MAD (отключён по умолчанию; если включён пользователем — удаляет только локальные выбросы)
        # [EN] Rolling 3-sigma MAD (OFF by default; when explicitly enabled, removes only local single-frame spikes)
        _mad_info = (
            cls.detect_mad_3sigma_outliers([r["mag_orig"] for r in parsed_candidates])
            if clip_outliers_3sigma
            else {"count": 0, "indices": set(), "median": None, "limit": None, "method": "rolling_mad_3sigma"}
        )
        _clipped_3sigma_count = 0
        seen_in_file_jds = set()
        observation_points = []

        for cand_idx, item in enumerate(parsed_candidates):
            cols = item["cols"]
            mag_orig = item["mag_orig"]
            err_orig = item["err_orig"]
            jd_mid = item["jd_mid"]
            jd_mid_float = item["jd_mid_float"]

            if selected_sessions_set is not None and row_session_idx.get(cand_idx) not in selected_sessions_set:
                skipped += 1
                continue

            if clip_outliers_3sigma and cand_idx in _mad_info.get("indices", set()):
                _clipped_3sigma_count += 1
                continue

            mag_conv = round(mag_orig, 4)
            err_conv = round(err_orig, 4)
            if abs(mag_orig - mag_conv) > 0.0001 or abs(err_orig - err_conv) > 0.0001:
                rounding_warnings += 1

            # [RU] Дедупликация СТРОГО по дублям внутри файла и реальной базе Converted_Photometry_Storage
            # [EN] Deduplication STRICTLY against in-file duplicates and real Converted_Photometry_Storage records
            band, trans, measurement_type, comp_name, comp_mag, check_name, check_mag, obs_chart = item["row_fields"]
            key = (band.upper(), obs_clean, str(scope_model or "S50").upper(), str(item["row_source"]))
            is_dup = (key, jd_mid) in seen_in_file_jds
            seen_in_file_jds.add((key, jd_mid))
            db_vals = existing_db_jds.get(key, [])
            # Preserve historical 1.73 s duplicate tolerance per observation identity.
            if not is_dup and db_vals:
                idx = bisect.bisect_left(db_vals, jd_mid_float - 0.00002)
                is_dup = idx < len(db_vals) and abs(db_vals[idx] - jd_mid_float) <= 0.00002

            if is_dup:
                dup_removed_count += 1
                skipped += 1
                removed_old_summary.append({"utc": get_col(cols, col_map, "utc"), "jd": jd_mid})
                continue

            utc_val = get_col(cols, col_map, "utc")
            raw_star = get_col(cols, col_map, "name")
            if not first_utc:
                first_utc = utc_val
            if not first_raw_star:
                first_raw_star = raw_star

            ra_col = get_col(cols, col_map, "ra")
            dec_col = get_col(cols, col_map, "dec")
            ra_final = str(catalog_ra if strict else (ra_ui or ra_col)).strip()
            dec_final = str(catalog_dec if strict else (dec_ui or dec_col)).strip()
            star_final = canonical_target or cls.normalize_star_for_vsp(raw_star)

            amass_str = "na"
            if calc_amass and site_lat is not None and site_lon is not None:
                try:
                    amass_str = cls.compute_airmass_pickering(
                        jd_mid_float,
                        float(ra_final) if ra_final else None,
                        float(dec_final) if dec_final else None,
                        float(site_lat),
                        float(site_lon),
                    )
                except (TypeError, ValueError):
                    amass_str = "na"

            notes = cls.build_safe_aavso_notes(
                utc_val=utc_val,
                exp_val=get_col(cols, col_map, "exp"),
                snr_val=get_col(cols, col_map, "snr"),
                ref_stars=get_col(cols, col_map, "ref_stars"),
                raw_mag=item["mag_raw"],
                raw_err=item["err_raw"],
                ra_val=ra_final,
                dec_val=dec_final,
                x_val=get_col(cols, col_map, "x"),
                y_val=get_col(cols, col_map, "y"),
                max_len=cls.MAX_AAVSO_NOTES_LEN,
            )
            # Append optional future firmware fields if present in CSV headers
            stack_val = get_col(cols, col_map, "stack_frames")
            lp_val = get_col(cols, col_map, "lp_filter")
            extra_notes = []
            if stack_val:
                extra_notes.append(f"Stack={stack_val}")
            if lp_val:
                extra_notes.append(f"LP={lp_val}")
                if str(lp_val).strip().lower() not in ("0", "false", "off", "no", "none", "ir", "ircut"):
                    extra_notes.append("WARN_DUALBAND_LP_NOT_TG")
            if extra_notes:
                cand_notes = notes + "|" + "|".join(extra_notes)
                if len(cand_notes) <= cls.MAX_AAVSO_NOTES_LEN:
                    notes = cand_notes

            if strict:
                # State the provenance without calling empirical CSV recalibration a detector-linearity proof.
                src_note = "SRC=" + item["row_source"]
                notes = (src_note + "|" + notes)[:cls.MAX_AAVSO_NOTES_LEN]
            out_lines.append(",".join([
                star_final, jd_mid, f"{mag_conv:.4f}", f"{err_conv:.4f}",
                band, trans, measurement_type, comp_name, comp_mag, check_name, check_mag,
                amass_str, "na", obs_chart, notes,
            ]))
            observation_points.append({"star": star_final, "jd": jd_mid_float, "mag": mag_conv,
                "merr": err_conv, "band": band, "obscode": obs_clean, "scope": scope_model,
                "utc": utc_val, "source": item["row_source"], "transformed": trans == "YES", "mtype": measurement_type,
                "provenance": item["row_meta"], "status": "converted_not_submitted"})

            diffs.append({
                "rowNum": item["line_no"],
                "origStarId": raw_star,
                "newStarId": star_final,
                "origMag": mag_orig,
                "newMag": mag_conv,
                "origMerr": err_orig,
                "newMerr": err_conv,
                "origJd": f"{item['jd_start_str']} / {item['jd_end_str']}",
                "newJd": jd_mid,
                "origRa": ra_col,
                "newRa": ra_final,
                "origDec": dec_col,
                "newDec": dec_final,
            })
            count += 1

        if empty_jd_end_warnings > 0:
            timing_warnings.append(
                f"У {empty_jd_end_warnings} строк отсутствует EXP end(JD) — восстановлен конец по длительности экспозиции, если она известна."
            )
        if invalid_time_order_count > 0:
            timing_warnings.append(
                f"Отбраковано {invalid_time_order_count} строк с нарушенным порядком времени (jd_end < jd_start)."
            )
        if exp_duration_mismatch_count > 0:
            timing_warnings.append(
                f"У {exp_duration_mismatch_count} строк интервал (jd_end - jd_start) расходится с заявленной выдержкой EXP."
            )

        if count == 0:
            return {
                "ok": False,
                "errorCode": "NO_DATA_ROWS",
                "duplicateRemovedCount": dup_removed_count,
                "error": "Нет целевых строк измерений Non-reference star",
                "timingWarnings": timing_warnings,
                "invalidTimeOrderCount": invalid_time_order_count,
            }

        date_part = (first_utc or "session").replace(".", "-").replace(" ", "_").replace(":", "-")
        safe_star = (canonical_target or first_raw_star or "SEESTAR").replace(" ", "_")
        suggested_name = f"{safe_star}_{date_part}_{count}pts_Seestar.csv"
        final_content_str = "\n".join(out_lines) + "\n"

        storage_saved = False
        storage_save_warning = storage_load_warning
        try:
            if strict:
                validation = cls.verify_converted_aavso_file(final_content_str)
                if not validation.get("valid"):
                    return {"ok":False,"errorCode":"INVALID_EXPORT","error":"Generated AAVSO Extended file failed validation","issues":validation.get("issues",[])}
            save_res = AavsoNativeAndStorageService.save_converted_session(
                star_name=canonical_target or first_raw_star or starid_ui,
                obscode=obs_clean,
                scope_model=scope_model,
                file_name=suggested_name,
                aavso_csv_content=final_content_str,
                points=observation_points,
            ) if save_to_history else None
            storage_saved = bool(save_res and save_res.get("ok"))
            if isinstance(save_res, dict) and save_res.get("ok") is False:
                storage_saved = False
                msg = save_res.get("error") or "Неизвестная ошибка записи"
                storage_save_warning = f"Не удалось сохранить сессию в «Мои наблюдения»: {msg}"
        except Exception as save_exc:
            storage_saved = False
            storage_save_warning = f"Не удалось сохранить сессию в «Мои наблюдения» (дедупликация может не сработать): {save_exc}"
            try:
                AstroLabDiagnosticLogger.log_exception("STORAGE_SAVE_ERR", storage_save_warning, save_exc)
            except Exception as _bg_exc:
                try:
                    AstroLabDiagnosticLogger.log_exception("BACKEND_HANDLED_ERR", "Handled backend exception", _bg_exc)
                except Exception:
                    pass

        return {
            "ok": True,
            "fileName": suggested_name,
            "content": final_content_str,
            "count": count,
            "skipped": skipped,
            "duplicateRemovedCount": dup_removed_count,
            "duplicateRemovedRecords": removed_old_summary,
            "clippedOutliersCount": _clipped_3sigma_count,
            "outlierMethod": "rolling_mad_3sigma",
            "bad": bad,
            "roundingWarnings": rounding_warnings,
            "emptyJdEndWarnings": empty_jd_end_warnings,
            "invalidTimeOrderCount": invalid_time_order_count,
            "expDurationMismatchCount": exp_duration_mismatch_count,
            "timingWarnings": timing_warnings,
            "sessions": sessions_meta,
            "storageSaved": storage_saved,
            "storagePending": not save_to_history,
            "observationPoints": observation_points,
            "storageSaveWarning": storage_save_warning,
            "obscodeFormatWarning": obs_validation.get("warning", ""),
            "canonicalStar": canonical_target or first_raw_star,
            "firstRawStar": first_raw_star,
            "firstUtc": first_utc,
            "diffs": diffs,
        }

    @classmethod
    def verify_converted_aavso_file(cls, file_content: str) -> Dict[str, Any]:
        """Structural Extended CSV validation. It cannot certify scientific provenance."""
        issues: List[str] = []
        if not isinstance(file_content,str):
            return {"valid":False,"rowsCount":0,"issues":["Expected text file"]}
        if is_private_webobs_preview(file_content):
            return {"valid":False,"rowsCount":0,"issues":["WEBOBS_PREVIEW_ONLY"]}
        headers={}; data_rows=[]
        for raw in file_content.splitlines():
            line=raw.strip()
            if not line: continue
            if line.startswith("#"):
                if "=" in line:
                    name,val=line[1:].split("=",1); key=name.upper()
                    if key in headers and headers[key]!=val:
                        issues.append(f"Conflicting #{key} headers")
                    headers[key]=val.strip()
            else: data_rows.append(line)
        for key,expected in {"TYPE":"EXTENDED","DELIM":",","DATE":"JD","OBSTYPE":"CCD"}.items():
            if headers.get(key,"").upper()!=expected:
                issues.append(f"Required #{key}={expected}")
        try: safe_field(headers.get("OBSCODE"),allow_na=False,max_length=32)
        except ValueError: issues.append("Missing or invalid #OBSCODE")
        if not data_rows: issues.append("No observation rows")
        row_errors=0
        for i,line in enumerate(data_rows,1):
            try:
                cols=next(_csv.reader([line],strict=True))
                if len(cols)!=15:
                    raise ValueError(f"expected 15 columns, got {len(cols)}")
                star,jd,mag,merr,band,trans,mtype,cname,cmag,kname,kmag,amass,group,chart,notes=cols
                safe_field(star,allow_na=False)
                if finite_number(jd)<2400000: raise ValueError("JD below supported range")
                upper=mag.startswith("<")
                finite_number(mag[1:] if upper else mag)
                if not (upper and merr.lower()=="na") and not 0<finite_number(merr)<1:
                    raise ValueError("MERR must be positive, <1 for this app")
                if not band or not re.fullmatch(r"[A-Z0-9]+",band.upper()) or band.upper() in {"NA","UNKNOWN"}:
                    raise ValueError("invalid or missing FILT")
                if trans.upper() not in {"YES","NO"} or mtype.upper() not in {"STD","DIF"}:
                    raise ValueError("invalid TRANS or MTYPE")
                safe_field(cname,allow_na=False);safe_field(cmag)
                if cname.upper()=="ENSEMBLE":
                    if cmag.lower()!="na": raise ValueError("ENSEMBLE CMAG must be na")
                else:
                    finite_number(cmag)
                if (kname.lower()=="na")!=(kmag.lower()=="na"):
                    raise ValueError("KNAME/KMAG must both be provided or both na")
                if kname.lower()!="na": safe_field(kname,allow_na=False);finite_number(kmag)
                if amass.lower()!="na" and finite_number(amass)<1:raise ValueError("invalid AMASS")
                safe_field(group);safe_field(chart);safe_field(notes,max_length=150)
            except (TypeError,ValueError,StopIteration,_csv.Error) as exc:
                row_errors+=1
                if row_errors<=10: issues.append(f"Row {i}: {exc}")
        if row_errors>10:issues.append(f"{row_errors-10} additional invalid rows")
        return {"valid":not issues,"rowsCount":len(data_rows),"obscode":headers.get("OBSCODE", ""),"obstype":headers.get("OBSTYPE", ""),"issues":issues}




# ==============================================================================
# 5. НАТИВНАЯ ИНТЕГРАЦИЯ С AAVSO (VSX, VSP, AID LIGHT CURVE, TARGET TOOL)
#    И ХРАНИЛИЩЕ ИСТОРИИ КОНВЕРТАЦИЙ В ПАПКЕ ПРОГРАММЫ (Converted_Photometry_Storage)
# ==============================================================================
import csv as _csv
import io as _io
import xml.etree.ElementTree as _ET


def get_program_converted_storage_dir() -> str:
    """User data lives outside installed/compiled source; migrate legacy data once."""
    override = os.environ.get("ASTROLAB_STORAGE_DIR")
    appdata = os.environ.get("APPDATA") or os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
    target = os.path.abspath(override or os.path.join(appdata, "Seestar_AstroLab", "Converted_Photometry_Storage"))
    os.makedirs(os.path.join(target, "sessions"), exist_ok=True)
    dst = os.path.join(target, "user_converted_photometry_db.json")
    if not os.path.exists(dst):
        with _STORAGE_INIT_LOCK:
            if not os.path.exists(dst):
                # Preserve real legacy histories from previous installed versions, never overwrite current data.
                candidates = []
                if getattr(os.sys, "frozen", False):
                    candidates.append(os.path.dirname(os.path.abspath(os.sys.executable)))
                else:
                    candidates.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                for base in ([] if override else candidates):
                    legacy = os.path.join(base, "Converted_Photometry_Storage")
                    legacy_db = os.path.join(legacy, "user_converted_photometry_db.json")
                    if legacy != target and os.path.isfile(legacy_db):
                        with open(legacy_db, encoding="utf-8") as f:
                            data = json.load(f)
                        if not isinstance(data, dict):
                            raise ValueError("Legacy observation database is invalid; preserved in place")
                        if data.get("sessions") or data.get("points"):
                            src_sessions = os.path.join(legacy, "sessions")
                            if os.path.isdir(src_sessions):
                                shutil.copytree(src_sessions, os.path.join(target, "sessions"), dirs_exist_ok=True)
                            atomic_write_json(dst, data)
                            break
                if not os.path.exists(dst):
                    atomic_write_json(dst, {"version": APP_VERSION, "sessions": [], "points": []})
    return target


_STORAGE_INIT_LOCK = threading.Lock()


def archive_band_value(raw):
    value = str(raw if raw is not None else "").strip().upper()
    if value in {"", "/", "-", "NA", "N/A", "NONE", "NULL", "UNDEFINED"}:
        return "UNKNOWN"
    if value in {"VISUAL", "VIS."}:
        return "VIS"
    return value[:-1] if value.endswith(".") else value


class AavsoNativeAndStorageService:
    """
    Отвечает за:
    1. Сохранение и чтение всех ранее сконвертированных пользователем данных
       в отдельном разделе папки с программой (`Converted_Photometry_Storage/`).
    2. Загрузку данных о звёздах и срочных запросах напрямую из AAVSO (VSX, VSP,
       REST API v2, Target Tool API, VizieR B/vsx/vsx) вместо SIMBAD.
    3. Загрузку уже известной кривой блеска из базы AAVSO AID (с разделением на
       вклад пользователя и данные других участников AAVSO).
    4. Строгий запрет на выдумывание данных: если данных в базе AAVSO или в
       локальном хранилище нет, возвращает явный статус ошибки без генерации фейковых точек.
    """
    # Windows atomic replacement fails while another thread has the database
    # open for reading. Serialize all database reads with existing writers.
    # Writers already call load_storage_db() while holding this same lock.
    _lock = threading.RLock()
    _journal_undo = {}

    @classmethod
    def get_storage_db_path(cls) -> str:
        st_dir = get_program_converted_storage_dir()
        return os.path.join(st_dir, "user_converted_photometry_db.json")

    @classmethod
    def load_storage_db(cls) -> Dict[str, Any]:
        with cls._lock:
            db_path = cls.get_storage_db_path()
            if not os.path.exists(db_path):
                return {"version": APP_VERSION, "sessions": [], "points": []}
            with open(db_path, encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict) or not isinstance(data.get("sessions"), list) or not isinstance(data.get("points"), list):
                raise ValueError("Observation database is malformed; preserved without overwriting")
            return data

    @staticmethod
    def _point_key(pt: Dict[str, Any]) -> Tuple:
        return (PhotometryBackendEngine.get_canonical_star_key(pt.get("star")), round(finite_number(pt.get("jd")), 6),
                archive_band_value(pt.get("band", pt.get("filt", pt.get("filter")))), str(pt.get("obscode", "")).upper(), str(pt.get("scope", "S50")).upper(), str(pt.get("source", "legacy")))

    @staticmethod
    def _legacy_import_key(pt: Dict[str, Any]) -> Optional[Tuple]:
        """Match local archive identity, not filename/source or submission status."""
        try:
            star = PhotometryBackendEngine.get_canonical_star_key(pt.get("star"))
            jd = finite_number(pt.get("jd"))
            if not star or jd < 2400000:
                return None
            mtype = str(pt.get("mtype") or pt.get("mag_type") or pt.get("magnitude_type") or "UNKNOWN").strip().upper()
            return (star, round(jd, 6), archive_band_value(pt.get("band", pt.get("filt", pt.get("filter")))),
                    "DIF" if mtype == "DIFF" else mtype, str(pt.get("obscode") or "").strip().upper())
        except (TypeError, ValueError, AttributeError):
            return None

    @staticmethod
    def _parse_legacy_import(content: str, file_name: str) -> Tuple[List[Dict[str, Any]], int]:
        """Keep measured values/unknown uncertainty; no scientific export or submission assertion."""
        lines = content.lstrip("\ufeff").splitlines()
        labels = {}
        for line in lines:
            if line.strip().startswith("#") and "=" in line:
                key, value = line.strip()[1:].split("=", 1)
                labels[key.strip().upper()] = value.strip()
        extended = labels.get("TYPE", "").upper() == "EXTENDED"
        delimiter = labels.get("DELIM")
        if delimiter not in (",", ";", "\t"):
            delimiter = None
        raw_rows = []
        for line in lines:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            if line.lower().startswith("refdata:"):
                break
            sep = delimiter or (";" if line.count(";") > line.count(",") else ",")
            raw_rows.append(next(_csv.reader([line], delimiter=sep, strict=True)))
        if not raw_rows:
            return [], 0
        norm = lambda value: re.sub(r"\s+", " ", str(value or "").strip().lstrip("\ufeff").lower())
        headers = [norm(v) for v in raw_rows[0]]
        aliases = {
            "name": ("name","star","starid","object","target"),
            "type": ("type","star type","role"),
            "mag": ("mag(obs)","mag","magnitude","obs mag"),
            "merr": ("mag(err)","merr","mag err","error","mag_err"),
            "jd_start": ("exp start(jd)","jd start","jd_start","jd"),
            "jd_end": ("exp end(jd)","jd end","jd_end"),
            "band": ("band","filter"),"mtype": ("mtype","magnitude type"),
            "utc": ("exp start","utc","start time","date-obs"),
            "ref": ("valid reference stars","ref stars","refstars","comparison stars"),
            "x": ("x axis","x","x_pos","x(px)"),"y": ("y axis","y","y_pos","y(px)"),
            "exp": ("exp","exposure","exptime","exp(s)")
        }
        col = {k:next((i for i,h in enumerate(headers) if h in values),None) for k,values in aliases.items()}
        seestar_header = not extended and all(col[k] is not None for k in ("name","type","mag","merr","jd_start"))
        headerless_native = not extended and len(raw_rows[0]) >= 19 and norm(raw_rows[0][1]) in ("non-reference star","reference star")
        native = seestar_header or headerless_native
        if seestar_header:
            raw_rows = raw_rows[1:]
        elif headerless_native:
            col = dict(name=0,type=1,mag=6,merr=7,jd_start=12,jd_end=15,utc=11,ref=4,x=8,y=9,exp=10,band=None,mtype=None)
        elif not extended and len(headers) >= 4 and headers[0] in aliases["name"] and headers[1] in ("jd","date","jd mid","jd_mid"):
            raw_rows = raw_rows[1:]
        obs = labels.get("OBSCODE","").strip().upper()
        digest = hashlib.sha256(content.encode("utf-8")).hexdigest()
        points, skipped = [], 0
        def number(value):
            if not str(value or "").strip():
                raise ValueError("missing number")
            return finite_number(str(value).strip().replace(",","."))
        def known_star(value):
            return bool(value and not re.fullmatch(r"unknown(?: star)?|undefined|null|na|n/a|[-/]+",value,re.I)
                        and not re.search(r"\[LAB/unverified\]",value,re.I))
        for row in raw_rows:
            def at(key):
                j = col.get(key)
                return str(row[j]).strip() if j is not None and j < len(row) else ""
            try:
                if native:
                    if norm(at("type")) == "reference star":
                        continue
                    if norm(at("type")) != "non-reference star":
                        raise ValueError("not a measured row")
                    star=at("name")
                    mag=number(at("mag"))
                    start=number(at("jd_start")); end=number(at("jd_end")) if at("jd_end") else start
                    if end < start:
                        raise ValueError("invalid exposure interval")
                    jd=(start+end)/2
                    native_shape=all(col.get(k) is not None for k in ("ref","x","y","exp","jd_end"))
                    band=archive_band_value(at("band") if col.get("band") is not None else "TG" if native_shape else None)
                    raw_merr=at("merr");mtype=at("mtype") or "UNKNOWN";utc=at("utc");scale="JD_UTC"
                else:
                    if len(row)<4:
                        raise ValueError("short row")
                    star=str(row[0]).strip();jd=number(row[1]);mag=number(row[2]);raw_merr=str(row[3]).strip()
                    band=archive_band_value(row[4] if len(row)>4 else None)
                    mtype=(str(row[6]).strip() or "UNKNOWN") if extended and len(row)>6 else "UNKNOWN";utc=""
                    scale="JD_UTC" if extended and labels.get("DATE","").upper()=="JD" else "UNKNOWN"
                if not known_star(star) or jd<2400000:
                    raise ValueError("unknown target or invalid JD")
                try:
                    merr=number(raw_merr)
                    if merr<=0:merr=None
                except (TypeError, ValueError):
                    merr=None
                points.append({"star":star,"jd":round(jd,6),"mag":round(mag,4),"merr":merr,
                    "band":band,"mtype":mtype,"time_scale":scale,"obscode":obs,"utc":utc,"fileName":file_name,
                    "uncertainty_source":"missing" if merr is None else "source_file","raw_merr":raw_merr,
                    "source":"legacy_import","source_sha256":digest,"status":"imported_locally","submissionStatus":"unknown"})
            except (TypeError, ValueError, IndexError):
                skipped+=1
        return points, skipped

    @classmethod
    def import_legacy_archive(cls, content: str, file_name: str) -> Dict[str, Any]:
        """Append locally selected measurements atomically to the authoritative native archive."""
        if not isinstance(content,str) or not content.strip() or not isinstance(file_name,str):
            return {"ok":False,"errorCode":"INVALID_CONTENT"}
        if is_private_webobs_preview(content,file_name) or "WEBOBS_PREVIEW_ONLY" in content.upper() or "WEBOBS_PREVIEW_ONLY" in file_name.upper():
            return {"ok":False,"errorCode":"WEBOBS_PREVIEW_ONLY"}
        safe_name=re.sub(r'[<>:"/\\|?*\x00-\x1f]+',"_",file_name.strip())[:200]
        try:
            points,skipped=cls._parse_legacy_import(content,safe_name)
        except (TypeError, ValueError, _csv.Error):
            return {"ok":False,"errorCode":"INVALID_CONTENT"}
        if not points:
            return {"ok":False,"errorCode":"NO_VALID_MEASUREMENTS","skipped":skipped}
        try:
            with cls._lock:
                db=cls.load_storage_db()
                seen={key for pt in db["points"] if (key:=cls._legacy_import_key(pt)) is not None}
                added=duplicates=0
                for pt in points:
                    key=cls._legacy_import_key(pt)
                    if key is None:
                        skipped+=1
                    elif key in seen:
                        duplicates+=1
                    else:
                        seen.add(key);db["points"].append(pt);added+=1
                if added:
                    atomic_write_json(cls.get_storage_db_path(),db)
                return {"ok":True,"added":added,"duplicates":duplicates,"skipped":skipped,"db":db}
        except Exception as exc:
            AstroLabDiagnosticLogger.log_exception("LEGACY_IMPORT_FAILED","Local archive import failed; existing data preserved",exc)
            return {"ok":False,"errorCode":"STORAGE_WRITE_FAILED"}

    @classmethod
    def save_converted_session(cls, star_name: str, obscode: str, scope_model: str, file_name: str,
                               aavso_csv_content: str, points: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """Store CSV and history atomically per file; rollback a new CSV if DB commit fails.

        Observation identity includes band, observer, instrument and provenance.
        A record is converted, never a confirmation of AAVSO submission.
        """
        if is_private_webobs_preview(aavso_csv_content, file_name):
            return {"ok":False,"errorCode":"WEBOBS_PREVIEW_ONLY","error":"Private preview must not enter observation history"}
        new_csv_path = None
        try:
            canonical_star = PhotometryBackendEngine.normalize_star_for_vsp(star_name)
            if not canonical_star or not aavso_csv_content or not isinstance(aavso_csv_content, str):
                raise ValueError("Observation CSV and canonical star required")
            st_dir = get_program_converted_storage_dir()
            sessions_dir = os.path.join(st_dir, "sessions")
            os.makedirs(sessions_dir, exist_ok=True)
            safe_fname = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", str(file_name or "Seestar_AAVSO.csv").strip()).strip(" .")
            if not safe_fname or not safe_fname.lower().endswith(".csv") or len(safe_fname) > 200:
                raise ValueError("Invalid CSV filename")
            extracted_pts: List[Dict[str, Any]] = []
            candidate_points = points if isinstance(points, list) and points else []
            csv_points = []
            for ln in aavso_csv_content.splitlines():
                if not ln.strip() or ln.startswith("#"):
                    continue
                cols = next(_csv.reader([ln]))
                if len(cols) < 7 or cols[2].startswith("<"):
                    continue  # upper limits remain in report but do not masquerade as measured points
                src = "legacy"
                if len(cols) >= 15:
                    src_match = re.search(r'(?:^|\|)SRC=([^|]+)', cols[14])
                    if src_match:
                        src = src_match.group(1)
                csv_points.append({"star": cols[0], "jd": finite_number(cols[1]), "mag": finite_number(cols[2]), "merr": finite_number(cols[3]),
                                   "band": cols[4], "source": src, "transformed": cols[5]=="YES", "mtype": cols[6]})
            if not csv_points:
                raise ValueError("No valid measured observations to store")
            if candidate_points and len(candidate_points) != len(csv_points):
                raise ValueError("Observation metadata and CSV counts differ")
            for i, row in enumerate(csv_points):
                item = dict(candidate_points[i]) if candidate_points else dict(row)
                if not PhotometryBackendEngine.are_same_star(row["star"], canonical_star) or (candidate_points and not PhotometryBackendEngine.are_same_star(item.get("star"), row["star"])):
                    raise ValueError("History target differs from the CSV target")
                for k, tol in (("jd",1e-6),("mag",0.00006),("merr",0.00006)):
                    if abs(finite_number(item.get(k))-row[k]) > tol:
                        raise ValueError("History magnitude, uncertainty or time differs from the saved CSV")
                if str(item.get("band", "")).upper()!=str(row["band"]).upper():
                    raise ValueError("History filter differs from the CSV filter")
                if row["merr"] <= 0 or row["jd"] < 2400000:
                    raise ValueError("Invalid observation time or uncertainty")
                if item.get("source") and row["source"]!="legacy" and item["source"]!=row["source"]:
                    raise ValueError("History source differs from CSV provenance")
                extracted_pts.append({"star": canonical_star, "jd": round(row["jd"],6), "mag": round(row["mag"],4), "merr": round(row["merr"],4),
                                      "band": str(row["band"]).upper(), "uncertainty_source": "validated_csv", "source": item.get("source") or row["source"], "transformed": row["transformed"], "mtype": row["mtype"],
                                      "obscode": str(obscode or item.get("obscode") or "").strip().upper(), "scope": str(scope_model or "S50"),
                                      "utc": str(item.get("utc") or cls.jd_to_utc_str(row["jd"])), "status":"converted_not_submitted", "provenance": item.get("provenance")})
            content_hash = hashlib.sha256(aavso_csv_content.encode("utf-8")).hexdigest()
            now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
            with cls._lock:
                db = cls.load_storage_db()
                for sess in db["sessions"]:
                    if sess.get("sha256") == content_hash and sess.get("scope") == scope_model and sess.get("obscode") == str(obscode).upper():
                        return dict(cls.get_converted_history(canonical_star), sessionId=sess.get("id"))
                saved_csv_path = os.path.join(sessions_dir, safe_fname)
                if os.path.isdir(saved_csv_path):
                    raise OSError("CSV destination is a directory")
                if os.path.exists(saved_csv_path):
                    stem, ext = os.path.splitext(safe_fname)
                    safe_fname = f"{stem[:160]}-{uuid.uuid4().hex[:12]}{ext}"
                    saved_csv_path = os.path.join(sessions_dir, safe_fname)
                session_id = uuid.uuid4().hex
                existing_keys = {cls._point_key(pt) for pt in db["points"]}
                added_count = 0
                for pt in extracted_pts:
                    pt["fileName"] = safe_fname
                    pt["sessionId"] = session_id
                    pt["convertedAt"] = now_iso
                    key = cls._point_key(pt)
                    if key not in existing_keys:
                        db["points"].append(pt)
                        existing_keys.add(key)
                        added_count += 1
                db["sessions"].append({"id": session_id, "submissionStatus": "pending", "star": canonical_star, "obscode": str(obscode).upper(),
                    "scope": scope_model, "fileName": safe_fname, "savedPath": saved_csv_path, "sha256": content_hash,
                    "pointsCount": len(extracted_pts), "pointKeys": [list(cls._point_key(pt)) for pt in extracted_pts], "newUniquePointsAdded": added_count, "convertedAt": now_iso, "status":"converted_not_submitted"})
                atomic_write_text(saved_csv_path, aavso_csv_content)
                new_csv_path = saved_csv_path
                atomic_write_json(cls.get_storage_db_path(), db)
                new_csv_path = None
            return dict(cls.get_converted_history(canonical_star), sessionId=session_id)
        except Exception as exc:
            if new_csv_path and os.path.isfile(new_csv_path):
                try:
                    os.unlink(new_csv_path)
                except OSError:
                    pass  # reported below; never report success
            AstroLabDiagnosticLogger.log_exception("STORAGE_SAVE_ERR", "Failed to store observation session", exc)
            return {"ok": False, "error": "Observation history could not be saved: " + AstroLabDiagnosticLogger.sanitize_text(exc)}

    @classmethod
    def journal_action(cls, action="list", session_id="", status="", undo_token="") -> Dict[str, Any]:
        """Local journal only. A user mark is not AAVSO verification."""
        try:
            with cls._lock:
                db = cls.load_storage_db()
                dirty = False
                seen = set()
                for sess in db["sessions"]:
                    if not sess.get("id") or sess["id"] in seen:
                        sess["id"] = uuid.uuid4().hex
                        dirty = True
                    seen.add(sess["id"])
                result = {"ok": True}
                if action == "undo":
                    removed = cls._journal_undo.get(undo_token)
                    if not removed or removed[0] != cls.get_storage_db_path():
                        return {"ok": False, "errorCode": "UNDO_EXPIRED"}
                    _, sess, pts = removed
                    keys = {cls._point_key(p) for p in db["points"]}
                    if sess["id"] in seen or any(cls._point_key(p) in keys for p in pts):
                        return {"ok": False, "errorCode": "UNDO_CONFLICT"}
                    db["sessions"].append(sess)
                    db["points"].extend(pts)
                    dirty = True
                elif action != "list":
                    matches = [x for x in db["sessions"] if x.get("id") == session_id]
                    if len(matches) != 1:
                        return {"ok": False, "errorCode": "SESSION_NOT_FOUND"}
                    sess = matches[0]
                    if action == "mark":
                        if status not in {"pending", "not_sent", "user_sent", "unknown"}:
                            return {"ok": False, "errorCode": "INVALID_STATUS"}
                        sess["submissionStatus"] = status
                        sess["submissionMarkedAt"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                        dirty = True
                    elif action == "delete":
                        name = sess.get("fileName")
                        unique_name = bool(name) and sum(x.get("fileName") == name for x in db["sessions"]) == 1
                        # Never infer ownership from a date, target name or approximate JD.
                        # Older records may only have a unique archived filename.
                        candidates = [p for p in db["points"] if p.get("sessionId") == session_id or
                               (not p.get("sessionId") and unique_name and p.get("fileName") == name and
                                PhotometryBackendEngine.are_same_star(p.get("star"), sess.get("star")))]
                        other_owners = {tuple(key): other for other in db["sessions"] if other is not sess
                                        for key in other.get("pointKeys", [])}
                        pts = []
                        for pt in candidates:
                            other = other_owners.get(cls._point_key(pt))
                            if other:
                                pt["sessionId"] = other["id"]
                                pt["fileName"] = other.get("fileName")
                            else:
                                pts.append(pt)
                        owned = {id(p) for p in pts}
                        db["points"] = [p for p in db["points"] if id(p) not in owned]
                        db["sessions"].remove(sess)
                        dirty = True
                        token = uuid.uuid4().hex
                        result["undoToken"] = token
                        result["removedPoints"] = len(pts)
                    elif action == "open_file":
                        name = str(sess.get("fileName") or "")
                        folder = os.path.realpath(os.path.join(get_program_converted_storage_dir(), "sessions"))
                        path = os.path.realpath(os.path.join(folder, name))
                        if os.path.dirname(path) != folder or not os.path.isfile(path) or not path.lower().endswith(".csv"):
                            return {"ok": False, "errorCode": "FILE_UNAVAILABLE"}
                        if not hasattr(os, "startfile"):
                            return {"ok": False, "errorCode": "FILE_UNAVAILABLE"}
                        os.startfile(path)
                    else:
                        return {"ok": False, "errorCode": "INVALID_ACTION"}
                if dirty:
                    atomic_write_json(cls.get_storage_db_path(), db)
                if action == "delete":
                    cls._journal_undo[token] = (cls.get_storage_db_path(), sess, pts)
                    if len(cls._journal_undo) > 20:
                        cls._journal_undo.pop(next(iter(cls._journal_undo)))
                elif action == "undo":
                    cls._journal_undo.pop(undo_token, None)
                result["db"] = db
                return result
        except Exception as exc:
            AstroLabDiagnosticLogger.log_exception("JOURNAL_ERR", "Local conversion journal", exc)
            return {"ok": False, "errorCode": "JOURNAL_FAILED"}

    @classmethod
    def delete_converted_records(cls, star_name: str = "", file_name: str = "", obs_date: str = "") -> Dict[str, Any]:
        try:
            with cls._lock:
                db = cls.load_storage_db()
                date_dot = str(obs_date or "").replace("-", ".")
                db["sessions"] = [s for s in db.get("sessions", []) if not ((file_name and s.get("fileName") == file_name) or (star_name and obs_date and PhotometryBackendEngine.are_same_star(s.get("star"), star_name) and obs_date in str(s.get("fileName", ""))))]
                db["points"] = [p for p in db.get("points", []) if not ((file_name and p.get("fileName") == file_name) or (star_name and date_dot and PhotometryBackendEngine.are_same_star(p.get("star"), star_name) and str(p.get("utc", "")).startswith(date_dot)))]
                # This operation removes history records, not the explicitly saved external report file.
                atomic_write_json(cls.get_storage_db_path(), db)
            return {"ok":True}
        except Exception as exc:
            AstroLabDiagnosticLogger.log_exception("STORAGE_DELETE_ERR", "Failed to delete observation records", exc)
            return {"ok":False,"error":AstroLabDiagnosticLogger.sanitize_text(exc)}

    @classmethod
    def reset_all_user_data(cls) -> Dict[str, Any]:
        backup = None
        try:
            with cls._lock:
                st_dir = get_program_converted_storage_dir()
                sessions_dir = os.path.join(st_dir,"sessions")
                if os.path.isdir(sessions_dir):
                    backup = sessions_dir+".reset-"+uuid.uuid4().hex
                    os.replace(sessions_dir, backup)
                try:
                    os.makedirs(sessions_dir, exist_ok=True)
                    atomic_write_json(cls.get_storage_db_path(), {"version":APP_VERSION,"sessions":[],"points":[]})
                except Exception:
                    if backup:
                        if os.path.isdir(sessions_dir):
                            os.rmdir(sessions_dir)
                        os.replace(backup,sessions_dir)
                        backup=None
                    raise
                if backup:
                    shutil.rmtree(backup)
                cls._journal_undo.clear()
            return {"ok": True}
        except Exception as exc:
            AstroLabDiagnosticLogger.log_exception("STORAGE_RESET_ERR", "Failed to reset observations", exc)
            return {"ok":False,"error":AstroLabDiagnosticLogger.sanitize_text(exc)}

    @classmethod
    def get_converted_history(cls, star_name: Optional[str] = None) -> Dict[str, Any]:
        """
        Возвращает все ранее сконвертированные пользователем точки из папки
        `<Папка_программы>/Converted_Photometry_Storage/`.
        Если данных нет — НЕ выдумывает их, а возвращает честный флаг `hasData: False` и текст ошибки.
        """
        try:
            st_dir = get_program_converted_storage_dir()
            db = cls.load_storage_db()
        except Exception as exc:
            AstroLabDiagnosticLogger.log_exception("STORAGE_LOAD_ERR", "Failed to read observation history", exc)
            return {"ok":False,"hasData":False,"points":[],"sessions":[],"error":AstroLabDiagnosticLogger.sanitize_text(exc)}
        all_pts = db.get("points", [])
        all_sessions = db.get("sessions", [])

        if star_name and str(star_name).strip():
            target_clean = str(star_name).strip()
            filtered_pts = [
                p for p in all_pts
                if PhotometryBackendEngine.are_same_star(p.get("star"), target_clean)
            ]
            filtered_sessions = [
                s for s in all_sessions
                if PhotometryBackendEngine.are_same_star(s.get("star"), target_clean)
            ]
        else:
            filtered_pts = list(all_pts)
            filtered_sessions = list(all_sessions)

        filtered_pts.sort(key=lambda x: float(x.get("jd", 0.0)))
        has_data = len(filtered_pts) > 0
        err_msg = ""
        if not has_data:
            if star_name:
                err_msg = (
                    f"В локальном разделе программы (Converted_Photometry_Storage) пока нет "
                    f"ранее сконвертированных вами данных для звезды «{star_name}»."
                )
            else:
                err_msg = "В локальном разделе программы (Converted_Photometry_Storage) пока нет сконвертированных файлов."

        return {
            "ok": True,
            "hasData": has_data,
            "storageDir": st_dir,
            "dbPath": cls.get_storage_db_path(),
            "star": star_name or "ALL",
            "pointsCount": len(filtered_pts),
            "sessionsCount": len(filtered_sessions),
            "totalPointsAllStars": len(all_pts),
            "totalSessionsAllStars": len(all_sessions),
            "points": filtered_pts,
            "sessions": filtered_sessions[-50:],
            "error": err_msg,
        }

    @classmethod
    def diagnose_public_catalogues(cls) -> Dict[str, Any]:
        """Explicit, read-only diagnostic; independent of observations, tokens and caches.

        Fixed public probes check response shape, not just HTTP connectivity. No
        fetched catalogue row is returned to or admitted by the science engine.
        The browser receives a bounded snapshot; unfinished workers are ignored.
        """
        from concurrent.futures import ThreadPoolExecutor, wait
        import socket

        def query(base, params):
            return base + "?" + urllib.parse.urlencode(params)

        def tap(base, adql):
            return query(base, {"request": "doQuery", "lang": "ADQL", "format": "json", "query": adql})

        target = "W UMa"  # Fixed public reference, never the user's current observation.
        now_jd = time.time() / 86400.0 + 2440587.5
        vsx_host = "vsx.aavso.org"
        vsx_base = "https://" + vsx_host + "/index.php"
        probes = [
            ("VSX", "AAVSO VSX VOTable", query(vsx_base, {"view": "query.votable", "ident": target}), "vsx", {vsx_host,"www.aavso.org"}),
            ("VSP", "AAVSO VSP HTTPS", query("https://apps.aavso.org/vsp/api/chart/", {"format":"json","star":target,"fov":"60","maglimit":"12"}), "vsp", {"apps.aavso.org","app.aavso.org"}),
            ("AID", "AAVSO AID public (api.delim)", query(vsx_base, {"DateFormat":"Julian","RequestedBands":"","view":"api.delim","ident":target,"fromjd":f"{now_jd-0.1:.4f}","tojd":f"{now_jd:.4f}","delimiter":"^"}), "aid", {vsx_host,"www.aavso.org"}),
        ]
        for mirror in VIZIER_MIRRORS:
            base = mirror["base"]
            probes.append(("VizieR", mirror["name"] + " (VSX)", tap(base, 'SELECT TOP 1 "Name" FROM "B/vsx/vsx" WHERE "Name" = \'W UMa\''), "tap", {urllib.parse.urlparse(base).hostname}))
        for name, base in (("CDS Strasbourg", "https://simbad.cds.unistra.fr/simbad/sim-tap/sync"), ("IDIA", "https://simbad.idia.ac.za/simbad/sim-tap/sync"), ("CfA Harvard", "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync")):
            probes.append(("SIMBAD", name, tap(base, "SELECT TOP 1 main_id FROM basic JOIN ident ON oid=oidref WHERE id='W UMa'"), "tap", {urllib.parse.urlparse(base).hostname}))

        def valid(raw, kind):
            if kind == "vsx":
                root = _ET.fromstring(raw)
                tags = {node.tag.split("}")[-1].upper() for node in root.iter()}
                return root.tag.split("}")[-1].upper() == "VOTABLE" and {"FIELD", "TR", "TD"} <= tags
            if kind == "aid":
                head = raw.decode("utf-8-sig", errors="strict").splitlines()[0]
                import csv
                fields = [x.strip().lower() for x in next(csv.reader([head], delimiter="^" if "^" in head else ",", strict=True))]
                return "jd" in fields and len(set(fields) & {"mag", "magnitude"}) == 1 and len(fields) == len(set(fields)) and "" not in fields
            data = json.loads(raw)
            if not isinstance(data, dict): return False
            if kind == "vsp":
                return bool(re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", str(data.get("chartid") or ""))) and isinstance(data.get("photometry"), list)
            return isinstance(data.get("metadata"), list) and bool(data["metadata"]) and isinstance(data.get("data"), list) and bool(data["data"]) and all(isinstance(row, list) and len(row) == len(data["metadata"]) for row in data["data"])

        def run(probe):
            service, name, url, kind, hosts = probe
            row = {"service": service, "name": name, "state": "error"}
            try:
                request = urllib.request.Request(url, headers={"User-Agent": f"SeestarAstroLab/{APP_VERSION}", "Accept": "application/json,application/xml,text/plain,text/csv,*/*"})
                with cls._urlopen_with_ssl_fallback(request, timeout=5.0) as response:
                    final = urllib.parse.urlparse(response.geturl())
                    if final.scheme != "https" or final.hostname not in hosts or final.port not in (None, 443) or final.username or final.password:
                        row["state"] = "unexpected"
                        return row
                    status = int(getattr(response, "status", 200))
                    if not 200 <= status < 300:
                        row.update(state="http", http=status)
                        return row
                    raw = response.read(512 * 1024 + 1)
                    try:
                        row["state"] = "ok" if len(raw) <= 512 * 1024 and valid(raw, kind) else "unexpected"
                    except Exception:
                        row["state"] = "unexpected"
            except urllib.error.HTTPError as error:
                row.update(state="http", http=int(error.code))
            except (TimeoutError, socket.timeout):
                row["state"] = "timeout"
            except urllib.error.URLError as error:
                row["state"] = "timeout" if isinstance(error.reason, (TimeoutError, socket.timeout)) else "error"
            except Exception:
                pass
            return row

        pool = ThreadPoolExecutor(max_workers=len(probes))
        try:
            jobs = [pool.submit(run, probe) for probe in probes]
            done, _ = wait(jobs, timeout=8.0)
            rows = [job.result() if job in done else {"service": probe[0], "name": probe[1], "state": "timeout"} for probe, job in zip(probes, jobs)]
        finally:
            pool.shutdown(wait=False, cancel_futures=True)
        return {"ok": True, "target": target, "checkedAt": int(time.time() * 1000), "rows": rows}

    @classmethod
    def query_aavso_star(
        cls,
        star_name: str,
        scope_model: str = "S50",
        api_token: str = "",
    ) -> Dict[str, Any]:
        """
        Загружает данные о звезде напрямую из каталогов AAVSO (VSX VOTable, VSP API,
        AAVSO REST API v2 /v2/api/stars/search/, VizieR B/vsx/vsx) вместо SIMBAD.
        Если звезды нет в каталогах AAVSO — НЕ выдумывает данные, а возвращает ошибку.
        """
        raw_q = str(star_name or "").strip()
        if not raw_q:
            return {"ok": False, "error": "Не указан идентификатор звезды (STARID)."}

        norm_q = PhotometryBackendEngine.normalize_star_for_vsp(raw_q)
        # Нормализация Vnnn -> V0nnn для VSX/VizieR
        vsx_q = re.sub(r"^[vV](\d{3})\s+([A-Za-z]{3})$", r"V0\1 \2", norm_q)
        prof = PhotometryBackendEngine.get_scope_profile(scope_model)
        fov_arcmin = prof.get("vspFovArcmin", 60)
        mag_limit = prof.get("magLimit", 14.5)

        result: Dict[str, Any] = {
            "ok": False,
            "star": norm_q,
            "main_id": norm_q,
            "auid": "",
            "ra": None,
            "dec": None,
            "otype_txt": "",
            "sp_type": "",
            "magRange": "",
            "period": None,
            "chartid": "",
            "kname": "",
            "kmag": "",
            "kerr": 0.02,
            "photometry": [],
            "source": "",
        }

        def valid_catalog_coordinates(ra_value, dec_value):
            """Both VSX formats report decimal degrees; never accept invalid positions."""
            if isinstance(ra_value, bool) or isinstance(dec_value, bool):
                return None
            try:
                ra_deg, dec_deg = finite_number(ra_value), finite_number(dec_value)
                if 0.0 <= ra_deg <= 360.0 and -90.0 <= dec_deg <= 90.0:
                    return ra_deg, dec_deg
            except (TypeError, ValueError, OverflowError):
                pass
            return None

        def select_catalog_row(rows, exact_identifier_endpoint=False):
            """Keep exact-query aliases for a singleton; never guess among multiple rows."""
            rows = [row for row in rows if isinstance(row, dict) and isinstance(row.get("name"), str) and row["name"].strip()]
            exact = [row for row in rows if any(
                PhotometryBackendEngine.are_same_star(row.get("name"), ident)
                or (row.get("auid") and str(row["auid"]).upper() == str(ident).strip().upper())
                for ident in (raw_q, norm_q, vsx_q)
            )]
            if re.fullmatch(r"\d{3}-[A-Z0-9]{3}-[A-Z0-9]{3}",raw_q.upper()):
                exact=[row for row in rows if str(row.get("auid") or "").upper()==raw_q.upper()]
                return exact[0] if len(exact)==1 else None
            if len(exact) == 1:
                return exact[0]
            if exact_identifier_endpoint and len(rows)==1:
                return rows[0]  # VSX exact identifier lookup; not a fuzzy search.
            return None

        # 1. Официальный AAVSO REST API v2 (/v2/api/stars/search/) при наличии токена
        tok = str(api_token or "").strip()
        if tok:
            try:
                u_v2 = f"https://apps.aavso.org/v2/api/stars/search/?{urllib.parse.urlencode({'name': norm_q})}"
                req = urllib.request.Request(
                    u_v2,
                    headers={"Authorization": f"Token {tok}", "User-Agent": f"SeestarAstroLab/{APP_VERSION}"},
                )
                with cls._urlopen_with_ssl_fallback(req, timeout=7.0) as resp:
                    v2_data = json.loads(resp.read().decode("utf-8", errors="replace"))
                # Current exact-name API returns a single object; older clients can
                # also receive a list or a paginated {"results": [...]} response.
                items = v2_data.get("results", v2_data) if isinstance(v2_data, dict) else v2_data
                if isinstance(items, dict):
                    items = [items]
                it0 = select_catalog_row(items) if isinstance(items, list) else None
                coords = valid_catalog_coordinates(it0.get("ra"), it0.get("dec")) if it0 else None
                if coords is not None:
                    result["main_id"] = str(it0["name"]).strip()
                    result["star"] = result["main_id"]
                    result["auid"] = it0.get("auid") or ""
                    result["ra"], result["dec"] = coords
                    result["otype_txt"] = it0.get("vartype") or it0.get("var_type") or it0.get("type") or "Variable"
                    mx = it0.get("magmax") if it0.get("magmax") is not None else it0.get("max_mag")
                    mn = it0.get("magmin") if it0.get("magmin") is not None else it0.get("min_mag")
                    if mx is not None and mn is not None:
                        result["magRange"] = f"{mx} - {mn}"
                    result["period"] = it0.get("period")
                    result["source"] = "AAVSO API v2 (Stars)"
                    result["ok"] = True
            except Exception as _bg_exc:
                try:
                    AstroLabDiagnosticLogger.log_exception("BACKEND_HANDLED_ERR", "Handled backend exception", _bg_exc)
                except Exception:
                    pass

        # 2. Официальный AAVSO VSX VOTable API (https://vsx.aavso.org/index.php?view=query.votable&ident=...)
        if not result["ok"]:
            for cand_ident in (norm_q, vsx_q, raw_q):
                try:
                    u_vsx = f"https://vsx.aavso.org/index.php?{urllib.parse.urlencode({'view': 'query.votable', 'ident': cand_ident})}"
                    req = urllib.request.Request(u_vsx, headers={"User-Agent": f"SeestarAstroLab/{APP_VERSION}"})
                    with cls._urlopen_with_ssl_fallback(req, timeout=7.0) as resp:
                        if hasattr(resp,"geturl"):
                            final=urllib.parse.urlparse(resp.geturl())
                            if final.scheme!="https" or final.hostname not in {"vsx.aavso.org","www.aavso.org"}: continue
                        xml_str = resp.read().decode("utf-8", errors="replace")
                    if "<VOTABLE" in xml_str.upper():
                        root = _ET.fromstring(xml_str)
                        rows = []
                        # Fields are scoped to their TABLE; accept the actual lower-
                        # case XML id attribute as well as conventional ID and name.
                        for table in root.iter():
                            if table.tag.split("}")[-1].upper() != "TABLE":
                                continue
                            fields = [
                                ((el.attrib.get("name") or el.attrib.get("ID") or el.attrib.get("id") or "").lower(),
                                 (el.attrib.get("ID") or el.attrib.get("id") or "").lower())
                                for el in table if el.tag.split("}")[-1].upper() == "FIELD"
                            ]
                            for el in table.iter():
                                if el.tag.split("}")[-1].upper() != "TR":
                                    continue
                                tds = [(td.text or "").strip() for td in el if td.tag.split("}")[-1].upper() == "TD"]
                                if not fields or len(fields) != len(tds):
                                    continue
                                rmap = {key: value for names, value in zip(fields, tds) for key in names if key}
                                ra_v = rmap.get("radeg") or rmap.get("ra") or rmap.get("raj2000")
                                dec_v = rmap.get("dedeg") or rmap.get("dec") or rmap.get("dej2000")
                                coords = valid_catalog_coordinates(ra_v, dec_v)
                                if coords is None:
                                    # Current VSX emits a combined decimal-degree pair.
                                    combined = rmap.get("coords(j2000)") or rmap.get("radec2000") or ""
                                    pair = combined.split(",")
                                    if len(pair) == 2:
                                        coords = valid_catalog_coordinates(*pair)
                                rmap["coords"] = coords
                                rows.append(rmap)
                        rmap = select_catalog_row(rows, exact_identifier_endpoint=True)
                        if rmap is not None and rmap["coords"] is not None:
                            result["ra"], result["dec"] = rmap["coords"]
                            result["main_id"] = rmap["name"]
                            result["star"] = result["main_id"]
                            result["auid"] = rmap.get("auid") or result["auid"]
                            result["otype_txt"] = rmap.get("vartype") or rmap.get("type") or "Variable"
                            result["sp_type"] = rmap.get("spectype") or ""
                            mx = rmap.get("maxmag") or rmap.get("max")
                            mn = rmap.get("minmag") or rmap.get("min")
                            if mx and mn:
                                result["magRange"] = f"{mx} - {mn}"
                            result["period"] = rmap.get("period")
                            result["source"] = "AAVSO VSX Direct"
                            result["ok"] = True
                        if result["ok"]:
                            break
                except Exception:
                    continue

        # Exact public VSX object endpoint, independently documented by AAVSO.
        if not result["ok"]:
            for ident in dict.fromkeys((norm_q, vsx_q, raw_q)):
                try:
                    url = "https://vsx.aavso.org/index.php?" + urllib.parse.urlencode({"view":"api.object","ident":ident})
                    req = urllib.request.Request(url, headers={"User-Agent":f"SeestarAstroLab/{APP_VERSION}","Accept":"application/xml,text/xml"})
                    with cls._urlopen_with_ssl_fallback(req, timeout=8.0) as resp:
                        if hasattr(resp,"geturl"):
                            final=urllib.parse.urlparse(resp.geturl())
                            if final.scheme!="https" or final.hostname not in {"vsx.aavso.org","www.aavso.org"}: continue
                        raw = resp.read()
                    if len(raw) > 1024*1024: continue
                    obj = _ET.fromstring(raw)
                    if obj.tag.split("}")[-1] != "VSXObject": continue
                    values = {e.tag.split("}")[-1]: (e.text or "").strip() for e in obj}
                    name, auid = values.get("Name", ""), values.get("AUID", "")
                    coords = valid_catalog_coordinates(values.get("RA2000"), values.get("Declination2000"))
                    if not coords or not name or not (PhotometryBackendEngine.are_same_star(name, ident) or (auid and auid.upper() == ident.upper())): continue
                    result.update(ok=True,star=name,main_id=name,auid=auid,ra=coords[0],dec=coords[1],otype_txt=values.get("VariabilityType","Variable"),period=values.get("Period"),source="AAVSO VSX api.object")
                    break
                except Exception:
                    continue

        # 3. Официальный AAVSO VSP API (https://apps.aavso.org/vsp/api/chart/?format=json&...)
        vsp_urls = []
        for chart_fov in dict.fromkeys((fov_arcmin, prof.get("vspFallbackFovArcmin", 60))):
            vsp_urls.append((chart_fov, f"https://apps.aavso.org/vsp/api/chart/?{urllib.parse.urlencode({'format': 'json', 'star': norm_q, 'fov': str(chart_fov), 'maglimit': str(mag_limit)})}"))
            if result["ra"] is not None and result["dec"] is not None:
                vsp_urls.append((chart_fov, f"https://apps.aavso.org/vsp/api/chart/?{urllib.parse.urlencode({'format': 'json', 'ra': str(result['ra']), 'dec': str(result['dec']), 'fov': str(chart_fov), 'maglimit': str(mag_limit)})}"))
        # The published singular hostname redirects to the current plural service.
        vsp_urls += [(fov,url.replace("https://apps.aavso.org/","https://app.aavso.org/")) for fov,url in vsp_urls]
        for chart_fov, vu in vsp_urls:
            try:
                req = urllib.request.Request(vu, headers={"User-Agent": f"SeestarAstroLab/{APP_VERSION}","Accept":"application/json"})
                with cls._urlopen_with_ssl_fallback(req, timeout=8.0) as resp:
                    if hasattr(resp,"geturl"):
                        final_url=urllib.parse.urlparse(resp.geturl())
                        if final_url.scheme!="https" or final_url.hostname not in {"apps.aavso.org","app.aavso.org"}: continue
                    vsp_json = json.loads(resp.read().decode("utf-8", errors="replace"))
                if isinstance(vsp_json, dict) and vsp_json.get("chartid"):
                    chartid = str(vsp_json.get("chartid") or "")
                    if not re.fullmatch(r"[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*", chartid) or not isinstance(vsp_json.get("photometry"), list): continue
                    chart_name = str(vsp_json.get("star") or "").strip()
                    chart_auid = str(vsp_json.get("auid") or "").strip()
                    catalog_name = result.get("main_id") or norm_q
                    catalog_auid = str(result.get("auid") or "").strip()
                    if chart_auid and catalog_auid and chart_auid.upper()!=catalog_auid.upper(): continue
                    if chart_name and not PhotometryBackendEngine.are_same_star(chart_name,catalog_name) and not (chart_auid and catalog_auid and chart_auid.upper()==catalog_auid.upper()): continue
                    chart_coords = None
                    if vsp_json.get("ra") not in (None, "") and vsp_json.get("dec") not in (None, ""):
                        chart_coords = valid_catalog_coordinates(*cls._parse_hms_dms(vsp_json["ra"],vsp_json["dec"]))
                        if chart_coords is None: continue
                    if result.get("ra") is not None and result.get("dec") is not None and chart_coords:
                        dra = abs((chart_coords[0]-result["ra"]+180)%360-180)
                        if dra>0.05 or abs(chart_coords[1]-result["dec"])>0.05: continue
                    # Name/AUID or exact matched field centre must bind the chart to this target.
                    if not chart_name and not (chart_auid and catalog_auid and chart_auid.upper()==catalog_auid.upper()) and not (result.get("ra") is not None and result.get("dec") is not None and chart_coords): continue
                    result["chartid"] = chartid
                    result["vsp_chart"] = vsp_json
                    result["vsp_source"] = "AAVSO VSP HTTPS"
                    result["vsp_retrieved_at"] = time.time()
                    result["vsp_requested_fov_arcmin"] = chart_fov
                    result["vsp_requested_mag_limit"] = mag_limit
                    result["vsp_central_only"] = bool(prof.get("vspCentralOnly") or chart_fov < fov_arcmin)
                    if vsp_json.get("auid") and not result["auid"]:
                        result["auid"] = str(vsp_json["auid"])
                    if vsp_json.get("star") and not result["ok"]:
                        result["main_id"] = PhotometryBackendEngine.normalize_star_for_vsp(vsp_json["star"])
                        result["star"] = result["main_id"]
                    if not result["ok"] and chart_coords and chart_name:
                        result["ra"], result["dec"] = chart_coords
                        result["source"] = "AAVSO VSP API"
                        result["ok"] = True
                    phot = vsp_json.get("photometry") or []
                    result["photometry"] = phot
                    chk = PhotometryBackendEngine.pick_check_star(
                        phot, result["auid"], prof.get("optCheckMin", 9.0), prof.get("optCheckMax", 13.5)
                    )
                    if chk:
                        result["kname"] = chk["auid"]
                        result["kmag"] = f"{chk['mag']:.3f}"
                        result["kerr"] = chk.get("err", 0.02)
                    if phot:
                        break
            except Exception:
                continue

        # 4. Еженедельное зеркало каталога AAVSO VSX в VizieR (B/vsx/vsx)
        if not result["ok"]:
            adql = (
                'SELECT TOP 1 "Name", "RAJ2000", "DEJ2000", "Type", "max", "min", "Period" '
                'FROM "B/vsx/vsx" '
                f"WHERE \"Name\" = '{vsx_q.replace(chr(39), '')}' OR \"Name\" = '{norm_q.replace(chr(39), '')}'"
            )
            for vm in VIZIER_MIRRORS:
                try:
                    q_str = urllib.parse.urlencode({"request": "doQuery", "lang": "ADQL", "format": "json", "query": adql})
                    req = urllib.request.Request(f"{vm['base']}?{q_str}", headers={"User-Agent": f"SeestarAstroLab/{APP_VERSION}"})
                    with cls._urlopen_with_ssl_fallback(req, timeout=7.0) as resp:
                        vj = json.loads(resp.read().decode("utf-8", errors="replace"))
                    rows = vj.get("data") or []
                    if len(rows)==1 and rows[0] and any(PhotometryBackendEngine.are_same_star(rows[0][0],q) for q in (raw_q,norm_q,vsx_q)) and valid_catalog_coordinates(rows[0][1],rows[0][2]):
                        r0 = rows[0]
                        result["main_id"] = str(r0[0]).strip()
                        result["star"] = result["main_id"]
                        result["ra"] = float(r0[1])
                        result["dec"] = float(r0[2])
                        result["otype_txt"] = str(r0[3] or "Variable")
                        if r0[4] is not None and r0[5] is not None:
                            result["magRange"] = f"{r0[4]} - {r0[5]}"
                        result["period"] = r0[6]
                        result["source"] = f"AAVSO VSX ({vm['name']})"
                        result["ok"] = True
                        break
                except Exception:
                    continue

        if not result["ok"]:
            safe_ident = raw_q.replace("'", "''")
            query = "SELECT TOP 2 main_id,ra,dec,otype AS otype_txt,sp_type,ident.id AS query_id FROM basic JOIN ident ON oid=oidref WHERE id='" + safe_ident + "'"
            args = urllib.parse.urlencode({"request":"doQuery","lang":"ADQL","format":"json","query":query})
            for mirror in ("https://simbad.idia.ac.za/simbad/sim-tap/sync", "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync", "https://simbad.cds.unistra.fr/simbad/sim-tap/sync"):
                try:
                    req = urllib.request.Request(mirror+"?"+args,headers={"User-Agent":f"SeestarAstroLab/{APP_VERSION}"})
                    with cls._urlopen_with_ssl_fallback(req,timeout=8.0) as resp:
                        data = json.loads(resp.read().decode("utf-8",errors="replace"))
                    cols = [str(c.get("name", "")).lower() for c in data.get("metadata", [])]
                    rows = data.get("data", [])
                    if len(rows)!=1: continue
                    row = dict(zip(cols,rows[0]))
                    coords = valid_catalog_coordinates(row.get("ra"),row.get("dec"))
                    if not coords or not row.get("main_id") or str(row.get("query_id", "")).strip().casefold()!=raw_q.casefold(): continue
                    result.update(ok=True,star=norm_q,main_id=norm_q,ra=coords[0],dec=coords[1],otype_txt=row.get("otype_txt") or "Variable",sp_type=row.get("sp_type") or "",source="CDS SIMBAD TAP ("+urllib.parse.urlparse(mirror).hostname+")")
                    break
                except Exception:
                    continue
        result["identity_retrieved_at"] = time.time() if result["ok"] else None
        if result["ok"]:
            proof=PhotometryBackendEngine._remember_catalog_identity(result)
            if proof is None: result["ok"]=False
            else: result.update(identity_provenance="official_catalog_v1",requested_identifier=raw_q)
        if not result["ok"]:
            # Session cache contains only previously successful official responses.
            # Never refresh their timestamp or turn a local Radar entry into proof.
            with PhotometryBackendEngine._identity_lock:
                previous=[dict(x) for x in PhotometryBackendEngine._catalog_identity_cache.values() if PhotometryBackendEngine.are_same_star(x["name"],raw_q) or (x.get("auid") and str(x["auid"]).upper()==raw_q.upper())]
            if len(previous)==1:
                x=previous[0]
                if 0<=time.time()-x["retrieved_at"]<=IDENTITY_CACHE_MAX_AGE_SECONDS:
                    result.update(ok=True,star=x["name"],main_id=x["name"],auid=x["auid"],ra=x["ra_deg"],dec=x["dec_deg"],source=x["source"],identity_retrieved_at=x["retrieved_at"],identity_provenance="official_catalog_v1",requested_identifier=raw_q,_cached=True,chartid="",kname="",kmag="",photometry=[])
        if not result["ok"]:
            result["error"] = (
                f"Ошибка: Звезда «{raw_q}» не найдена в базах данных AAVSO (VSX / VSP). "
                ""
            )
        return result

    @staticmethod
    def jd_to_utc_str(jd_val: float) -> str:
        """
        [RU] Конвертирует Юлианскую дату (JD) контрольной точки в строку UTC (YYYY-MM-DD HH:MM:SS UTC).
        [EN] Converts a checkpoint Julian Date (JD) into a human-readable UTC string (YYYY-MM-DD HH:MM:SS UTC).
        """
        try:
            unix_ts = (float(jd_val) - 2440587.5) * 86400.0
            dt = time.gmtime(unix_ts)
            return time.strftime("%Y-%m-%d %H:%M:%S UTC", dt)
        except Exception:
            return ""


    @classmethod
    def fetch_live_star_dossier(cls, star_name: str) -> Dict[str, Any]:
        """Read-only public VSX/SIMBAD dossier; no credentials, science cache or export state."""
        from concurrent.futures import ThreadPoolExecutor, wait
        import xml.etree.ElementTree as ET

        requested = str(star_name or "").strip()
        clean_star = PhotometryBackendEngine.normalize_star_for_vsp(requested)
        def record(service, state, provider="", **details):
            return {"service": service, "state": state, "provider": provider, **details}
        if not clean_star or len(requested) > 160 or any(ord(c)<32 for c in requested):
            return {"ok":False,"gotAnyOnline":False,"requested":requested,"star":clean_star,
                    "sourceStatus":{k:record(k,"error") for k in ("vsx","simbad")}}

        def public_bytes(url, hosts, timeout):
            req = urllib.request.Request(url, headers={"User-Agent":f"SeestarAstroLab/{APP_VERSION}",
                    "Accept":"application/json,application/xml,text/plain,*/*"})
            with cls._urlopen_with_ssl_fallback(req, timeout=timeout) as response:
                dest=urllib.parse.urlparse(response.geturl())
                if (dest.scheme!="https" or dest.hostname not in hosts or dest.port not in (None,443)
                    or dest.username or dest.password):
                    raise ValueError("Unexpected public catalogue redirect")
                status=int(getattr(response,"status",200))
                if not 200<=status<300:
                    raise urllib.error.HTTPError(url,status,"HTTP error",None,None)
                raw=response.read(512*1024+1)
                if len(raw)>512*1024: raise ValueError("Oversized public catalogue response")
                return raw
        def failure(service, provider, exc):
            if isinstance(exc, urllib.error.HTTPError):
                return record(service,"http",provider,http=int(exc.code))
            if isinstance(exc,(TimeoutError,socket.timeout)) or (isinstance(exc,urllib.error.URLError) and isinstance(exc.reason,(TimeoutError,socket.timeout))):
                return record(service,"timeout",provider)
            return record(service,"unexpected" if isinstance(exc,(ValueError,TypeError,KeyError,ET.ParseError)) else "error",provider)
        def number(value):
            if value is None or value=="": return None
            try:
                n=float(value)
                return n if math.isfinite(n) else None
            except (TypeError,ValueError): return None
        def pm(ra,dec):
            a,b=number(ra),number(dec)
            return f"μRA={a:g} mas/yr, μDec={b:g} mas/yr" if a is not None and b is not None else ""
        def vsx():
            provider="AAVSO VSX"
            try:
                url="https://vsx.aavso.org/index.php?"+urllib.parse.urlencode({"view":"api.object","ident":clean_star,"format":"json"})
                data=json.loads(public_bytes(url,{"vsx.aavso.org","www.aavso.org"},7.0))
                if not isinstance(data,dict) or "VSXObject" not in data: raise ValueError("Unexpected VSX response")
                obj=data["VSXObject"]
                if obj in (None,"",[] ,{}): return record("vsx","empty",provider)
                if not isinstance(obj,dict):raise ValueError("Invalid VSX object")
                name=str(obj.get("Name") or "").strip();auid=str(obj.get("AUID") or "").strip()
                if not name or not re.fullmatch(r"\d{3}-[A-Z0-9]{3}-[A-Z0-9]{3}",auid,re.I):raise ValueError("Invalid VSX identity")
                if re.fullmatch(r"\d{3}-[A-Z0-9]{3}-[A-Z0-9]{3}",clean_star,re.I) and auid.upper()!=clean_star.upper():raise ValueError("VSX AUID mismatch")
                # The public API is an exact identifier lookup (canonical names may differ for aliases).
                period,epoch=number(obj.get("Period")),number(obj.get("Epoch"))
                aliases=["AAVSO AUID "+auid]
                if name.casefold()!=clean_star.casefold():aliases.append(name)
                return record("vsx","ok",provider,retrievedAt=int(time.time()*1000),aliases=aliases,
                    constellation=str(obj.get("Constellation") or ""),spectralType=str(obj.get("SpectralType") or ""),
                    periodStr=f"{obj['Period']} d" if period is not None and period>0 else "",
                    epochStr=f"HJD {obj['Epoch']}" if epoch is not None and epoch>0 else "",
                    pmStr=pm(obj.get("ProperMotionRA"),obj.get("ProperMotionDec")))
            except Exception as exc:return failure("vsx",provider,exc)
        def simbad_tap():
            provider="CDS SIMBAD · IDIA"
            try:
                # Bind to the exact queried identifier; never use a fuzzy neighbouring object.
                ident=clean_star.replace("'","''")
                adql=("SELECT TOP 2 b.main_id,b.sp_type,b.pmra,b.pmdec,d.ids,i.id AS query_id "
                      "FROM basic AS b JOIN ident AS i ON b.oid=i.oidref LEFT OUTER JOIN ids AS d ON b.oid=d.oidref "
                      "WHERE i.id='"+ident+"'")
                url="https://simbad.idia.ac.za/simbad/sim-tap/sync?"+urllib.parse.urlencode({"request":"doQuery","lang":"ADQL","format":"json","query":adql})
                data=json.loads(public_bytes(url,{"simbad.idia.ac.za"},6.0))
                if not isinstance(data,dict) or not isinstance(data.get("metadata"),list) or not isinstance(data.get("data"),list):
                    raise ValueError("Unexpected SIMBAD TAP response")
                cols=[str(x.get("name","")).lower() for x in data["metadata"] if isinstance(x,dict)]
                if not {"main_id","sp_type","pmra","pmdec","ids","query_id"}<=set(cols):raise ValueError("Missing SIMBAD columns")
                rows=data["data"]
                if not rows:return record("simbad","empty",provider)
                if len(rows)!=1 or not isinstance(rows[0],list) or len(rows[0])!=len(cols):raise ValueError("Ambiguous SIMBAD identity")
                row=dict(zip(cols,rows[0]));name=str(row.get("main_id") or "").strip()
                if not name or PhotometryBackendEngine.clean_star_token(row.get("query_id")).casefold()!=PhotometryBackendEngine.clean_star_token(clean_star).casefold():raise ValueError("SIMBAD identifier mismatch")
                aliases=[name]+[x.strip() for x in str(row.get("ids") or "").split("|") if x.strip()]
                return record("simbad","ok",provider,retrievedAt=int(time.time()*1000),aliases=list(dict.fromkeys(aliases))[:15],
                    spectralType=str(row.get("sp_type") or ""),pmStr=pm(row.get("pmra"),row.get("pmdec")))
            except Exception as exc:return failure("simbad",provider,exc)
        def simbad_sesame():
            provider="CDS SIMBAD · Sesame"
            try:
                # S only: NSV can return NED instead of SIMBAD.
                url="https://cds.unistra.fr/cgi-bin/nph-sesame/-oxp/S?"+urllib.parse.quote(clean_star,safe="")
                root=ET.fromstring(public_bytes(url,{"cds.unistra.fr","vizier.cfa.harvard.edu","vizier.cds.unistra.fr","cdsweb.u-strasbg.fr"},10.0))
                if root.tag!="Sesame":raise ValueError("Unexpected Sesame response")
                target=root.find("Target")
                if target is None or (target.findtext("name") or "").strip().casefold()!=clean_star.casefold():
                    raise ValueError("Sesame identifier mismatch")
                resolvers=[x for x in target.findall("Resolver") if "simbad" in str(x.get("name","")).casefold()]
                rows=[x for x in resolvers if (x.findtext("oname") or "").strip() and number(x.findtext("jradeg")) is not None and number(x.findtext("jdedeg")) is not None]
                if not rows:return record("simbad","empty" if resolvers else "unexpected",provider)
                if len(rows)!=1:raise ValueError("Ambiguous SIMBAD resolver")
                row=rows[0];aliases=[(row.findtext("oname") or "").strip()]+[(x.text or "").strip() for x in row.findall("alias")]
                return record("simbad","ok",provider,retrievedAt=int(time.time()*1000),aliases=list(dict.fromkeys(filter(None,aliases)))[:15],
                    spectralType=(row.findtext("spType") or "").strip(),pmStr=pm(row.findtext("pm/pmRA"),row.findtext("pm/pmDE")))
            except Exception as exc:return failure("simbad",provider,exc)

        # VSX and SIMBAD are independent. IDIA is the primary SIMBAD route;
        # contact Sesame only if IDIA does not supply a confirmed object.
        pool=ThreadPoolExecutor(max_workers=3)
        primary=pool.submit(vsx);sid=pool.submit(simbad_tap)
        try:
            done,_=wait((primary,sid),timeout=7.5)
            v=primary.result() if primary in done else record("vsx","timeout","AAVSO VSX")
            s=sid.result() if sid in done else record("simbad","timeout","CDS SIMBAD · IDIA")
            if s["state"]!="ok":
                ses=pool.submit(simbad_sesame)
                completed,_=wait((ses,),timeout=9.0)
                fallback=ses.result() if ses in completed else record("simbad","timeout","CDS SIMBAD · Sesame")
                if fallback["state"]=="ok" or (s["state"]!="empty" and fallback["state"]=="empty"):s=fallback
                else:s=dict(s,fallbackState=fallback["state"])
        finally:
            pool.shutdown(wait=False,cancel_futures=True)
        got_any=v["state"]=="ok" or s["state"]=="ok"
        aliases=list(dict.fromkeys(v.get("aliases",[])+s.get("aliases",[])))[:15]
        return {"ok":got_any,"gotAnyOnline":got_any,"requested":requested,"star":clean_star,
            "aliases":aliases,"constellation":v.get("constellation",""),
            "spectralType":v.get("spectralType") or s.get("spectralType",""),
            "periodStr":v.get("periodStr",""),"epochStr":v.get("epochStr",""),
            "pmStr":s.get("pmStr") or v.get("pmStr",""),
            "sourceStatus":{"vsx":v,"simbad":s}}


    # Public campaigns only: coalesce identical in-process requests and retain
    # actual response timestamps. Target Tool and other catalogue calls are separate.
    _campaign_feed_lock = threading.Lock()
    _campaign_feed_cache = {}
    _campaign_feed_rate_limit = None
    _CAMPAIGN_FEED_COOLDOWN_SECONDS = 120.0

    @classmethod
    def _fetch_active_campaign_feed(cls, max_stars=25, resolve_targets=True) -> Dict[str, Any]:
        """Serialize/coalesce identical public feed requests and cool down for 2 minutes."""
        import copy
        max_stars = max(1,min(25,int(max_stars or 25)))
        key = bool(resolve_targets)
        # Lock across the actual network work: another caller waits for the
        # corresponding mode's result rather than starting duplicate GETs.
        # A changed maxStars cannot bypass the target-mode cooldown.
        with cls._campaign_feed_lock:
            now = time.monotonic()
            for old_key,(expires,_,_) in list(cls._campaign_feed_cache.items()):
                if expires <= now:
                    del cls._campaign_feed_cache[old_key]
            def reused(expires, response, original_max=None):
                result = copy.deepcopy(response)
                result["cachedWithinProcess"] = True
                result["cooldownSecondsRemaining"] = max(0,math.ceil(expires-time.monotonic()))
                if resolve_targets and original_max is not None:
                    result["requestedMaxStars"] = max_stars
                    result["retrievedMaxStars"] = original_max
                    if max_stars > original_max or len(result.get("targets",[])) > max_stars:
                        result["truncated"] = True
                    result["targets"] = result.get("targets",[])[:max_stars]
                return result
            cached = cls._campaign_feed_cache.get(key)
            if cached:
                return reused(*cached)
            # A real service rate limit/CAPTCHA applies to every public campaign
            # request, even a changed maxStars/mode, until the cooldown expires.
            if cls._campaign_feed_rate_limit is not None:
                expires,previous = cls._campaign_feed_rate_limit
                if expires > now:
                    return reused(expires,{"ok":False,"networkStatus":"error","noticesCount":0,
                        "notices":[],"targets":[],"source":previous["source"],
                        "error":"AAVSO requested a cooldown; retry the public campaign feed later.",
                        "rejectedCampaignCount":0,"truncated":True,"rateLimited":True,
                        "fetchedAt":previous["fetchedAt"],"officialUrl":previous["officialUrl"]})
                cls._campaign_feed_rate_limit = None
            res = cls._fetch_active_campaign_feed_uncached(max_stars, resolve_targets)
            expires = time.monotonic() + cls._CAMPAIGN_FEED_COOLDOWN_SECONDS
            res["cachedWithinProcess"] = False
            res["cooldownSecondsRemaining"] = math.ceil(cls._CAMPAIGN_FEED_COOLDOWN_SECONDS)
            if resolve_targets:
                res["requestedMaxStars"] = max_stars
                res["retrievedMaxStars"] = max_stars
            cls._campaign_feed_cache[key] = (expires,copy.deepcopy(res),max_stars)
            if res.get("rateLimited"):
                cls._campaign_feed_rate_limit = (expires,copy.deepcopy(res))
            return res

    @classmethod
    def _fetch_active_campaign_feed_uncached(cls, max_stars=25, resolve_targets=True) -> Dict[str, Any]:
        """Current official active photometry campaigns, bounded public GETs only."""
        try:
            from backend.active_campaigns import fetch_active_campaigns, OFFICIAL_URL
        except ImportError:
            from active_campaigns import fetch_active_campaigns, OFFICIAL_URL
        deadline = time.monotonic() + 35.0
        max_bytes = 2 * 1024 * 1024
        stop_rate_limited = threading.Event()

        def waf_action(headers):
            return next((str(value).strip().lower() for key,value in (headers or {}).items()
                         if str(key).lower() == "x-amzn-waf-action"), "")

        def fetch_text(url):
            if stop_rate_limited.is_set():
                raise RuntimeError("AAVSO requested a cooldown; no further campaign requests")
            parsed = urllib.parse.urlsplit(url)
            if (parsed.scheme != "https" or parsed.hostname not in ("apps.aavso.org", "vsx.aavso.org")
                    or parsed.port not in (None, 443) or parsed.username or parsed.password):
                raise ValueError("Untrusted public campaign URL")
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("Public campaign retrieval exceeded its time budget")
            req = urllib.request.Request(url, headers={"User-Agent": f"SeestarAstroLab/{APP_VERSION}"})
            try:
                if stop_rate_limited.is_set():
                    raise RuntimeError("AAVSO requested a cooldown; no further campaign requests")
                with cls._urlopen_with_ssl_fallback(req, timeout=min(6.0, remaining)) as resp:
                    if (getattr(resp, "status", None) == 429
                            or waf_action(getattr(resp,"headers",None)) in ("captcha","challenge")):
                        stop_rate_limited.set()
                        raise RuntimeError("AAVSO rate limit or CAPTCHA; retry later")
                    final_url = urllib.parse.urlsplit(resp.geturl()) if hasattr(resp, "geturl") else parsed
                    if (final_url.scheme != "https" or final_url.hostname != parsed.hostname
                            or final_url.port not in (None,443) or final_url.username or final_url.password):
                        raise ValueError("Untrusted public campaign redirect")
                    raw = resp.read(max_bytes + 1)
                    if len(raw) > max_bytes:
                        raise ValueError("Public campaign response exceeds byte limit")
            except urllib.error.HTTPError as exc:
                if exc.code == 429 or (exc.code == 405 and waf_action(exc.headers) in ("captcha","challenge")):
                    stop_rate_limited.set()
                raise
            return raw.decode("utf-8-sig", errors="strict")

        now = datetime.datetime.now(datetime.timezone.utc)
        try:
            res = fetch_active_campaigns(fetch_text, now.date(), max_stars, resolve_targets)
        except Exception as exc:
            res = {"ok":False,"networkStatus":"error","noticesCount":0,"notices":[],"targets":[],
                   "error":f"Active campaign retrieval failed: {exc}","rejectedCampaignCount":0,"truncated":False}
        res["source"] = "AAVSO Active Campaigns"
        res["fetchedAt"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        res["officialUrl"] = OFFICIAL_URL
        res["rateLimited"] = stop_rate_limited.is_set()
        if res["rateLimited"]:
            res["truncated"] = True
            res["error"] = (res.get("error") or "") + "; AAVSO rate limit or CAPTCHA; retry later"
        res["error"] = AstroLabDiagnosticLogger.sanitize_text(res.get("error") or "")
        return res

    @classmethod
    def fetch_live_aavso_notices(cls) -> Dict[str, Any]:
        """Public active photometry campaign list; no target coordinate lookups."""
        return cls._fetch_active_campaign_feed(resolve_targets=False)

    _IAU_CONSTELLATIONS = {
        "And", "Ant", "Aps", "Aqr", "Aql", "Ara", "Ari", "Aur", "Boo", "Cae",
        "Cam", "Cnc", "CVn", "CMa", "CMi", "Cap", "Car", "Cas", "Cen", "Cep",
        "Cet", "Cha", "Cir", "Col", "Com", "CrA", "CrB", "Crv", "Crt", "Cru",
        "Cyg", "Del", "Dor", "Dra", "Equ", "Eri", "For", "Gem", "Gru", "Her",
        "Hor", "Hya", "Hyi", "Ind", "Lac", "Leo", "LMi", "Lep", "Lib", "Lup",
        "Lyn", "Lyr", "Men", "Mic", "Mon", "Mus", "Nor", "Oct", "Oph", "Ori",
        "Pav", "Peg", "Per", "Phe", "Pic", "Psc", "PsA", "Pup", "Pyx", "Ret",
        "Sge", "Sgr", "Sco", "Scl", "Sct", "Ser", "Sex", "Tau", "Tel", "Tri",
        "TrA", "Tuc", "UMa", "UMi", "Vel", "Vir", "Vol", "Vul",
    }

    @classmethod
    def _urlopen_with_ssl_fallback(cls, req_or_url, timeout: float = 8.0):
        """HTTPS with verified TLS; auth never follows cross-host/non-HTTPS redirects."""
        req = req_or_url if isinstance(req_or_url, urllib.request.Request) else urllib.request.Request(req_or_url)
        original = urllib.parse.urlparse(req.full_url)
        auth = req.has_header("Authorization")
        if auth and (original.scheme != "https" or original.hostname not in {"apps.aavso.org", "targettool.aavso.org"}):
            raise ValueError("Credentials may only be sent to their authorized HTTPS host")
        class SameHostRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, request, fp, code, msg, headers, newurl):
                dest=urllib.parse.urlparse(newurl)
                if dest.scheme != "https" or dest.hostname != original.hostname or dest.username or dest.password or dest.port not in (None,443):
                    raise urllib.error.HTTPError(newurl,403,"Rejected credential redirect",headers,fp)
                return super().redirect_request(request,fp,code,msg,headers,newurl)
        def open_verified(context):
            if auth:
                opener=urllib.request.build_opener(urllib.request.HTTPSHandler(context=context),SameHostRedirect())
                return opener.open(req,timeout=timeout)
            return urllib.request.urlopen(req_or_url, timeout=timeout, context=context)
        try:
            return open_verified(cls._build_ssl_context())
        except urllib.error.URLError as ue:
            if isinstance(getattr(ue,"reason",None), _ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(ue):
                return open_verified(_ssl.create_default_context())
            raise
        except _ssl.SSLCertVerificationError:
            return open_verified(_ssl.create_default_context())

    @staticmethod
    def _build_ssl_context():
        try:
            import ssl
            try:
                import certifi
                return ssl.create_default_context(cafile=certifi.where())
            except Exception:
                return ssl.create_default_context()
        except Exception:
            return None

    @staticmethod
    def _parse_ra_dec_to_deg(val: Any, is_ra: bool = True) -> Optional[float]:
        """Преобразует RA/Dec из десятичных градусов или строкового формата HH:MM:SS / ±DD:MM:SS в градусы."""
        if val is None:
            return None
        if isinstance(val, (int, float)):
            fval = float(val)
            if is_ra and 0.0 <= fval <= 360.0:
                return fval
            if (not is_ra) and -90.0 <= fval <= 90.0:
                return fval
            return None
        s = str(val).strip()
        if not s:
            return None
        try:
            fval = float(s)
            if is_ra and 0.0 <= fval <= 360.0:
                return fval
            if (not is_ra) and -90.0 <= fval <= 90.0:
                return fval
            return None
        except ValueError:
            pass
        parts = re.split(r"[:\s°'\"hmsHMS]+", s.strip())
        parts = [p for p in parts if p]
        if len(parts) < 2:
            return None
        try:
            sign = -1.0 if s.strip().startswith("-") else 1.0
            d0 = abs(float(parts[0]))
            m0 = float(parts[1]) if len(parts) > 1 else 0.0
            s0 = float(parts[2]) if len(parts) > 2 else 0.0
            val_deg = d0 + m0 / 60.0 + s0 / 3600.0
            if is_ra:
                return (val_deg * 15.0) % 360.0
            return sign * val_deg
        except Exception:
            return None

    @classmethod
    def _extract_stars_from_notice_title(cls, title: str) -> List[str]:
        """Извлекает обозначения переменных звёзд (GCVS/Nova/AT/SN/NSV) из заголовка AAVSO Alert Notice."""
        if not title:
            return []
        found: List[str] = []
        seen = set()

        def _add(name: str):
            clean = re.sub(r"\s+", " ", name.strip())
            key = clean.lower()
            if clean and key not in seen:
                seen.add(key)
                found.append(clean)

        # 1) GCVS-style: V1405 Cas, T CrB, SS Cyg, alpha Ori, chi Cyg, Nova Cas 2024
        gcvs_re = re.compile(
            r"\b(V\d{3,5}|[R-Z]|[A-Z]{2}|Nova|SN|AT)\s+([A-Za-z]{2,3})(?:\s+(20\d{2}))?\b"
        )
        for m in gcvs_re.finditer(title):
            prefix, con, yr = m.group(1), m.group(2), m.group(3)
            if con in cls._IAU_CONSTELLATIONS:
                if prefix in ("Nova", "SN", "AT") and yr:
                    _add(f"{prefix} {con} {yr}")
                elif prefix not in ("SN", "AT"):
                    _add(f"{prefix} {con}")

        # 2) Catalog designations: NSV 12345, AT 2025abc, SN 2025xyz, ASASSN-24ab, ZTF24...
        cat_re = re.compile(
            r"\b((?:NSV|HD|HIP|BD|TYC|TOI|TIC)\s*\d{3,7}|(?:AT|SN)\s*20\d{2}[a-z]{1,4}|ASASSN-\d{2}[a-z]{2,4})\b"
        )
        for m in cat_re.finditer(title):
            _add(m.group(1))

        return found

    @classmethod
    def _resolve_stars_via_simbad_batch(cls, star_names: List[str]) -> Dict[str, Dict[str, Any]]:
        """Пакетно разрешает J2000.0 RA/Dec и тип звёзд через SIMBAD TAP (ADQL)."""
        if not star_names:
            return {}
        safe_names = [s.replace("'", "''") for s in star_names[:30]]
        in_clause = ",".join(f"'{s}'" for s in safe_names)
        adql = (
            "SELECT ident.id, basic.main_id, basic.ra, basic.dec, basic.otype_txt, allfluxes.V "
            "FROM ident "
            "JOIN basic ON ident.oidref = basic.oid "
            "LEFT JOIN allfluxes ON allfluxes.oidref = basic.oid "
            f"WHERE ident.id IN ({in_clause})"
        )
        params = urllib.parse.urlencode({
            "request": "doQuery",
            "lang": "ADQL",
            "format": "json",
            "query": adql,
        })
        ssl_ctx = cls._build_ssl_context()
        resolved: Dict[str, Dict[str, Any]] = {}
        for endpoint in (
            "https://simbad.cds.unistra.fr/simbad/sim-tap/sync",
            "https://simbad.cfa.harvard.edu/simbad/sim-tap/sync",
        ):
            try:
                req = urllib.request.Request(
                    f"{endpoint}?{params}",
                    headers={"User-Agent": f"SeestarAstroLab/{APP_VERSION}"},
                )
                with cls._urlopen_with_ssl_fallback(req, timeout=7.0) as resp:
                    j = json.loads(resp.read().decode("utf-8", errors="replace"))
                meta = [c.get("name") for c in (j.get("metadata") or [])]
                for row in (j.get("data") or []):
                    rec = dict(zip(meta, row))
                    ra_v = cls._parse_ra_dec_to_deg(rec.get("ra"), is_ra=True)
                    dec_v = cls._parse_ra_dec_to_deg(rec.get("dec"), is_ra=False)
                    if ra_v is None or dec_v is None:
                        continue
                    ident_id = str(rec.get("id") or rec.get("main_id") or "").strip()
                    if not ident_id:
                        continue
                    v_mag = rec.get("V")
                    mag_str = f"{float(v_mag):.1f} V (SIMBAD)" if isinstance(v_mag, (int, float)) else "Campaign Live"
                    info = {
                        "ra": round(ra_v, 6),
                        "dec": round(dec_v, 6),
                        "otype": str(rec.get("otype_txt") or "Var*").strip(),
                        "magRange": mag_str,
                        "mainId": str(rec.get("main_id") or ident_id).strip(),
                    }
                    resolved[ident_id.lower()] = info
                    norm = PhotometryBackendEngine.normalize_star_for_vsp(ident_id).lower()
                    if norm:
                        resolved[norm] = info
                if resolved:
                    return resolved
            except Exception:
                continue
        return resolved

    @classmethod
    def fetch_live_aavso_campaign_targets(cls, max_stars: int = 25) -> Dict[str, Any]:
        """Official active photometry campaigns with exact, verified VSX target IDs."""
        return cls._fetch_active_campaign_feed(max_stars=max_stars, resolve_targets=True)

    @classmethod
    def fetch_aavso_target_tool_targets(cls, api_key: str, obs_section: str = "all") -> Dict[str, Any]:
        """
        Вариант 2 (официальный AAVSO Target Tool API v1.0.0):
        GET https://targettool.aavso.org/TargetTool/api/v1/targets?obs_section=all
        HTTP Basic Auth: username = personal API key, password = 'api_token'.
        """
        clean_key = str(api_key or "").strip()
        if not clean_key:
            return {
                "ok": False,
                "errorCode": "missing_key",
                "error": "AAVSO Target Tool API key is empty.",
                "targets": [],
                "count": 0,
            }

        sec_param = urllib.parse.quote(str(obs_section or "all").strip() or "all")
        url = f"https://targettool.aavso.org/TargetTool/api/v1/targets?obs_section={sec_param}"
        auth_token = base64.b64encode(f"{clean_key}:api_token".encode("utf-8")).decode("ascii")
        req = urllib.request.Request(
            url,
            headers={
                "Authorization": f"Basic {auth_token}",
                "Accept": "application/json",
                "User-Agent": f"SeestarAstroLab/{APP_VERSION}",
            },
        )
        def _handle_http_code(code: int, reason: str = ""):
            if code in (401, 403):
                return {
                    "ok": False,
                    "errorCode": "invalid_key",
                    "error": f"HTTP {code}: Invalid or unauthorized AAVSO Target Tool API key.",
                    "targets": [],
                    "count": 0,
                }
            if code == 429:
                return {
                    "ok": False,
                    "errorCode": "rate_limited",
                    "error": "HTTP 429: AAVSO Target Tool API rate limit (1000 req/hr) exceeded.",
                    "targets": [],
                    "count": 0,
                }
            return {
                "ok": False,
                "errorCode": f"http_{code}",
                "error": f"HTTP {code}: {reason or 'Server error'}",
                "targets": [],
                "count": 0,
            }

        raw = ""
        rate_rem = ""
        last_err = None

        # Transport 1: standard urllib with SSL fallback (extended 20s timeout)
        try:
            with cls._urlopen_with_ssl_fallback(req, timeout=20.0) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                rate_rem = resp.headers.get("X-Rate-Limit-Remaining", "")
        except urllib.error.HTTPError as he:
            return _handle_http_code(getattr(he, "code", 0), str(getattr(he, "reason", "")))
        except Exception as e:
            last_err = e

        # Never pass credentials via command-line arguments or disable TLS verification.
        # If both verified TLS contexts fail, surface the actual network failure.
        if not raw and last_err is not None:
            return {
                "ok": False,
                "errorCode": "network_error",
                "error": f"Network error connecting to targettool.aavso.org: {last_err}",
                "targets": [],
                "count": 0,
            }

        try:
            payload = json.loads(raw)
        except Exception as e:
            return {
                "ok": False,
                "errorCode": "parse_error",
                "error": f"Invalid JSON from AAVSO Target Tool API: {e}",
                "targets": [],
                "count": 0,
            }

        if isinstance(payload, list):
            rows = payload
        elif isinstance(payload, dict):
            rows = payload.get("targets") or payload.get("results") or payload.get("data") or []
        else:
            rows = []

        targets: List[Dict[str, Any]] = []
        for rec in rows:
            if not isinstance(rec, dict):
                continue
            star_name = str(rec.get("star_name") or rec.get("name") or rec.get("star") or "").strip()
            if not star_name:
                continue
            ra_deg = cls._parse_ra_dec_to_deg(rec.get("ra"), is_ra=True)
            dec_deg = cls._parse_ra_dec_to_deg(rec.get("dec"), is_ra=False)
            if ra_deg is None or dec_deg is None:
                continue
            con = str(rec.get("constellation") or rec.get("con") or "").strip()
            if not con:
                parts = star_name.split()
                con = parts[-1] if (len(parts) >= 2 and parts[-1] in cls._IAU_CONSTELLATIONS) else "AAVSO"
            is_prio = bool(rec.get("priority"))
            solar_conj = bool(rec.get("solar_conjunction"))
            raw_ldp = rec.get("last_data_point")
            if isinstance(raw_ldp, (int, float)) and raw_ldp > 100000000:
                try:
                    last_dp = datetime.datetime.fromtimestamp(float(raw_ldp), tz=datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
                except Exception:
                    last_dp = str(raw_ldp)
            else:
                last_dp = str(raw_ldp or "").strip()
            raw_sec = rec.get("obs_section") or rec.get("observing_section") or rec.get("section") or ""
            if isinstance(raw_sec, list):
                obs_sec = ", ".join(str(x).strip() for x in raw_sec if str(x).strip() and str(x).strip().lower() != "none")
            else:
                obs_sec = str(raw_sec).strip()
            var_type = str(rec.get("var_type") or rec.get("type") or obs_sec or "AAVSO Target Tool").strip()
            auid = str(rec.get("auid") or "").strip()
            min_m = rec.get("min_mag")
            max_m = rec.get("max_mag")
            # AAVSO names brightness maxima/minima, not the numerical ordering
            # of magnitudes. Retain the supplied bounds without inventing a
            # second endpoint when a value is absent or not a finite number.
            def _magnitude_bound(value):
                try:
                    return finite_number(value)
                except (TypeError, ValueError):
                    return None
            bright_mag, faint_mag = _magnitude_bound(max_m), _magnitude_bound(min_m)
            if bright_mag is not None and faint_mag is not None:
                bright_mag, faint_mag = sorted((bright_mag, faint_mag))
                mag_range = f"{bright_mag:g}–{faint_mag:g} mag"
            elif rec.get("mag_range"):
                mag_range = str(rec.get("mag_range"))
            else:
                mag_range = "Target Tool Live"

            desc_bits = []
            if obs_sec:
                desc_bits.append(f"Section: {obs_sec}")
            if last_dp:
                desc_bits.append(f"Last obs: {last_dp[:16]} UTC")
            if solar_conj:
                desc_bits.append("Solar conjunction")
            desc_str = " • ".join(desc_bits) if desc_bits else "Live AAVSO Target Tool observing target"

            targets.append({
                "star": star_name,
                "alias": obs_sec or "AAVSO Target Tool",
                "type": var_type,
                "auid": auid,
                "con": con,
                "ra": round(ra_deg, 6),
                "dec": round(dec_deg, 6),
                "magRange": mag_range,
                "brightMag": bright_mag,
                "faintMag": faint_mag,
                "chart": "",
                "kname": "",
                "kmag": "",
                "priority": "🔴 LIVE PRIORITY" if is_prio else "🟢 LIVE Target Tool",
                "desc": desc_str,
                "comment": desc_str,
                "isLiveTargetTool": True,
                "isHighPriority": is_prio,
                "lastDataPoint": last_dp,
                "solarConjunction": solar_conj,
                "obsSection": obs_sec,
            })

        return {
            "ok": True,
            "source": "AAVSO Target Tool API v1.0.0",
            "count": len(targets),
            "rateLimitRemaining": rate_rem,
            "targets": targets,
            "error": "",
        }

    @classmethod
    def fetch_aavso_light_curve(
        cls,
        star_name: str,
        days_back: int = 180,
        api_token: str = "",
        user_obscode: str = "",
        max_points: int = 3000,
    ) -> Dict[str, Any]:
        """
        Загружает УЖЕ ИЗВЕСТНУЮ кривую блеска звезды из базы AAVSO AID:
        1) Официальный AAVSO REST API v2: GET https://apps.aavso.org/v2/api/observations/photometry/?target=...
        2) Официальный веб-эндпоинт кривых блеска AAVSO:
           GET https://vsx.aavso.org/index.php?view=api.delim&ident=...&fromjd=...&tojd=...&delimiter=%5E
        Разделяет измерения и пределы чувствительности (fainter-than):
          - `otherObserversPoints` (данные других участников AAVSO);
          - `userAavsoPoints` (точки в базе AAVSO с кодом `user_obscode`).
        Также подгружает локально сохранённые ранее сконвертированные точки пользователя
        из папки `<Папка_программы>/Converted_Photometry_Storage/`.
        КРИТИЧЕСКОЕ ПРАВИЛО: Если в AAVSO данных нет — НИКОГДА не выдумывает точки!
        Возвращает явное сообщение об ошибке.
        """
        clean_star = PhotometryBackendEngine.normalize_star_for_vsp(star_name)
        if not clean_star:
            return {
                "ok": False,
                "hasAavsoData": False,
                "error": "Не указано имя звезды (STARID) для запроса кривой блеска из AAVSO.",
                "otherObserversPoints": [],
                "userAavsoPoints": [],
                "otherObserversUpperLimits": [],
                "userAavsoUpperLimits": [],
                "totalAavsoPoints": 0,
                "totalAavsoUpperLimits": 0,
                "otherObserversUpperLimitCount": 0,
                "userAavsoUpperLimitCount": 0,
                "rejectedMalformedAavsoRows": 0,
                "localConvertedHistory": cls.get_converted_history(""),
            }

        now_jd = (time.time() / 86400.0) + 2440587.5
        days_back = max(10, min(36500, int(days_back or 180)))
        from_jd = now_jd - days_back
        u_obs = str(user_obscode or "").strip().upper()
        tok = str(api_token or "").strip()

        band_map = {
            "0": "Vis.", "2": "V", "3": "B", "4": "R", "5": "I",
            "7": "U", "8": "CV", "9": "CR", "21": "TB", "22": "TG",
            "23": "TR", "41": "SG", "42": "SR", "43": "SI",
            "50": "TB", "51": "TG", "52": "TR",
        }

        raw_points: List[Dict[str, Any]] = []
        raw_limits: List[Dict[str, Any]] = []
        source_used = ""
        public_rejected = 0
        api_rejected = 0

        def parse_magnitude(value, flag_values):
            """A threshold is never a measured magnitude; reject contradictory flags."""
            text = str(value).strip()
            prefix_limit = text.startswith("<")
            mag = finite_number(text[1:].strip() if prefix_limit else value)
            parsed_flags = []
            for flag in flag_values:
                if isinstance(flag, bool):
                    parsed_flags.append(flag)
                elif isinstance(flag, (int, float)) and flag in (0, 1):
                    parsed_flags.append(bool(flag))
                elif isinstance(flag, str) and flag.strip().lower() in ("0", "1", "true", "false"):
                    parsed_flags.append(flag.strip().lower() in ("1", "true"))
                else:
                    raise ValueError("Invalid AAVSO fainter-than flag")
            if parsed_flags and (len(set(parsed_flags)) != 1 or (prefix_limit and not parsed_flags[0])):
                raise ValueError("Contradictory AAVSO fainter-than flag")
            return mag, prefix_limit or bool(parsed_flags and parsed_flags[0])

        def observation_csv_rows(text):
            """Use requested caret delimiter; accept a well-formed legacy comma response.

            The public AAVSO endpoint does not reliably quote free text in comma
            responses. Reject entire shifted/truncated rows, not their late fields.
            Parse each physical line independently so an invalid quote cannot absorb
            a following observation. A quoted delimiter within one field is valid.
            """
            lines = text.splitlines()
            if not lines:
                raise ValueError("Unexpected empty AAVSO response without header")
            delimiter = "^" if "^" in lines[0] else ","
            columns = [str(x).strip().lower() for x in next(_csv.reader([lines[0]], delimiter=delimiter, strict=True))]
            fields = set(columns)
            if (not columns or "" in fields or len(fields) != len(columns)
                    or "jd" not in fields or len(fields & {"mag", "magnitude"}) != 1):
                raise ValueError("Unexpected AAVSO response (invalid observation CSV header)")
            for line in lines[1:]:
                if not line.strip():
                    continue
                try:
                    values = next(_csv.reader([line], delimiter=delimiter, strict=True))
                except (_csv.Error, StopIteration):
                    yield None
                    continue
                yield dict(zip(columns, values)) if len(values) == len(columns) else None

        flag_names = ("fainterthan", "fainter_than")
        network_errors: List[str] = []

        t0_lc = time.time()
        ssl_ctx = cls._build_ssl_context()
        eff_max = max(50, min(30000, int(max_points or 3000)))
        AstroLabDiagnosticLogger.log_event(
            "INFO",
            "AAVSO_CURVE",
            f"Start fetch_aavso_light_curve star={clean_star}",
            {"rawStar": star_name, "daysBack": days_back, "fromJd": round(from_jd, 3), "nowJd": round(now_jd, 3), "hasToken": bool(tok), "obscode": u_obs},
        )

        # Official VSX public routes; the old www route may redirect to the current host.
        # Retry only on transport/unexpected-response failure, never treat HTML as empty data.
        public_ok = False
        for endpoint in ("https://vsx.aavso.org/index.php", "https://www.aavso.org/vsx/index.php"):
            try:
                q_params = {
                    "DateFormat": "Julian",
                    "RequestedBands": "",
                    "view": "api.delim",
                    "ident": clean_star,
                    "fromjd": f"{from_jd:.4f}",
                    "tojd": f"{now_jd:.4f}",
                    "delimiter": "^",
                }
                url = f"{endpoint}?{urllib.parse.urlencode(q_params)}"
                req = urllib.request.Request(
                    url,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/128.0.0.0 Safari/537.36",
                        "Accept": "text/plain,text/csv,*/*",
                    },
                )
                with cls._urlopen_with_ssl_fallback(req, timeout=18.0) as resp:
                    raw = resp.read(16 * 1024 * 1024 + 1)
                    if len(raw) > 16 * 1024 * 1024:
                        raise ValueError("AAVSO response exceeds byte limit")
                    csv_text = raw.decode("utf-8-sig", errors="replace")
                delim_pts: List[Dict[str, Any]] = []
                delim_limits: List[Dict[str, Any]] = []
                rejected_here = 0
                for row in observation_csv_rows(csv_text):
                    if row is None:
                        rejected_here += 1
                        continue
                    try:
                        jd_v = finite_number(row.get("jd"))
                        mag_v, is_limit = parse_magnitude(row.get("magnitude", row.get("mag")),
                                                          [row[key] for key in flag_names if key in row])
                        if not from_jd <= jd_v <= now_jd + 0.01:
                            continue
                        raw_err = row.get("uncertainty") or row.get("uncert")
                        try:
                            err_v = finite_number(raw_err)
                            if err_v <= 0: err_v = None
                        except (ValueError, TypeError): err_v = None
                        band_v = str(row.get("band") or "UNKNOWN").strip()
                        # AID public CSV uses "by"; retain the older observer-code field names.
                        obs_v = next((str(row.get(key) or "").strip().upper()
                                      for key in ("by", "observer code", "obscode")
                                      if str(row.get(key) or "").strip()), "")
                        point = {
                            "jd": round(jd_v, 6),
                            "mag": round(mag_v, 4),
                            "merr": round(err_v, 4) if not is_limit and err_v is not None else None,
                            "band": band_map.get(band_v, band_v),
                            "obscode": obs_v,
                            "source": "AAVSO_DELIM",
                            "time_scale": "JD_UTC",
                            "mtype": str(row.get("measurement type") or row.get("measurement_type") or row.get("mtype") or "UNKNOWN").upper(),
                            "transformed": str(row.get("transformed") or row.get("trans") or "UNKNOWN").upper(),
                            "utc": cls.jd_to_utc_str(jd_v),
                            "upper_limit": is_limit,
                            "fainterThan": is_limit,
                        }
                        (delim_limits if is_limit else delim_pts).append(point)
                    except (ValueError, TypeError, KeyError, OverflowError):
                        rejected_here += 1
                public_rejected = max(public_rejected, rejected_here)
                if rejected_here and not (delim_pts or delim_limits):
                    raise ValueError("AAVSO observation CSV has malformed rows and no usable observations")
                if delim_pts or delim_limits:
                    delim_pts.sort(key=lambda x: x["jd"])
                    delim_limits.sort(key=lambda x: x["jd"])
                    # Keep newest measurements and limits separately; limits must not
                    # crowd genuine measurements out of the statistical series.
                    raw_points = delim_pts[-eff_max:]
                    raw_limits = delim_limits[-eff_max:]
                    source_used = f"AAVSO AID (api.delim, {len(raw_points)}/{len(delim_pts)} measured, {len(raw_limits)}/{len(delim_limits)} limits)"
                public_ok = True
                break
            except Exception as e:
                network_errors.append(f"AAVSO AID api.delim: {e}")
                AstroLabDiagnosticLogger.log_event("WARN", "AAVSO_DELIM", f"Channel 1 failed for {clean_star}: {e}")

        # Канал 2 (резерв, если api.delim не ответил или задан токен): AAVSO REST API v2 с пагинацией
        if len(raw_points) < 20 and tok:
            try:
                q = urllib.parse.urlencode({"target": clean_star, "page_size": "200"})
                next_url: Optional[str] = f"https://apps.aavso.org/v2/api/observations/photometry/?{q}"
                req_headers = {"User-Agent": f"SeestarAstroLab/{APP_VERSION}", "Accept": "application/json"}
                if tok:
                    req_headers["Authorization"] = f"Token {tok}"
                api_pts: List[Dict[str, Any]] = []
                api_limits: List[Dict[str, Any]] = []
                pages_fetched = 0
                while next_url and pages_fetched < 6 and len(api_pts) < eff_max:
                    _parsed_next = urllib.parse.urlparse(next_url)
                    _host_next = (_parsed_next.hostname or "").lower()
                    if (_parsed_next.scheme != "https" or _host_next != "apps.aavso.org" or _parsed_next.username or _parsed_next.password or _parsed_next.port not in (None, 443)):
                        raise ValueError("Rejected untrusted AAVSO pagination URL")
                    req = urllib.request.Request(next_url, headers=req_headers)
                    with cls._urlopen_with_ssl_fallback(req, timeout=8.0) as resp:
                        raw = resp.read(4 * 1024 * 1024 + 1)
                        if len(raw) > 4 * 1024 * 1024:
                            raise ValueError("AAVSO page exceeds byte limit")
                        data = json.loads(raw.decode("utf-8", errors="replace"))
                    pages_fetched += 1
                    api_rows = data.get("results")
                    if not isinstance(api_rows, list):
                        raise ValueError("Unexpected AAVSO v2 result schema")
                    for item in api_rows:
                        if not isinstance(item, dict):
                            api_rejected += 1
                            continue
                        try:
                            jd_v = finite_number(item["jd_dbl"])
                            normalized_flags = [v for k, v in item.items() if str(k).lower() in flag_names]
                            mag_v, is_limit = parse_magnitude(item["magnitude"], normalized_flags)
                            if not from_jd <= jd_v <= now_jd + 0.01:
                                continue
                            try:
                                err_v=finite_number(item.get("uncertainty"))
                                if err_v <= 0: err_v=None
                            except (ValueError,TypeError): err_v=None
                            b_raw = str(item.get("band") or "UNKNOWN")
                            point = {
                                "jd": round(jd_v, 6),
                                "mag": round(mag_v, 4),
                                "merr": round(err_v, 4) if not is_limit and err_v is not None else None,
                                "band": band_map.get(b_raw, b_raw),
                                "obscode": str(item.get("obscode") or "").strip().upper(),
                                "source": "AAVSO_API_V2",
                                "time_scale": "JD_UTC",
                                "mtype": str(item.get("measurement_type") or item.get("mtype") or "UNKNOWN").upper(),
                                "transformed": item.get("transformed", "UNKNOWN"),
                                "utc": cls.jd_to_utc_str(jd_v),
                                "upper_limit": is_limit,
                                "fainterThan": is_limit,
                            }
                            (api_limits if is_limit else api_pts).append(point)
                        except (ValueError, TypeError, KeyError, OverflowError):
                            api_rejected += 1
                    next_url = data.get("next")
                selected_api = False
                if len(api_pts) > len(raw_points):
                    api_pts.sort(key=lambda x: x["jd"])
                    raw_points = api_pts[-eff_max:]
                    selected_api = True
                if len(api_limits) > len(raw_limits):
                    api_limits.sort(key=lambda x: x["jd"])
                    raw_limits = api_limits[-eff_max:]
                    selected_api = True
                if selected_api:
                    sources = {point["source"] for point in raw_points + raw_limits}
                    source_used = f"AAVSO API v2 ({len(raw_points)} measured, {len(raw_limits)} limits, {pages_fetched} pages)"
                    if "AAVSO_DELIM" in sources:
                        source_used += " + AAVSO AID (api.delim)"
            except Exception as e:
                network_errors.append(f"AAVSO API v2: {e}")
                AstroLabDiagnosticLogger.log_event("WARN", "AAVSO_API_V2", f"Channel 2 failed for {clean_star}: {e}")

        raw_points.sort(key=lambda x: x["jd"])
        other_pts = [p for p in raw_points if not u_obs or p.get("obscode") != u_obs]
        user_aavso_pts = [p for p in raw_points if u_obs and p.get("obscode") == u_obs]
        raw_limits.sort(key=lambda x: x["jd"])
        other_limits = [p for p in raw_limits if not u_obs or p.get("obscode") != u_obs]
        user_limits = [p for p in raw_limits if u_obs and p.get("obscode") == u_obs]

        local_history = cls.get_converted_history(clean_star)
        has_aavso = bool(raw_points or raw_limits)
        rejected_rows = public_rejected + api_rejected
        if rejected_rows:
            network_errors.append(f"AAVSO: {rejected_rows} malformed observation rows excluded")

        aavso_err_msg = ""
        if not has_aavso:
            detail = f" ({'; '.join(network_errors)})" if network_errors else ""
            aavso_err_msg = (
                (f"Не удалось подтвердить наличие данных AAVSO (сетевой сбой){detail}" if network_errors and (not public_ok or rejected_rows) else
                f"В базе AAVSO (AID) нет доступных наблюдений для звезды «{clean_star}» за последние {days_back} сут.")

            )

        AstroLabDiagnosticLogger.log_event(
            "INFO" if has_aavso else "WARN",
            "AAVSO_CURVE",
            f"Done fetch_aavso_light_curve star={clean_star} hasData={has_aavso} other={len(other_pts)} user={len(user_aavso_pts)} local={local_history.get('totalPoints', 0)} source={source_used or 'none'} ms={int((time.time()-t0_lc)*1000)}",
            {"errors": network_errors} if network_errors else None,
        )
        return {
            "ok": has_aavso or local_history.get("hasData", False),
            "star": clean_star,
            "hasAavsoData": has_aavso,
            "sourceUsed": source_used,
            "totalAavsoPoints": len(raw_points),
            "otherObserversCount": len(other_pts),
            "userAavsoCount": len(user_aavso_pts),
            "otherObserversPoints": other_pts,
            "userAavsoPoints": user_aavso_pts,
            "totalAavsoUpperLimits": len(raw_limits),
            "otherObserversUpperLimitCount": len(other_limits),
            "userAavsoUpperLimitCount": len(user_limits),
            "otherObserversUpperLimits": other_limits,
            "userAavsoUpperLimits": user_limits,
            "rejectedMalformedAavsoRows": rejected_rows,
            "localConvertedHistory": local_history,
            "aavsoError": aavso_err_msg,
            "networkErrors": [AstroLabDiagnosticLogger.sanitize_text(x) for x in network_errors],
            "networkStatus": "partial" if has_aavso and network_errors else ("error" if network_errors and (not public_ok or rejected_rows) and not has_aavso else ("ok" if has_aavso else "no_data")),
        }

    @staticmethod
    def _parse_hms_dms(ra_val: Any, dec_val: Any) -> Tuple[float, float]:
        def _conv(v: Any, is_ra: bool) -> float:
            if isinstance(v, (int, float)):
                return float(v)
            s = str(v).strip().replace(":", " ")
            try:
                return float(s)
            except ValueError:
                pass
            parts = [float(p) for p in s.split() if p]
            if not parts:
                return 0.0
            sign = -1.0 if s.startswith("-") else 1.0
            deg = abs(parts[0]) + (parts[1] / 60.0 if len(parts) > 1 else 0.0) + (parts[2] / 3600.0 if len(parts) > 2 else 0.0)
            return deg * 15.0 if is_ra else sign * deg

        return _conv(ra_val, True), _conv(dec_val, False)


# ==============================================================================
# 4. ЛОКАЛЬНЫЙ REST JSON-RPC СЕРВЕР БЭКЕНДА (ДЛЯ WEBVIEW2 / ELECTRON / БРАУЗЕРА)
# ==============================================================================

    @staticmethod
    def _parse_semver_tuple(ver_str: str):
        # Same supported release/prerelease ordering as parseAstroSemver in
        # the WebView: stable > rc > beta > alpha, then the prerelease number.
        m = re.search(r"(\d+)\.(\d+)(?:\.(\d+))?(?:-([a-zA-Z]+)\.?(\d+)?)?", str(ver_str or "").strip())
        if not m:
            return (0, 0, 0, 3, 0)
        tag = (m.group(4) or "").lower()
        rank = 3 if not tag else 2 if tag.startswith("rc") else 1 if tag.startswith("beta") else 0
        return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0), rank, int(m.group(5) or 0))

    @classmethod
    def check_github_latest_release(cls, current_version: str = APP_VERSION) -> Dict[str, Any]:
        """
        Лёгкая однократная проверка новой версии на GitHub Releases.
        Не скачивает бинарные файлы, не запускает установщики, молча завершается при отсутствии сети.
        Сравнение строго remote > local (semver), чтобы локальные сборки не предлагали откат.
        """
        repo_releases_url = "https://github.com/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/latest"
        api_url = "https://api.github.com/repos/CosmoBehemothych/Seestar-AstroLab-AAVSO/releases/latest"
        latest_tag = ""
        release_url = repo_releases_url
        headers = {"User-Agent": f"SeestarAstroLab/{current_version}", "Accept": "application/vnd.github+json"}

        ssl_ctx = None
        try:
            import ssl
            try:
                import certifi
                ssl_ctx = ssl.create_default_context(cafile=certifi.where())
            except Exception:
                ssl_ctx = ssl.create_default_context()
        except Exception:
            ssl_ctx = None

        # Канал 1: лёгкий редирект github.com/.../releases/latest (без жёсткого лимита 60 req/hr API)
        try:
            req = urllib.request.Request(repo_releases_url, headers={"User-Agent": f"SeestarAstroLab/{current_version}"})
            with cls._urlopen_with_ssl_fallback(req, timeout=6.0) as resp:
                final_url = resp.geturl() or ""
                m = re.search(r"/releases/tag/([^/?#]+)", final_url)
                if m:
                    latest_tag = m.group(1).strip()
                    release_url = final_url
        except Exception as _bg_exc:
            try:
                AstroLabDiagnosticLogger.log_exception("BACKEND_HANDLED_ERR", "Handled backend exception", _bg_exc)
            except Exception:
                pass

        # Канал 2: fallback на GitHub REST API (если редирект не дал тег)
        if not latest_tag:
            try:
                req = urllib.request.Request(api_url, headers=headers)
                with cls._urlopen_with_ssl_fallback(req, timeout=6.0) as resp:
                    payload = json.loads(resp.read().decode("utf-8", errors="replace"))
                    latest_tag = str(payload.get("tag_name") or "").strip()
                    release_url = str(payload.get("html_url") or repo_releases_url).strip()
            except Exception:
                return {"ok": False, "updateAvailable": False, "currentVersion": current_version}

        if not latest_tag:
            return {"ok": False, "updateAvailable": False, "currentVersion": current_version}

        local_t = cls._parse_semver_tuple(current_version)
        remote_t = cls._parse_semver_tuple(latest_tag)
        update_avail = remote_t > local_t
        return {
            "ok": True,
            "updateAvailable": update_avail,
            "currentVersion": current_version,
            "latestVersion": latest_tag.lstrip("vV"),
            "latestTag": latest_tag,
            "releaseUrl": release_url,
        }


_AstroLabBackendRequestHandler = build_rpc_handler_class(
    app_version=APP_VERSION,
    photometry_engine_cls=PhotometryBackendEngine,
    storage_service_cls=AavsoNativeAndStorageService,
    diagnostic_logger_cls=AstroLabDiagnosticLogger,
)


def start_background_rpc_server(port: int = 18765, require_token: bool = True) -> Optional[ThreadingHTTPServer]:
    return start_rpc_server(
        handler_cls=_AstroLabBackendRequestHandler,
        diagnostic_logger_cls=AstroLabDiagnosticLogger,
        port=port,
        require_token=require_token,
    )
