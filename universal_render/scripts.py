# universal_render/scripts.py
"""
Unicode script detection, mixed-text run segmentation, and script metadata.

This module is the script-awareness core of universal_render:

- detect_script(text)      -> dominant script name for a string
- segment_runs(text)       -> list of TextRun(text, script) for mixed content
- script_direction(script) -> "ltr" or "rtl"
- to_native_numerals(...)  -> digit conversion for scripts with native digits
"""
from __future__ import annotations

from bisect import bisect_right
from collections import Counter
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


# ---------------------------------------------------------------------
# Script range table
# ---------------------------------------------------------------------
# (start, end_inclusive, script). Kept to the major blocks needed for
# scientific figure text; unknown codepoints fall back to "Common".

_SCRIPT_RANGES: List[Tuple[int, int, str]] = [
    # Basic Latin letters (digits/punct handled as Common below)
    (0x0041, 0x005A, "Latin"),
    (0x0061, 0x007A, "Latin"),
    (0x00C0, 0x00D6, "Latin"),   # U+00D7 multiplication sign is Common
    (0x00D8, 0x00F6, "Latin"),   # U+00F7 division sign is Common
    (0x00F8, 0x024F, "Latin"),
    (0x1E00, 0x1EFF, "Latin"),
    (0x2C60, 0x2C7F, "Latin"),
    (0xA720, 0xA7FF, "Latin"),

    (0x0370, 0x03FF, "Greek"),
    (0x1F00, 0x1FFF, "Greek"),

    (0x0400, 0x052F, "Cyrillic"),
    (0x2DE0, 0x2DFF, "Cyrillic"),
    (0xA640, 0xA69F, "Cyrillic"),

    (0x0530, 0x058F, "Armenian"),

    (0x0590, 0x05FF, "Hebrew"),
    (0xFB1D, 0xFB4F, "Hebrew"),

    (0x0600, 0x06FF, "Arabic"),
    (0x0750, 0x077F, "Arabic"),
    (0x08A0, 0x08FF, "Arabic"),
    (0xFB50, 0xFDFF, "Arabic"),
    (0xFE70, 0xFEFF, "Arabic"),

    (0x0900, 0x0963, "Devanagari"),
    # U+0964/0965 danda and double danda are shared by the Indic scripts
    # (Unicode Script=Common), so they stay with the surrounding run.
    (0x0966, 0x097F, "Devanagari"),
    (0xA8E0, 0xA8FF, "Devanagari"),

    (0x0980, 0x09FF, "Bengali"),
    (0x0A00, 0x0A7F, "Gurmukhi"),
    (0x0A80, 0x0AFF, "Gujarati"),
    (0x0B00, 0x0B7F, "Odia"),
    (0x0B80, 0x0BFF, "Tamil"),
    (0x0C00, 0x0C7F, "Telugu"),
    (0x0C80, 0x0CFF, "Kannada"),
    (0x0D00, 0x0D7F, "Malayalam"),
    (0x0D80, 0x0DFF, "Sinhala"),

    (0x0E00, 0x0E7F, "Thai"),
    (0x0E80, 0x0EFF, "Lao"),
    (0x0F00, 0x0FFF, "Tibetan"),

    (0x1000, 0x109F, "Myanmar"),
    (0xA9E0, 0xA9FF, "Myanmar"),
    (0xAA60, 0xAA7F, "Myanmar"),

    (0x10A0, 0x10FF, "Georgian"),
    (0x1200, 0x139F, "Ethiopic"),
    (0x2D80, 0x2DDF, "Ethiopic"),
    (0xAB00, 0xAB2F, "Ethiopic"),

    (0x1780, 0x17FF, "Khmer"),
    (0x19E0, 0x19FF, "Khmer"),

    (0x3040, 0x309F, "Hiragana"),
    (0x30A0, 0x30FF, "Katakana"),
    (0x31F0, 0x31FF, "Katakana"),

    (0x2E80, 0x2FDF, "Han"),     # CJK and Kangxi radicals
    (0x3005, 0x3005, "Han"),     # ideographic iteration mark
    (0x3007, 0x3007, "Han"),     # ideographic number zero
    (0x3021, 0x3029, "Han"),     # Hangzhou numerals
    (0x3038, 0x303B, "Han"),
    (0x3400, 0x4DBF, "Han"),
    (0x4E00, 0x9FFF, "Han"),
    (0xF900, 0xFAFF, "Han"),
    (0x20000, 0x2FA1F, "Han"),   # extensions B to F, compatibility supplement
    (0x30000, 0x323AF, "Han"),   # extensions G and H

    (0x3100, 0x312F, "Bopomofo"),
    (0x31A0, 0x31BF, "Bopomofo"),

    (0x1100, 0x11FF, "Hangul"),
    (0x3130, 0x318F, "Hangul"),
    (0xA960, 0xA97F, "Hangul"),
    (0xAC00, 0xD7FF, "Hangul"),

    # Right-to-left scripts besides Arabic and Hebrew
    (0x0700, 0x074F, "Syriac"),
    (0x0860, 0x086F, "Syriac"),
    (0x0780, 0x07BF, "Thaana"),
    (0x07C0, 0x07FF, "NKo"),
    (0x0800, 0x083F, "Samaritan"),
    (0x0840, 0x085F, "Mandaic"),
    (0x10D00, 0x10D3F, "Hanifi_Rohingya"),
    (0x1E900, 0x1E95F, "Adlam"),

    # Other living scripts with system or Noto fonts
    (0x13A0, 0x13FF, "Cherokee"),
    (0xAB70, 0xABBF, "Cherokee"),
    (0x1400, 0x167F, "Canadian_Aboriginal"),
    (0x18B0, 0x18FF, "Canadian_Aboriginal"),
    (0x1800, 0x1801, "Mongolian"),
    (0x1804, 0x1804, "Mongolian"),
    (0x1806, 0x18AF, "Mongolian"),
    (0x1900, 0x194F, "Limbu"),
    (0x1950, 0x197F, "Tai_Le"),
    (0x1980, 0x19DF, "New_Tai_Lue"),
    (0x1A20, 0x1AAF, "Tai_Tham"),
    (0x1B00, 0x1B7F, "Balinese"),
    (0x1B80, 0x1BBF, "Sundanese"),
    (0x1CC0, 0x1CCF, "Sundanese"),
    (0x1C00, 0x1C4F, "Lepcha"),
    (0x1C50, 0x1C7F, "Ol_Chiki"),
    (0x2D30, 0x2D7F, "Tifinagh"),
    (0xA000, 0xA4CF, "Yi"),
    (0xA4D0, 0xA4FF, "Lisu"),
    (0xA500, 0xA63F, "Vai"),
    (0xA6A0, 0xA6FF, "Bamum"),
    (0xA800, 0xA82F, "Syloti_Nagri"),
    (0xA880, 0xA8DF, "Saurashtra"),
    (0xA900, 0xA92F, "Kayah_Li"),
    (0xA980, 0xA9CD, "Javanese"),
    (0xA9D0, 0xA9DF, "Javanese"),
    (0xAA00, 0xAA5F, "Cham"),
    (0xAA80, 0xAADF, "Tai_Viet"),
    (0xAAE0, 0xAAFF, "Meetei_Mayek"),
    (0xABC0, 0xABFF, "Meetei_Mayek"),
    (0x104B0, 0x104FF, "Osage"),
    (0x11100, 0x1114F, "Chakma"),

    # Combining marks that inherit the script of their base character
    (0x0300, 0x036F, "Inherited"),
    (0x1AB0, 0x1AFF, "Inherited"),
    (0x1DC0, 0x1DFF, "Inherited"),
    (0x200C, 0x200D, "Inherited"),   # ZWNJ and ZWJ
    (0x20D0, 0x20FF, "Inherited"),
    (0xFE00, 0xFE0F, "Inherited"),   # variation selectors
    (0xFE20, 0xFE2F, "Inherited"),
    (0xE0100, 0xE01EF, "Inherited"),  # variation selectors supplement
]

