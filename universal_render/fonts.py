# universal_render/fonts.py
"""
Script-aware font management: per-script candidate tables, glyph-coverage
validation, and automatic font fallback.

Resolution order for a piece of text:

1. Explicit ``font_path``  (registered, its family used directly)
2. Explicit ``font_family`` (validated for coverage; falls back if it
   cannot draw the text and fallback is allowed)
3. Per-script default set via set_script_font()
4. First installed candidate from SCRIPT_FONT_CANDIDATES that covers
   the text
5. The package default font
"""
from __future__ import annotations

import os
import unicodedata
from dataclasses import dataclass, asdict, field
from typing import Any, Dict, List, Optional, Sequence

from .backend import ensure_qt_application
from .scripts import (
    COMMON,
    INHERITED,
    detect_char_script,
    detect_script,
    han_font_script,
    segment_runs,
)

try:
    from PySide6.QtGui import (
        QFont,
        QFontDatabase,
        QFontMetrics,
        QRawFont,
    )
    QT_FONT_AVAILABLE = True
    QT_FONT_IMPORT_ERROR = None
except Exception as e:  # pragma: no cover
    QFont = None
    QFontDatabase = None
    QFontMetrics = None
    QRawFont = None
    QT_FONT_AVAILABLE = False
    QT_FONT_IMPORT_ERROR = e


# ---------------------------------------------------------------------
# Candidate tables
# ---------------------------------------------------------------------
# Ordered per script: fonts shipped with Windows first (guaranteed on the
# primary target platform), then Noto families (common on Linux/CI and
# easy to install anywhere), then legacy/system alternatives.

