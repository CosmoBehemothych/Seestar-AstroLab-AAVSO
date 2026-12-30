# -*- coding: utf-8 -*-
"""
[RU] Модуль схемы и валидации сырых CSV-файлов ZWO Seestar.
     Реализует чтение строго по заголовкам колонок (header -> index),
     скользящий детектор выбросов >3σ MAD, расчёт порога насыщения матрицы
     по модели телескопа и выдержке (5-й процентиль блеска) и проверку времени кадров.
[EN] ZWO Seestar raw CSV schema resolver, rolling 3-sigma MAD outlier detector,
     model-aware exposure saturation model (5th brightest percentile), and frame timing validator.
"""

import math
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple


# [RU] Канонические ключи колонок Seestar CSV и допустимые варианты заголовков ZWO
# [EN] Canonical Seestar CSV column keys and accepted ZWO header aliases
SEESTAR_COLUMN_ALIASES: Dict[str, Tuple[str, ...]] = {
    "name": ("name", "star", "starid", "object", "target"),
    "type": ("type", "star type", "role"),
    "ra": ("ra", "ra(deg)", "ra_deg", "ra (j2000)"),
    "dec": ("dec", "dec(deg)", "dec_deg", "dec (j2000)"),
    "ref_stars": ("valid reference stars", "ref stars", "refstars", "comparison stars"),
    "ref_mag": ("reference magnitude", "ref mag", "ref_mag"),
    "mag": ("mag(obs)", "mag", "magnitude", "obs mag"),
    "merr": ("mag(err)", "merr", "mag err", "error", "mag_err"),
    "x": ("x axis", "x", "x_pos", "x(px)"),
    "y": ("y axis", "y", "y_pos", "y(px)"),
    "exp": ("exp", "exposure", "exptime", "exp(s)"),
    "utc": ("exp start", "utc", "start time", "date-obs"),
    "jd_start": ("exp start(jd)", "jd start", "jd_start", "jd"),
    "mjd_start": ("exp start(mjd)", "mjd start", "mjd_start", "mjd"),
    "utc_end": ("exp end", "end time"),
    "jd_end": ("exp end(jd)", "jd end", "jd_end"),
    "jd_mid": ("jd mid", "exp mid(jd)", "jd_mid"),
    "source": ("source", "provenance"),
    "mjd_end": ("exp end(mjd)", "mjd end", "mjd_end"),
    "is_var": ("is variable", "variable", "is_variable"),
    "snr": ("snr", "s/n", "signal_to_noise"),
    # [RU] Опциональные колонки будущих прошивок ZWO (стэкинг и LP-фильтр)
    # [EN] Optional future ZWO firmware columns (stack frame count & LP filter state)
    "stack_frames": ("stack frames", "stack count", "stacked frames", "frames", "nstack"),
    "lp_filter": ("lp filter", "lp_filter", "filter", "dual band", "ircut"),
}

# [RU] Обязательные колонки для корректной фотометрической конвертации
# [EN] Mandatory columns required for valid photometric conversion
REQUIRED_SEESTAR_COLUMNS: Tuple[str, ...] = ("name", "type", "mag", "merr", "jd_start")

# [RU] Индексы классической 19-колоночной схемы ZWO Seestar (используются только для беззаголовочных фрагментов)
# [EN] Legacy 19-column positional map (used ONLY if raw headerless data rows are supplied)
LEGACY_19COL_MAP: Dict[str, int] = {
    "name": 0,
    "type": 1,
    "ra": 2,
    "dec": 3,
    "ref_stars": 4,
    "ref_mag": 5,
    "mag": 6,
    "merr": 7,
    "x": 8,
    "y": 9,
    "exp": 10,
    "utc": 11,
    "jd_start": 12,
    "mjd_start": 13,
    "utc_end": 14,
    "jd_end": 15,
    "mjd_end": 16,
    "is_var": 17,
    "snr": 18,
}