_SCRIPT_RANGES.sort(key=lambda r: r[0])
_RANGE_STARTS = [r[0] for r in _SCRIPT_RANGES]


COMMON = "Common"
INHERITED = "Inherited"

#: Scripts written right-to-left.
RTL_SCRIPTS = frozenset({
    "Arabic", "Hebrew", "Syriac", "Thaana", "NKo", "Samaritan", "Mandaic",
    "Hanifi_Rohingya", "Adlam",
})

#: All script names this package knows about.
KNOWN_SCRIPTS = sorted({r[2] for r in _SCRIPT_RANGES} | {COMMON})


# ---------------------------------------------------------------------
# Native digit tables
# ---------------------------------------------------------------------

_DIGIT_SETS: Dict[str, str] = {
    "Bengali":    "০১২৩৪৫৬৭৮৯",
    "Devanagari": "०१२३४५६७८९",
    "Gurmukhi":   "੦੧੨੩੪੫੬੭੮੯",
    "Gujarati":   "૦૧૨૩૪૫૬૭૮૯",
    "Odia":       "୦୧୨୩୪୫୬୭୮୯",
    "Tamil":      "௦௧௨௩௪௫௬௭௮௯",
    "Telugu":     "౦౧౨౩౪౫౬౭౮౯",
    "Kannada":    "೦೧೨೩೪೫೬೭೮೯",
    "Malayalam":  "൦൧൨൩൪൫൬൭൮൯",
    "Arabic":     "٠١٢٣٤٥٦٧٨٩",
    "Persian":    "۰۱۲۳۴۵۶۷۸۹",
    "Thai":       "๐๑๒๓๔๕๖๗๘๙",
    "Lao":        "໐໑໒໓໔໕໖໗໘໙",
    "Myanmar":    "၀၁၂၃၄၅၆၇၈၉",
    "Khmer":      "០១២៣៤៥៦៧៨៩",
    "Tibetan":    "༠༡༢༣༤༥༦༧༨༩",
}