SCRIPT_FONT_CANDIDATES: Dict[str, List[str]] = {
    "Bengali": [
        "Nirmala UI", "Kohinoor Bangla", "Bangla Sangam MN", "Bangla MN", "Noto Sans Bengali", "Noto Serif Bengali",
        "SolaimanLipi", "Kalpurush", "Nikosh", "Vrinda", "Siyam Rupali",
        "Hind Siliguri", "Mukti", "Akaash", "Lohit Bengali",
    ],
    "Devanagari": [
        "Nirmala UI", "Kohinoor Devanagari", "Devanagari Sangam MN", "ITF Devanagari", "Devanagari MT", "Noto Sans Devanagari", "Noto Serif Devanagari",
        "Mangal", "Hind", "Lohit Devanagari", "Aparajita",
    ],
    "Tamil": [
        "Nirmala UI", "Tamil Sangam MN", "Tamil MN", "Noto Sans Tamil", "Latha", "Vijaya", "Lohit Tamil",
    ],
    "Telugu": [
        "Nirmala UI", "Kohinoor Telugu", "Telugu Sangam MN", "Telugu MN", "Noto Sans Telugu", "Gautami", "Vani", "Lohit Telugu",
    ],
    "Kannada": [
        "Nirmala UI", "Kannada Sangam MN", "Kannada MN", "Noto Sans Kannada", "Tunga", "Lohit Kannada",
    ],
    "Malayalam": [
        "Nirmala UI", "Malayalam Sangam MN", "Malayalam MN", "Noto Sans Malayalam", "Kartika", "Lohit Malayalam",
    ],
    "Gujarati": [
        "Nirmala UI", "Kohinoor Gujarati", "Gujarati Sangam MN", "Gujarati MT", "Noto Sans Gujarati", "Shruti", "Lohit Gujarati",
    ],
    "Gurmukhi": [
        "Nirmala UI", "Gurmukhi Sangam MN", "Gurmukhi MN", "Mukta Mahee", "Noto Sans Gurmukhi", "Raavi", "Lohit Gurmukhi",
    ],
    "Odia": [
        "Nirmala UI", "Oriya Sangam MN", "Oriya MN", "Noto Sans Oriya", "Kalinga", "Lohit Odia",
    ],
    "Sinhala": [
        "Nirmala UI", "Sinhala Sangam MN", "Sinhala MN", "Noto Sans Sinhala", "Iskoola Pota",
    ],
    "Arabic": [
        "Segoe UI", "Geeza Pro", "Al Nile", "Baghdad", "SF Arabic", "Noto Naskh Arabic", "Noto Sans Arabic",
        "Tahoma", "Traditional Arabic", "Arial",
    ],
    "Hebrew": [
        "Segoe UI", "Arial Hebrew", "Lucida Grande", "SF Hebrew", "Noto Sans Hebrew", "David", "Tahoma", "Arial",
    ],
    "Thai": [
        "Leelawadee UI", "Thonburi", "Ayuthaya", "Sukhumvit Set", "Noto Sans Thai", "Tahoma", "Angsana New",
    ],
    "Lao": [
        "Leelawadee UI", "Lao Sangam MN", "Lao MN", "Noto Sans Lao", "Lao UI", "DokChampa",
    ],
    "Khmer": [
        "Leelawadee UI", "Khmer Sangam MN", "Khmer MN", "Noto Sans Khmer", "Khmer UI", "DaunPenh",
    ],
    "Myanmar": [
        "Myanmar Text", "Myanmar Sangam MN", "Myanmar MN", "Noto Sans Myanmar", "Padauk",
    ],
    "Tibetan": [
        "Microsoft Himalaya", "Kailasa", "Noto Serif Tibetan", "Noto Sans Tibetan",
    ],
    "Ethiopic": [
        "Ebrima", "Kefa", "Noto Sans Ethiopic", "Nyala",
    ],
    "Georgian": [
        "Sylfaen", "Helvetica Neue", "Noto Sans Georgian", "Segoe UI",
    ],
    "Armenian": [
        "Sylfaen", "Mshtakan", "Noto Sans Armenian", "Segoe UI",
    ],
    "Han": [
        "Microsoft YaHei", "PingFang SC", "Hiragino Sans GB", "Heiti SC", "STHeiti", "Songti SC", "Noto Sans CJK SC", "Noto Sans SC", "SimSun",
    ],
    "Hiragana": [
        "Yu Gothic", "Hiragino Sans", "Hiragino Kaku Gothic ProN", "Meiryo", "Noto Sans CJK JP", "Noto Sans JP", "MS Gothic",
    ],
    "Katakana": [
        "Yu Gothic", "Hiragino Sans", "Hiragino Kaku Gothic ProN", "Meiryo", "Noto Sans CJK JP", "Noto Sans JP", "MS Gothic",
    ],
    "Hangul": [
        "Malgun Gothic", "Apple SD Gothic Neo", "AppleGothic", "Noto Sans CJK KR", "Noto Sans KR", "Gulim",
    ],
    "Bopomofo": [
        "Microsoft JhengHei", "PingFang TC", "Noto Sans CJK TC", "Noto Sans TC", "Microsoft YaHei",
    ],
    # Right-to-left scripts besides Arabic and Hebrew
    "Syriac": [
        "Segoe UI Historic", "Estrangelo Edessa", "Noto Sans Syriac", "Noto Sans Syriac Eastern",
        "Noto Sans Syriac Western",
    ],
    "Thaana": ["MV Boli", "Noto Sans Thaana", "Faruma"],
    "NKo": ["Ebrima", "Noto Sans NKo", "Noto Sans NKo Unjoined"],
    "Samaritan": ["Segoe UI Historic", "Noto Sans Samaritan"],
    "Mandaic": ["Noto Sans Mandaic"],
    "Hanifi_Rohingya": ["Noto Sans Hanifi Rohingya"],
    "Adlam": ["Ebrima", "Noto Sans Adlam", "Noto Sans Adlam Unjoined"],
    # Other living scripts
    "Cherokee": ["Gadugi", "Plantagenet Cherokee", "Noto Sans Cherokee"],
    "Canadian_Aboriginal": ["Gadugi", "Euphemia UCAS", "Euphemia", "Noto Sans Canadian Aboriginal"],
    "Mongolian": ["Mongolian Baiti", "Noto Sans Mongolian"],
    "Limbu": ["Nirmala UI", "Noto Sans Limbu"],
    "Tai_Le": ["Microsoft Tai Le", "Noto Sans Tai Le"],
    "New_Tai_Lue": ["Microsoft New Tai Lue", "Noto Sans New Tai Lue"],
    "Tai_Tham": ["Noto Sans Tai Tham"],
    "Balinese": ["Noto Sans Balinese", "Noto Serif Balinese"],
    "Sundanese": ["Noto Sans Sundanese"],
    "Lepcha": ["Noto Sans Lepcha"],
    "Ol_Chiki": ["Nirmala UI", "Noto Sans Ol Chiki"],
    "Tifinagh": ["Ebrima", "Noto Sans Tifinagh"],
    "Yi": ["Microsoft Yi Baiti", "Noto Sans Yi"],
    "Lisu": ["Segoe UI", "Noto Sans Lisu"],
    "Vai": ["Ebrima", "Noto Sans Vai"],
    "Bamum": ["Noto Sans Bamum"],
    "Syloti_Nagri": ["Noto Sans Syloti Nagri"],
    "Saurashtra": ["Noto Sans Saurashtra"],
    "Kayah_Li": ["Noto Sans Kayah Li"],
    "Javanese": ["Javanese Text", "Noto Sans Javanese"],
    "Cham": ["Noto Sans Cham"],
    "Tai_Viet": ["Noto Sans Tai Viet"],
    "Meetei_Mayek": ["Nirmala UI", "Noto Sans Meetei Mayek"],
    "Osage": ["Gadugi", "Noto Sans Osage"],
    "Chakma": ["Nirmala UI", "Noto Sans Chakma"],
    "Greek": [
        "Segoe UI", "Helvetica Neue", "Helvetica", "Noto Sans", "Arial", "DejaVu Sans",
    ],
    "Cyrillic": [
        "Segoe UI", "Helvetica Neue", "Helvetica", "Noto Sans", "Arial", "DejaVu Sans",
    ],
    "Latin": [
        "Segoe UI", "Helvetica Neue", "Helvetica", "Noto Sans", "Arial", "DejaVu Sans",
    ],
    COMMON: [
        "Segoe UI", "Noto Sans", "Arial", "DejaVu Sans",
    ],
}