# [RU] Базовый порог насыщения матрицы при выдержке 10 с для каждой модели Seestar
#      (масштабируется формулой: threshold = base_10s + 2.5 * log10(EXP / 10))
# [EN] Baseline 10s saturation threshold (mag) per Seestar model
#      (scaled continuously via: threshold = base_10s + 2.5 * log10(EXP / 10))
SCOPE_SATURATION_BASE_10S: Dict[str, float] = {
    "S30": 6.4,
    "S30PLUS": 6.2,
    "S30PRO": 7.7,
    "S50": 7.0,
    "S50PRO": 6.8,
}


# Explicit GCVS genitive aliases; never match by substring or first letter.
_CONSTELLATIONS = dict(x.split(":") for x in (
"andromedae:and;antliae:ant;apodis:aps;aquarii:aqr;aquilae:aql;arae:ara;arietis:ari;aurigae:aur;"
"bootis:boo;caeli:cae;camelopardalis:cam;cancri:cnc;canum venaticorum:cvn;canis majoris:cma;canis minoris:cmi;"
"capricorni:cap;carinae:car;cassiopeiae:cas;centauri:cen;cephei:cep;ceti:cet;chamaeleontis:cha;circini:cir;"
"columbae:col;comae berenices:com;coronae australis:cra;coronae borealis:crb;corvi:crv;crateris:crt;crucis:cru;"
"cygni:cyg;delphini:del;doradus:dor;draconis:dra;equulei:equ;eridani:eri;fornacis:for;geminorum:gem;gruis:gru;"
"herculis:her;horologii:hor;hydrae:hya;hydri:hyi;indi:ind;lacertae:lac;leonis:leo;leonis minoris:lmi;"
"leporis:lep;librae:lib;lupi:lup;lyncis:lyn;lyrae:lyr;mensae:men;microscopii:mic;monocerotis:mon;muscae:mus;"
"normae:nor;octantis:oct;ophiuchi:oph;orionis:ori;pavonis:pav;pegasi:peg;persei:per;phoenicis:phe;pictoris:pic;"
"piscium:psc;piscis austrini:psa;puppis:pup;pyxidis:pyx;reticuli:ret;sagittae:sge;sagittarii:sgr;scorpii:sco;"
"sculptoris:scl;scuti:sct;serpentis:ser;sextantis:sex;tauri:tau;telescopii:tel;trianguli:tri;trianguli australis:tra;"
"tucanae:tuc;ursae majoris:uma;ursae minoris:umi;velorum:vel;virginis:vir;volantis:vol;vulpeculae:vul"
).split(";"))


def canonical_star_key(name: str) -> str:
    text = " ".join(re.sub(r"^v\*\s+", "", str(name or "").strip().lower()).split())
    tokens = text.split(" ", 1)
    if len(tokens) == 2 and tokens[1] in _CONSTELLATIONS:
        text = tokens[0] + " " + _CONSTELLATIONS[tokens[1]]
    return re.sub(r"[\s_-]", "", text)


def same_star_id(a: str, b: str) -> bool:
    x, y = canonical_star_key(a), canonical_star_key(b)
    return bool(x and y and x == y)


def finite_number(v: Any) -> Optional[float]:
    try:
        n = float(str(v).strip().replace(",", "."))
        return n if math.isfinite(n) else None
    except (TypeError, ValueError):
        return None


def angular_distance_arcsec(ra1, dec1, ra2, dec2) -> float:
    """Stable spherical separation, including wrap at RA=0 and near the poles."""
    vals = [finite_number(v) for v in (ra1, dec1, ra2, dec2)]
    if None in vals or abs(vals[1]) > 90 or abs(vals[3]) > 90:
        return math.inf
    a, d, b, e = map(math.radians, vals)
    h = math.sin((d-e)/2)**2 + math.cos(d)*math.cos(e)*math.sin((a-b)/2)**2
    return math.degrees(2*math.asin(math.sqrt(max(0., min(1., h))))) * 3600.