# Scripts whose ten digits are consecutive code points from a known zero.
_DIGIT_ZEROS: Dict[str, int] = {
    "NKo": 0x07C0, "Mongolian": 0x1810, "Limbu": 0x1946,
    "New_Tai_Lue": 0x19D0, "Balinese": 0x1B50, "Sundanese": 0x1BB0,
    "Lepcha": 0x1C40, "Ol_Chiki": 0x1C50, "Vai": 0xA620,
    "Saurashtra": 0xA8D0, "Kayah_Li": 0xA900, "Javanese": 0xA9D0,
    "Cham": 0xAA50, "Meetei_Mayek": 0xABF0, "Hanifi_Rohingya": 0x10D30,
    "Chakma": 0x11136, "Adlam": 0x1E950,
}
for _script, _zero in _DIGIT_ZEROS.items():
    _DIGIT_SETS[_script] = "".join(chr(_zero + i) for i in range(10))

_DIGIT_TRANSLATIONS: Dict[str, Dict[int, str]] = {
    script: {ord(str(i)): digits[i] for i in range(10)}
    for script, digits in _DIGIT_SETS.items()
}


def scripts_with_native_digits() -> List[str]:
    """Scripts for which to_native_numerals() can convert 0-9."""
    return sorted(_DIGIT_TRANSLATIONS)


def to_native_numerals(value, script: str) -> str:
    """
    Convert ASCII digits in ``value`` to the native digits of ``script``.

    Scripts without a native digit table (e.g. Latin, Han) return the
    string unchanged.

        >>> to_native_numerals(2026, "Bengali")
        '২০২৬'
    """
    table = _DIGIT_TRANSLATIONS.get(script)
    s = str(value)
    if table is None:
        return s
    return s.translate(table)


# ---------------------------------------------------------------------
# Per-character detection
# ---------------------------------------------------------------------

def detect_char_script(ch: str) -> str:
    """
    Return the script name for a single character.

    Digits, punctuation, whitespace, and symbols return "Common";
    combining marks return "Inherited".
    """
    cp = ord(ch[0])
    idx = bisect_right(_RANGE_STARTS, cp) - 1
    if idx >= 0:
        start, end, script = _SCRIPT_RANGES[idx]
        if start <= cp <= end:
            return script
    return COMMON


# ---------------------------------------------------------------------
# String-level detection
# ---------------------------------------------------------------------

def detect_scripts(text: str) -> Dict[str, int]:
    """
    Count characters per script in ``text``, excluding Common/Inherited.
    """
    counts: Counter = Counter()
    for ch in str(text):
        script = detect_char_script(ch)
        if script not in (COMMON, INHERITED):
            counts[script] += 1
    return dict(counts)


def detect_script(text: str, default: str = "Latin") -> str:
    """
    Return the dominant script of ``text``.

    The dominant script is the one with the most characters, ignoring
    Common (digits, punctuation, spaces) and Inherited (combining marks)
    characters. If no script characters are present at all — e.g. the
    text is purely numeric — ``default`` is returned.
    """
    counts = detect_scripts(text)
    if not counts:
        return default
    return max(counts.items(), key=lambda kv: kv[1])[0]