# ---------------------------------------------------------------------
# Module state
# ---------------------------------------------------------------------

_DEFAULT_FONT_FAMILY = "Segoe UI"
_DEFAULT_FONT_PATH: Optional[str] = None

# User-pinned per-script overrides (script -> family)
_SCRIPT_FONT_OVERRIDES: Dict[str, str] = {}

_REGISTERED_FONT_FILES: List[str] = []
_REGISTERED_FONT_FAMILIES: Dict[str, List[str]] = {}  # font_path -> families

# Cache: (script, text-key) -> resolved family
_RESOLVE_CACHE: Dict[Any, str] = {}
_RESOLVE_CACHE_MAX = 1024


@dataclass
class FontValidationResult:
    ok: bool
    requested_family: Optional[str] = None
    requested_path: Optional[str] = None
    resolved_family: Optional[str] = None
    path_registered: bool = False
    family_exists: bool = False
    covers_sample: bool = False
    sample_text: Optional[str] = None
    warnings: List[str] = field(default_factory=list)
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


# ---------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------

def _ensure_font_runtime() -> None:
    ensure_qt_application()
    if not QT_FONT_AVAILABLE:
        raise RuntimeError(
            "Qt font classes are not available. "
            f"Original import error: {QT_FONT_IMPORT_ERROR}"
        )


def _normalize_path(path: str) -> str:
    return os.path.abspath(os.path.expanduser(path))


def _clear_resolution_caches() -> None:
    """Forget resolved families on both the Qt and the native path."""
    _RESOLVE_CACHE.clear()
    try:
        from .native import _clear_caches
        _clear_caches()
    except Exception:  # pragma: no cover
        pass


def script_candidates(script: str, context: str = "") -> List[str]:
    """
    Ordered candidate families for ``script``: the pinned override, then
    the candidate table. For Han, ``context`` (the whole string) decides
    the regional table that is tried first: Japanese fonts when the text
    has kana, Korean fonts when it has Hangul.
    """
    out: List[str] = []
    override = _SCRIPT_FONT_OVERRIDES.get(script)
    if override:
        out.append(override)
    if script == "Han" and context:
        regional = han_font_script(context)
        if regional != "Han":
            pinned = _SCRIPT_FONT_OVERRIDES.get(regional)
            if pinned:
                out.append(pinned)
            out.extend(SCRIPT_FONT_CANDIDATES.get(regional, []))
    out.extend(SCRIPT_FONT_CANDIDATES.get(script, []))
    return list(dict.fromkeys(out))