def select_target_candidate(candidates, target_name="", ra=None, dec=None, tolerance_arcsec=30.):
    """A blank row name is allowed only with matching coordinates and a known target.
    A conflicting non-empty name never gets renamed by coordinates alone."""
    if not target_name:
        return None
    known_pos = finite_number(ra) is not None and finite_number(dec) is not None
    hits = []
    for c in candidates:
        name = str(c.get("name") or "").strip()
        if name and not same_star_id(name, target_name):
            continue
        d = angular_distance_arcsec(c.get("ra"), c.get("dec"), ra, dec) if known_pos else None
        if known_pos and d <= tolerance_arcsec:
            hits.append((d, c))
        elif not known_pos and name and same_star_id(name, target_name):
            hits.append((0., c))
    hits.sort(key=lambda item: item[0])
    if not hits or (len(hits) > 1 and (not known_pos or hits[1][0] - hits[0][0] < 5.)):
        return None
    return hits[0][1]


class SeestarCsvSchemaError(ValueError):
    """[RU] Ошибка неизвестной или неполной схемы заголовков CSV Seestar."""

    def __init__(self, message: str, missing_columns: Optional[List[str]] = None, header_cols: Optional[List[str]] = None):
        super().__init__(message)
        self.missing_columns = list(missing_columns or [])
        self.header_cols = list(header_cols or [])


def _norm_header_token(raw: str) -> str:
    s = str(raw or "").strip().lstrip("\ufeff").lower()
    s = re.sub(r"\s+", " ", s)
    return s


def is_seestar_header_row(cols: Sequence[str]) -> bool:
    """[RU] Определяет, является ли строка заголовком таблицы Seestar CSV."""
    if not cols or len(cols) < 5:
        return False
    normed = [_norm_header_token(c) for c in cols]
    # Header never contains 'non-reference star' or 'reference star' as col 1
    if len(normed) > 1 and normed[1] in ("non-reference star", "reference star"):
        return False
    hits = 0
    all_aliases = {a for aliases in SEESTAR_COLUMN_ALIASES.values() for a in aliases}
    for tok in normed:
        if tok in all_aliases:
            hits += 1
    return hits >= 3


def resolve_seestar_csv_columns(header_cols: Sequence[str]) -> Dict[str, int]:
    """
    [RU] Преобразует строку заголовков CSV в словарь {canonical_key: col_index}.
         Выбрасывает SeestarCsvSchemaError, если обязательные колонки отсутствуют.
    [EN] Maps CSV header column names to canonical indices; raises SeestarCsvSchemaError if required columns are missing.
    """
    normed = [_norm_header_token(c) for c in header_cols]
    col_map: Dict[str, int] = {}
    for canonical_key, aliases in SEESTAR_COLUMN_ALIASES.items():
        for idx, tok in enumerate(normed):
            if tok in aliases:
                col_map[canonical_key] = idx
                break

    missing = [k for k in REQUIRED_SEESTAR_COLUMNS if k not in col_map]
    if missing:
        raise SeestarCsvSchemaError(
            f"Неизвестная схема CSV Seestar: отсутствуют обязательные колонки {', '.join(missing)}. "
            f"Найдены заголовки: {', '.join(str(c).strip() for c in header_cols[:20])}",
            missing_columns=missing,
            header_cols=[str(c).strip() for c in header_cols],
        )
    return col_map