def script_direction(script: str) -> str:
    """Return "rtl" for right-to-left scripts, else "ltr"."""
    return "rtl" if script in RTL_SCRIPTS else "ltr"


def is_rtl_text(text: str) -> bool:
    """True when the dominant script of ``text`` is right-to-left."""
    return script_direction(detect_script(text)) == "rtl"


def is_mixed_script(text: str) -> bool:
    """True when ``text`` contains characters from 2+ scripts."""
    return len(detect_scripts(text)) >= 2


_KANA = frozenset({"Hiragana", "Katakana"})


def han_font_script(text: str) -> str:
    """
    Which script's fonts should draw the Han characters in ``text``.

    Han ideographs are shared by Chinese, Japanese and Korean, but each
    region uses different glyph forms. Text that also contains kana is
    Japanese ("Hiragana"); text with Hangul is Korean ("Hangul");
    anything else keeps the Chinese "Han" table.
    """
    found = set(detect_scripts(text))
    if found & _KANA:
        return "Hiragana"
    if "Hangul" in found:
        return "Hangul"
    return "Han"


# Unicode Default_Ignorable_Code_Point ranges: invisible characters that a
# shaper consumes without drawing (soft hyphen, joiners, bidi controls,
# variation selectors, fillers, tags).
_DEFAULT_IGNORABLE: Tuple[Tuple[int, int], ...] = (
    (0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C),
    (0x115F, 0x1160), (0x17B4, 0x17B5), (0x180B, 0x180F),
    (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F),
    (0x3164, 0x3164), (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF),
    (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x1BCA0, 0x1BCA3),
    (0x1D173, 0x1D17A), (0xE0000, 0xE0FFF),
)
_IGNORABLE_STARTS = [r[0] for r in _DEFAULT_IGNORABLE]


def is_default_ignorable(ch: str) -> bool:
    """True for invisible code points that need no glyph (ZWJ, VS16, ...)."""
    cp = ord(ch[0])
    idx = bisect_right(_IGNORABLE_STARTS, cp) - 1
    return idx >= 0 and cp <= _DEFAULT_IGNORABLE[idx][1]


# ---------------------------------------------------------------------
# Run segmentation for mixed text
# ---------------------------------------------------------------------

@dataclass
class TextRun:
    """A maximal substring whose characters share one script."""
    text: str
    script: str
    start: int  # index into the original string
    end: int    # exclusive

    def __len__(self) -> int:
        return self.end - self.start


def segment_runs(text: str, default: str = "Latin") -> List[TextRun]:
    """
    Split ``text`` into maximal same-script runs.

    Common characters (spaces, digits, punctuation) and Inherited marks
    are merged into the preceding run so that "বাংলা 2026 data" yields
    runs ["বাংলা 2026 ", "data"] rather than five fragments. A leading
    Common run attaches to the first real script that follows; a string
    with no script characters at all becomes a single ``default`` run.
    """
    text = str(text)
    if not text:
        return []

    # First pass: raw per-character scripts with Common/Inherited resolved
    # to the previous concrete script when possible.
    raw: List[str] = []
    prev: Optional[str] = None
    for ch in text:
        script = detect_char_script(ch)
        if script in (COMMON, INHERITED):
            raw.append(prev if prev is not None else COMMON)
        else:
            raw.append(script)
            prev = script

    # Resolve any leading Common region to the first concrete script.
    first_concrete = next((s for s in raw if s != COMMON), default)
    resolved = [first_concrete if s == COMMON else s for s in raw]

    # Second pass: group consecutive equal scripts into runs.
    runs: List[TextRun] = []
    run_start = 0
    for i in range(1, len(resolved) + 1):
        if i == len(resolved) or resolved[i] != resolved[run_start]:
            runs.append(TextRun(
                text=text[run_start:i],
                script=resolved[run_start],
                start=run_start,
                end=i,
            ))
            run_start = i
    return runs


def describe_text(text: str) -> Dict[str, object]:
    """
    Diagnostic summary of a string: dominant script, direction,
    mixed-script flag, and the segmented runs. Useful for debugging
    and for reporting in evaluation experiments.
    """
    dominant = detect_script(text)
    return {
        "text": str(text),
        "dominant_script": dominant,
        "direction": script_direction(dominant),
        "is_mixed": is_mixed_script(text),
        "script_counts": detect_scripts(text),
        "runs": [
            {"text": r.text, "script": r.script, "start": r.start, "end": r.end}
            for r in segment_runs(text)
        ],
    }