def _cache_put(key: Any, family: str) -> None:
    if len(_RESOLVE_CACHE) >= _RESOLVE_CACHE_MAX:
        _RESOLVE_CACHE.clear()
    _RESOLVE_CACHE[key] = family


# ---------------------------------------------------------------------
# Font registration / listing
# ---------------------------------------------------------------------

def register_font(font_path: str) -> List[str]:
    """
    Register a font file (.ttf/.otf) with Qt and return its family names.
    """
    _ensure_font_runtime()
    path = _normalize_path(font_path)

    if path in _REGISTERED_FONT_FAMILIES:
        return list(_REGISTERED_FONT_FAMILIES[path])

    if not os.path.isfile(path):
        raise FileNotFoundError(f"Font file not found: {path}")

    font_id = QFontDatabase.addApplicationFont(path)
    if font_id < 0:
        raise RuntimeError(f"Qt failed to load font file: {path}")

    families = list(QFontDatabase.applicationFontFamilies(font_id))
    try:  # make the file visible to native Matplotlib text as well
        from .native import register_native_font
        register_native_font(path)
    except Exception:
        pass
    _REGISTERED_FONT_FILES.append(path)
    _REGISTERED_FONT_FAMILIES[path] = families
    _RESOLVE_CACHE.clear()
    return families


def register_fonts(font_paths: Sequence[str]) -> Dict[str, List[str]]:
    """Register multiple font files; returns {path: families}."""
    return {p: register_font(p) for p in font_paths}


def list_available_fonts() -> List[str]:
    """All font families Qt can see on this system."""
    _ensure_font_runtime()
    return [str(f) for f in QFontDatabase.families()]


def list_registered_fonts() -> Dict[str, List[str]]:
    """Font files registered through register_font()."""
    return {p: list(f) for p, f in _REGISTERED_FONT_FAMILIES.items()}


def family_exists(family: str) -> bool:
    """True if a family with this (case-insensitive) name is installed."""
    _ensure_font_runtime()
    target = family.strip().lower()
    return any(str(f).strip().lower() == target for f in QFontDatabase.families())


# ---------------------------------------------------------------------
# Glyph coverage
# ---------------------------------------------------------------------

def font_covers_text(family: str, text: str, min_ratio: float = 1.0) -> bool:
    """
    True if ``family`` itself (font merging disabled) has glyphs for the
    script characters in ``text``.

    Common characters (spaces, digits, punctuation) are ignored so that
    a Bengali font is not rejected for missing a rarely used symbol.
    ``min_ratio`` allows tolerance, e.g. 0.9 accepts fonts covering 90%
    of the sampled characters.
    """
    _ensure_font_runtime()

    font = QFont(family)
    font.setStyleStrategy(QFont.StyleStrategy.NoFontMerging)
    raw = QRawFont.fromFont(font)
    if not raw.isValid():
        return False

    checked = 0
    covered = 0
    seen = set()
    for ch in str(text):
        if ch in seen:
            continue
        seen.add(ch)
        script = detect_char_script(ch)
        if script in (COMMON, INHERITED):
            continue
        checked += 1
        # Pass the integer codepoint: PySide6's QChar overload misresolves
        # single-character strings and reports False for supported glyphs.
        if raw.supportsCharacter(ord(ch)):
            covered += 1
        if checked >= 64:  # sampling cap for very long strings
            break

    if checked == 0:
        return True
    return (covered / checked) >= min_ratio


# ---------------------------------------------------------------------
# Script-level resolution
# ---------------------------------------------------------------------

def set_script_font(script: str, family: str) -> None:
    """
    Pin a font family for a script, taking priority over the candidate
    table. Example: set_script_font("Bengali", "Kalpurush").
    """
    _SCRIPT_FONT_OVERRIDES[script] = family
    _clear_resolution_caches()


def get_script_font(script: str) -> Optional[str]:
    """Return the pinned family for a script, if any."""
    return _SCRIPT_FONT_OVERRIDES.get(script)