def parse_seestar_csv_header_and_rows(
    csv_text: str,
    split_fn,
) -> Tuple[Dict[str, int], List[Tuple[int, List[str]]], bool]:
    """
    [RU] Единая точка разбора заголовка и строк Seestar CSV.
         Возвращает (col_map, data_rows[(1-based_line_no, cols)], has_header).
         Если в файле есть заголовок, но обязательных колонок нет — выбрасывает SeestarCsvSchemaError.
    [EN] Unified Seestar CSV header + row parser returning (col_map, data_rows, has_header).
    """
    raw_lines = (csv_text or "").splitlines()
    col_map: Optional[Dict[str, int]] = None
    has_header = False
    data_rows: List[Tuple[int, List[str]]] = []

    for idx, raw_line in enumerate(raw_lines):
        s = raw_line.strip()
        if not s or s.startswith("#"):
            continue
        # [FIRMWARE GUARD] Stop parsing if Seestar firmware appends a refData: reference-star footer block
        if s.lower().startswith("refdata:"):
            break
        cols = split_fn(s)
        if not cols:
            continue
        if col_map is None:
            if is_seestar_header_row(cols):
                col_map = resolve_seestar_csv_columns(cols)
                has_header = True
                continue
            # Check if first non-empty line is already a legacy 19-col data row
            if len(cols) >= 19 and cols[1].strip().lower() in ("non-reference star", "reference star"):
                col_map = dict(LEGACY_19COL_MAP)
                has_header = False
                data_rows.append((idx + 1, cols))
                continue
            # Unknown header format -> raise explicit schema error
            resolve_seestar_csv_columns(cols)
        else:
            data_rows.append((idx + 1, cols))

    if col_map is None:
        col_map = dict(LEGACY_19COL_MAP)
    return col_map, data_rows, has_header


def get_col(cols: Sequence[str], col_map: Dict[str, int], key: str, default: str = "") -> str:
    idx = col_map.get(key)
    if idx is None or idx < 0 or idx >= len(cols):
        return default
    return str(cols[idx]).strip()


def _median(vals: Sequence[float]) -> float:
    s = sorted(vals)
    n = len(s)
    return s[n // 2] if n % 2 == 1 else 0.5 * (s[n // 2 - 1] + s[n // 2])


def compute_percentile(vals: Sequence[float], pct: float = 5.0) -> Optional[float]:
    """[RU] Линейно-интерполированный процентиль (например, 5-й процентиль = ярчайшие точки сессии)."""
    clean = sorted(v for v in vals if math.isfinite(v))
    if not clean:
        return None
    if len(clean) == 1:
        return clean[0]
    p = max(0.0, min(100.0, float(pct))) / 100.0
    pos = p * (len(clean) - 1)
    lo = int(math.floor(pos))
    hi = min(len(clean) - 1, lo + 1)
    frac = pos - lo
    return clean[lo] * (1.0 - frac) + clean[hi] * frac


def compute_saturation_threshold(scope_model: str = "S50", exp_sec: Optional[float] = 10.0) -> float:
    """
    [RU] Порог риска перенасыщения матрицы Seestar (mag) с учётом модели телескопа и выдержки:
         threshold = base_10s(model) + 2.5 * log10(EXP / 10.0)
         (эквивалентно критерию из README: mag + 2.5*log10(EXP) < C_model).
    [EN] Model- and exposure-aware Seestar saturation threshold (mag):
         threshold = base_10s(model) + 2.5 * log10(EXP / 10.0).
    """
    code = str(scope_model or "S50").strip().upper().replace(" ", "").replace("_", "")
    base_10s = SCOPE_SATURATION_BASE_10S.get(code, 7.0)
    ev = float(exp_sec) if (exp_sec is not None and math.isfinite(float(exp_sec)) and float(exp_sec) > 0) else 10.0
    return round(base_10s + 2.5 * math.log10(ev / 10.0), 2)


def detect_rolling_mad_3sigma_outliers(mags: Sequence[float], window: int = 9) -> Dict[str, Any]:
    """
    [RU] Определяет статистические выбросы относительно СКОЛЬЗЯЩЕЙ медианы (> max(0.06, 3 * 1.4826 * local_MAD)).
         В отличие от глобальной медианы всей сессии, скользящее окно отслеживает реальные
         узкие минимумы затменных двойных (EA), вспышки и быстрый рост карликовых новых,
         отсекая только одиночные артефакты (спутники, облака, космические лучи).
    [EN] Rolling-window 3-sigma MAD outlier detector that preserves genuine eclipses/flares
         while flagging isolated single-frame spikes.
    """
    n = len(mags)
    if n < 6:
        return {
            "count": 0,
            "indices": set(),
            "median": round(_median(mags), 4) if n else None,
            "limit": None,
            "method": "rolling_mad_3sigma",
            "window": window,
        }

    # Global stats retained for backward-compatible summary reporting
    global_med = _median(mags)
    global_abs = [abs(m - global_med) for m in mags]
    global_mad = _median(global_abs) * 1.4826
    global_limit = max(0.06, 3.0 * (global_mad if global_mad > 0 else 0.05))

    half_w = max(2, int(window) // 2)
    bad_idx = set()
    for i in range(n):
        lo = max(0, i - half_w)
        hi = min(n, i + half_w + 1)
        # Ensure at least 5 points in the local window (including edges)
        if hi - lo < min(5, n):
            if lo == 0:
                hi = min(n, 5)
            else:
                lo = max(0, n - 5)
        # Leave-one-out local neighbors so a huge single-frame spike doesn't inflate its own local MAD
        neighbors = [mags[j] for j in range(lo, hi) if j != i]
        if len(neighbors) < 4:
            continue
        loc_med = _median(neighbors)
        loc_mad = _median([abs(x - loc_med) for x in neighbors]) * 1.4826
        loc_limit = max(0.06, 3.0 * (loc_mad if loc_mad > 0 else 0.02))
        if abs(mags[i] - loc_med) > loc_limit:
            bad_idx.add(i)

    return {
        "count": len(bad_idx),
        "indices": bad_idx,
        "median": round(global_med, 4),
        "limit": round(global_limit, 4),
        "method": "rolling_mad_3sigma",
        "window": window,
    }


def validate_frame_timing(
    jd_start: float,
    jd_end: Optional[float],
    exp_sec: Optional[float] = None,
) -> Dict[str, Any]:
    """
    [RU] Проверяет корректность временного интервала кадра:
         - наличие jd_end (предупреждение, если пусто — без тихой подстановки);
         - порядок времени jd_end >= jd_start (иначе строка бракуется);
         - согласие длительности (jd_end - jd_start) * 86400 с заявленной выдержкой EXP.
    """
    empty_end = jd_end is None
    eff_end = (jd_start + float(exp_sec) / 86400.0) if (empty_end and exp_sec is not None and math.isfinite(exp_sec) and exp_sec > 0) else (jd_start if empty_end else float(jd_end))
    if not (math.isfinite(jd_start) and math.isfinite(eff_end)) or not (2400000. <= jd_start < 2600000.):
        return {"valid": False, "reason": "invalid_jd", "emptyEnd": empty_end, "expMismatch": False}
    if empty_end and (exp_sec is None or not math.isfinite(exp_sec) or exp_sec <= 0):
        return {"valid": False, "reason": "unknown_exposure_midpoint", "emptyEnd": True, "expMismatch": False}
    if eff_end <= jd_start:
        return {"valid": False, "reason": "jd_end_before_jd_start", "emptyEnd": empty_end, "expMismatch": False}

    actual_sec = (eff_end - jd_start) * 86400.0
    exp_mismatch = False
    if not empty_end and exp_sec is not None and math.isfinite(exp_sec) and exp_sec > 0:
        # Allow realistic Seestar readout/stacking overhead (±max(5s, 50% of EXP))
        tol = max(5.0, 0.5 * exp_sec)
        if abs(actual_sec - exp_sec) > tol:
            exp_mismatch = True

    return {
        "valid": True,
        "reason": "",
        "emptyEnd": empty_end,
        "expMismatch": exp_mismatch,
        "actualSec": round(actual_sec, 2),
        "jdEndEffective": eff_end,
        "jdMidEffective": jd_start + (eff_end - jd_start)/2,
    }


def is_per_frame_seestar_csv(csv_text: str, split_row_fn=None) -> bool:
    """Returns True if the CSV contains per-frame Seestar 'reference star' calibration rows."""
    if not csv_text:
        return False
    low = csv_text.lower()
    return "reference star" in low and "non-reference star" in low


def recalibrate_per_frame_seestar_csvs(
    csv_texts: Sequence[str],
    target_name_hint: str = "",
    target_ra_deg: Optional[float] = None,
    target_dec_deg: Optional[float] = None,
) -> Dict[str, Any]:
    """
    [RU] Пакетный пересчёт покадровых CSV Seestar (Magnitude_..._HHMMSS.csv):
         1. Пропускает итоговые CSV (без строк 'reference star').
         2. Находит целевую звезду по имени ИЛИ ближайшую в радиусе ≤ 30″ к её координатам RA/DEC
            (устойчиво к кадрам, где Seestar оставил колонку Name пустой).
         3. Отбрасывает пересвеченные яркие опорные звёзды и пересчитывает Mag(obs) и Mag(err)
            целевой звезды по линейному хвосту ненасыщенных опорных.
    [EN] Batch-recalibrates per-frame Seestar CSVs by matching target via name or closest <= 30 arcsec
         coordinate match and rejecting saturated bright reference stars.
    """
    import csv as _csv
    import io as _io

    header_out = [
        "Name", "Type", "RA", "DEC", "Valid Reference Stars", "Reference magnitude",
        "Mag(obs)", "Mag(err)", "X Axis", "Y Axis", "EXP", "EXP start", "EXP start(JD)",
        "EXP start(MJD)", "EXP end", "EXP end(JD)", "EXP end(MJD)", "Is Variable", "SNR", "Source", "JD Mid",
    ]
    detected_target = str(target_name_hint or "").strip()

    _same_star = same_star_id

    # Pass 1: parse valid per-frame CSVs and infer target RA/DEC from named rows if not provided
    parsed_frames = []
    skipped_non_per_frame = 0
    inferred_coords: List[Tuple[float, float, str]] = []

    for txt in csv_texts:
        if not txt or not txt.strip():
            continue
        low = txt.lower()
        if "reference star" not in low or "non-reference star" not in low:
            skipped_non_per_frame += 1
            continue
        lines = [l for l in txt.splitlines() if l.strip()]
        if len(lines) < 2:
            skipped_non_per_frame += 1
            continue
        delim = ";" if lines[0].count(";") > lines[0].count(",") else ","
        reader = _csv.DictReader(_io.StringIO(txt), delimiter=delim)
        if not reader.fieldnames:
            skipped_non_per_frame += 1
            continue
        norm_fields = {fn.strip().lower(): fn for fn in reader.fieldnames if fn}
        rows = list(reader)
        parsed_frames.append((norm_fields, rows))

        def _g1(row, *cands):
            for c in cands:
                k = norm_fields.get(c)
                if k and row.get(k) is not None:
                    return str(row.get(k)).strip()
            return ""

        for row in rows:
            rtype = _g1(row, "type", "star type", "role").lower()
            rname = _g1(row, "name", "star", "starid", "object", "target")
            if rtype == "non-reference star" and rname:
                if not detected_target or _same_star(rname, detected_target):
                    try:
                        ra_v = float(_g1(row, "ra", "ra(deg)", "ra_deg", "ra (j2000)").replace(",", "."))
                        dec_v = float(_g1(row, "dec", "dec(deg)", "dec_deg", "dec (j2000)").replace(",", "."))
                        if math.isfinite(ra_v) and math.isfinite(dec_v):
                            inferred_coords.append((ra_v, dec_v, rname))
                    except ValueError:
                        pass

    ref_ra = target_ra_deg
    ref_dec = target_dec_deg
    names = {canonical_star_key(c[2]) for c in inferred_coords}
    if not detected_target and len(names) == 1:
        detected_target = inferred_coords[0][2]
    if (ref_ra is None or ref_dec is None) and inferred_coords and detected_target:
        compatible = [c for c in inferred_coords if same_star_id(c[2], detected_target)]
        if compatible:
            rr = [math.radians(c[0]) for c in compatible]
            ref_ra = math.degrees(math.atan2(sum(math.sin(t) for t in rr), sum(math.cos(t) for t in rr))) % 360.
            ref_dec = _median([c[1] for c in compatible])

    # Pass 2: extract exact target row (by name or closest <= 30 arcsec) & recalibrate
    clean_rows: List[Tuple[float, List[str]]] = []
    zp_shifts: List[float] = []
    sat_counts: List[int] = []
    tot_refs: List[int] = []
    skipped_other_star = 0
    seen_jd_keys: set = set()
    skipped_duplicates = 0

    for norm_fields, rows in parsed_frames:
        def _gf(row: Dict[str, str], *cands: str) -> str:
            for c in cands:
                k = norm_fields.get(c)
                if k and row.get(k) is not None:
                    return str(row.get(k)).strip()
            return ""

        ref_pairs: List[Tuple[float, float]] = []
        candidates = []

        for row in rows:
            rtype = _gf(row, "type", "star type", "role").lower()
            rname = _gf(row, "name", "star", "starid", "object", "target")
            if rtype == "reference star":
                try:
                    rmag = float(_gf(row, "reference magnitude", "ref mag", "ref_mag").replace(",", "."))
                    omag = float(_gf(row, "mag(obs)", "mag", "magnitude", "obs mag").replace(",", "."))
                    if math.isfinite(rmag) and math.isfinite(omag):
                        ref_pairs.append((rmag, omag))
                except ValueError:
                    pass
            elif rtype == "non-reference star":
                candidates.append({"name": rname,
                                   "ra": finite_number(_gf(row, "ra", "ra(deg)", "ra_deg", "ra (j2000)")),
                                   "dec": finite_number(_gf(row, "dec", "dec(deg)", "dec_deg", "dec (j2000)")),
                                   "row": row})

        if len(ref_pairs) < 3:
            skipped_non_per_frame += 1
            continue
        selected = select_target_candidate(candidates, detected_target, ref_ra, ref_dec)
        target_row = selected["row"] if selected else None
        if target_row is None:
            skipped_other_star += 1
            continue

        tname = _gf(target_row, "name", "star", "starid", "object", "target") or detected_target or "TARGET"
        if not detected_target and tname != "TARGET":
            detected_target = tname

        try:
            t_mag = float(_gf(target_row, "mag(obs)", "mag", "magnitude", "obs mag").replace(",", "."))
            t_merr = float(_gf(target_row, "mag(err)", "merr", "mag err", "error", "mag_err").replace(",", "."))
            t_jd_s = float(_gf(target_row, "exp start(jd)", "jd start", "jd_start", "jd").replace(",", "."))
        except ValueError:
            continue

        exp_text = _gf(target_row, "exp", "exposure", "exptime", "exp(s)")
        exp_val = finite_number(re.sub(r"[sS]$", "", exp_text).strip())
        jd_end_raw = _gf(target_row, "exp end(jd)", "jd end", "jd_end")
        timing = validate_frame_timing(t_jd_s, finite_number(jd_end_raw), exp_val)
        if not timing["valid"] or (jd_end_raw and finite_number(jd_end_raw) is None) or timing["expMismatch"] or not (math.isfinite(t_mag) and math.isfinite(t_merr) and t_merr > 0.):
            skipped_non_per_frame += 1
            continue
        jd_key = round(timing["jdMidEffective"] * 1_000_000)
        if jd_key in seen_jd_keys:
            skipped_duplicates += 1
            continue
        seen_jd_keys.add(jd_key)

        t_snr_s = _gf(target_row, "snr", "s/n", "signal_to_noise").replace(",", ".")
        t_snr = finite_number(t_snr_s) or 0.

        by_faint = sorted(ref_pairs, key=lambda p: p[0], reverse=True)
        tail = by_faint[:max(3, min(6, len(by_faint) // 2 + 1))]
        tail_med = _median([om - rm for rm, om in tail])
        linear = [(rm, om, om - rm) for rm, om in ref_pairs if abs((om - rm) - tail_med) <= 0.12]
        if len(linear) < 3:
            skipped_non_per_frame += 1
            continue
        n_lin = len(linear)
        n_sat = len(ref_pairs) - n_lin
        lin_diffs = [x[2] for x in linear]
        delta_zp = _median(lin_diffs)
        mad = _median([abs(d - delta_zp) for d in lin_diffs]) * 1.4826
        zp_err = mad / math.sqrt(max(1, n_lin))
        # Preserve original error conservatively; CSV cannot establish detector noise or
        # distinguish a true saturation residual from colour or blending.
        phot_err = 1.085736 / t_snr if t_snr > 0 else t_merr
        new_merr = max(t_merr, math.hypot(phot_err, zp_err))
        zp_shifts.append(delta_zp)
        sat_counts.append(n_sat)
        tot_refs.append(len(ref_pairs))

        mag_clean = t_mag - delta_zp
        out_row = [
            tname,
            "Non-reference star",
            _gf(target_row, "ra", "ra(deg)", "ra_deg", "ra (j2000)"),
            _gf(target_row, "dec", "dec(deg)", "dec_deg", "dec (j2000)"),
            str(n_lin),
            "/",
            f"{mag_clean:.6f}",
            f"{new_merr:.6f}",
            _gf(target_row, "x axis", "x", "x_pos", "x(px)"),
            _gf(target_row, "y axis", "y", "y_pos", "y(px)"),
            exp_text,
            _gf(target_row, "exp start", "utc", "start time", "date-obs"),
            f"{t_jd_s:.6f}",
            _gf(target_row, "exp start(mjd)", "mjd start", "mjd_start", "mjd"),
            _gf(target_row, "exp end", "end time"),
            f"{timing['jdEndEffective']:.6f}",
            _gf(target_row, "exp end(mjd)", "mjd end", "mjd_end"),
            _gf(target_row, "is variable", "variable", "is_variable") or "true",
            f"{t_snr:.6f}" if t_snr > 0 else "",
            "SEESTAR_PAIRED_CSV", f"{timing['jdMidEffective']:.6f}",
        ]
        clean_rows.append((t_jd_s, out_row))

    clean_rows.sort(key=lambda x: x[0])
    buf = _io.StringIO()
    w = _csv.writer(buf, lineterminator="\n")
    w.writerow(header_out)
    for _, r in clean_rows:
        w.writerow(r)

    med_shift = _median(zp_shifts) if zp_shifts else 0.0
    avg_sat = (sum(sat_counts) / len(sat_counts)) if sat_counts else 0.0
    avg_tot = (sum(tot_refs) / len(tot_refs)) if tot_refs else 0.0
    return {
        "csvText": buf.getvalue(),
        "framesProcessed": len(clean_rows),
        "skippedNonPerFrame": skipped_non_per_frame,
        "skippedOtherStar": skipped_other_star,
        "skippedDuplicates": skipped_duplicates,
        "targetName": detected_target,
        "medianZpShiftMag": round(med_shift, 4),
        "avgSaturatedRefs": round(avg_sat, 1),  # legacy key: actual physical saturation is NOT established by CSV
        "avgAnomalousRefs": round(avg_sat, 1),
        "saturationVerified": False,
        "source": "SEESTAR_PAIRED_CSV",
        "qualityNote": "CSV residual heuristic only; no raw ADU or independent check-star verification.",
        "avgTotalRefs": round(avg_tot, 1),
    }