def find_font_for_script(
    script: str,
    sample_text: Optional[str] = None,
    preferred: Optional[str] = None,
    context: Optional[str] = None,
) -> str:
    """
    Return the best installed font family for ``script``.

    Checks, in order: ``preferred``, the pinned override, each entry of
    SCRIPT_FONT_CANDIDATES. A candidate must be installed and (when
    ``sample_text`` is given) cover its script characters. Falls back to
    the package default family when nothing matches. ``context`` is the
    full string a run came from (defaults to ``sample_text``); for Han it
    selects Japanese or Korean fonts, see script_candidates().
    """
    _ensure_font_runtime()

    context = context if context is not None else (sample_text or "")
    key = ("script", script, sample_text, preferred, context)
    cached = _RESOLVE_CACHE.get(key)
    if cached is not None:
        return cached

    candidates: List[str] = []
    if preferred:
        candidates.append(preferred)
    candidates.extend(script_candidates(script, context))
    candidates.append(_DEFAULT_FONT_FAMILY)

    # Judge coverage on this script's own characters. A mixed label such
    # as "Emotion, আবেগ, عاطفة" has no single font for all of it; the
    # primary font only has to cover its own script, and Qt's font
    # merging draws the other runs.
    sample = sample_text or ""
    own = "".join(ch for ch in sample if detect_char_script(ch) == script)
    sample = own or sample

    for family in candidates:
        if not family_exists(family):
            continue
        if sample and not font_covers_text(family, sample):
            continue
        _cache_put(key, family)
        return family

    # No listed candidate covers it: scan every installed family. This is
    # what keeps macOS and unusual Linux setups working when the tables do
    # not know the local font names.
    if sample:
        for family in list_available_fonts():
            if not _scannable(family):
                continue
            if font_covers_text(family, sample):
                _cache_put(key, family)
                return family

    # Nothing covers it; return an installed default and let Qt's own font
    # merging find some glyph source at draw time.
    fallback = _installed_default_family()
    _cache_put(key, fallback)
    return fallback


def _scannable(family: str) -> bool:
    """
    Fonts the full scan may pick: not hidden system faces (".SF ..."),
    not vertical-writing faces ("@MS Gothic"), and not bitmap fonts such
    as Windows' 8514oem or Terminal, which Qt reports as covering every
    character but draws through a legacy code page.
    """
    if family.startswith((".", "@")):
        return False
    try:
        return bool(QFontDatabase.isSmoothlyScalable(family))
    except Exception:  # pragma: no cover
        return True


def _installed_default_family() -> str:
    """The package default if installed, else the first installed Latin font."""
    for family in [_DEFAULT_FONT_FAMILY, *SCRIPT_FONT_CANDIDATES["Latin"]]:
        if family_exists(family):
            return family
    families = list_available_fonts()
    return families[0] if families else _DEFAULT_FONT_FAMILY


def auto_font_fallback(text: str, preferred: Optional[str] = None) -> str:
    """
    Pick a font family for ``text`` automatically.

    The dominant script is detected, then resolved through
    find_font_for_script() with ``text`` itself as the coverage sample.
    """
    script = detect_script(text)
    return find_font_for_script(script, sample_text=text, preferred=preferred)


def resolve_fonts_for_runs(text: str) -> List[Dict[str, str]]:
    """
    For mixed-script text, return one entry per contiguous font run with the font
    that would be used: [{"text", "script", "family"}, ...].

    Rendering itself draws the whole string with the dominant-script
    font and lets Qt shape each run (with font merging covering the
    rest); this function exists for diagnostics and evaluation tables.
    """
    out = []
    for run in segment_runs(text):
        family = find_font_for_script(run.script, sample_text=run.text,
                                      context=text)
        # Qt can merge another font while painting, but native consumers
        # need an explicit fallback for punctuation in a script run.
        common = {ch for ch in run.text if detect_char_script(ch) == COMMON
                  and unicodedata.category(ch)[0] in "PNS"}
        replacements = {}
        if common:
            primary = QRawFont.fromFont(QFont(family))
            missing = {ch for ch in common if not primary.supportsCharacter(ord(ch))}
            if missing:
                installed = list_available_fonts()
                preferred = SCRIPT_FONT_CANDIDATES.get("Latin", [])
                candidates = dict.fromkeys([*preferred, *installed])
                for candidate in candidates:
                    if candidate not in installed or candidate == family:
                        continue
                    raw = QRawFont.fromFont(QFont(candidate))
                    covered = {ch for ch in missing if raw.supportsCharacter(ord(ch))}
                    replacements.update(dict.fromkeys(covered, candidate))
                    missing -= covered
                    if not missing:
                        break
        if not replacements:
            out.append({"text": run.text, "script": run.script, "family": family})
            continue
        for ch in run.text:
            selected = replacements.get(ch, family)
            if out and out[-1]["script"] == run.script and out[-1]["family"] == selected:
                out[-1]["text"] += ch
            else:
                out.append({"text": ch, "script": run.script, "family": selected})
    return out


# ---------------------------------------------------------------------
# Default font / general resolution
# ---------------------------------------------------------------------

def set_default_font(font_family: Optional[str] = None, font_path: Optional[str] = None) -> str:
    """
    Set the package-wide default family (used for Latin/Common text and
    as the last-resort fallback). A ``font_path`` is registered first.
    """
    global _DEFAULT_FONT_FAMILY, _DEFAULT_FONT_PATH

    if font_path:
        families = register_font(font_path)
        _DEFAULT_FONT_PATH = _normalize_path(font_path)
        if not font_family and families:
            font_family = families[0]

    if font_family:
        _DEFAULT_FONT_FAMILY = str(font_family)

    _clear_resolution_caches()
    return _DEFAULT_FONT_FAMILY


def get_default_font() -> str:
    return _DEFAULT_FONT_FAMILY


def resolve_font(
    font_family: Optional[str] = None,
    font_path: Optional[str] = None,
    text: Optional[str] = None,
) -> str:
    """
    Resolve the family to render with.

    - ``font_path`` wins: it is registered and its first family used.
    - ``font_family`` is honored when installed (no silent override).
    - Otherwise, when ``text`` is given, the family is chosen per the
      text's dominant script via auto_font_fallback().
    - Otherwise the package default family is returned.
    """
    _ensure_font_runtime()

    if font_path:
        families = register_font(font_path)
        if families:
            return families[0]

    if font_family:
        if family_exists(font_family):
            return str(font_family)
        # Requested family missing: fall through to script-aware choice.

    if text is not None:
        return auto_font_fallback(str(text), preferred=font_family)

    return _DEFAULT_FONT_FAMILY


def validate_font(
    font_family: Optional[str] = None,
    font_path: Optional[str] = None,
    sample_text: str = "Aআক্ষর",
) -> FontValidationResult:
    """
    Check that a font can actually draw ``sample_text``.
    """
    result = FontValidationResult(
        ok=False,
        requested_family=font_family,
        requested_path=font_path,
        sample_text=sample_text,
    )
    try:
        _ensure_font_runtime()

        if font_path:
            families = register_font(font_path)
            result.path_registered = True
            if families:
                font_family = font_family or families[0]

        if not font_family:
            result.error = "No font family to validate."
            return result

        result.family_exists = family_exists(font_family)
        if not result.family_exists:
            result.warnings.append(f"Family not installed: {font_family}")
            return result

        result.resolved_family = font_family
        result.covers_sample = font_covers_text(font_family, sample_text)
        if not result.covers_sample:
            result.warnings.append(
                f"'{font_family}' lacks glyphs for sample: {sample_text!r}"
            )
        result.ok = result.covers_sample
        return result
    except Exception as e:
        result.error = str(e)
        return result


def font_info(family: str) -> Dict[str, Any]:
    """Basic information about an installed family."""
    _ensure_font_runtime()
    exists = family_exists(family)
    info: Dict[str, Any] = {"family": family, "exists": exists}
    if exists:
        try:
            info["styles"] = [str(s) for s in QFontDatabase.styles(family)]
            info["scalable"] = bool(QFontDatabase.isScalable(family))
        except Exception:
            pass
    return info


def coverage_report(text: str) -> Dict[str, Any]:
    """
    Per-run font resolution for ``text`` plus the whole-string choice.
    Handy for the comparative-evaluation section of the paper.
    """
    return {
        "text": str(text),
        "dominant_script": detect_script(text),
        "whole_string_family": auto_font_fallback(text),
        "runs": resolve_fonts_for_runs(text),
    }
