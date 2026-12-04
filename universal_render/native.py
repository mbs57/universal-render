# universal_render/native.py
"""
Native Matplotlib text with automatic per-script font selection.

Matplotlib 3.11 shapes complex scripts itself (libraqm, HarfBuzz and
SheenBidi) and keeps text as vector glyphs in PDF and SVG output. What it
still leaves to the user is choosing fonts: its default family has no
glyphs for most complex scripts, so labels render as boxes until the
user names a font that covers each script in the string.

This module fills that gap without Qt. For each string it segments the
text into script runs, picks an installed family for every run from the
same candidate tables the Qt path uses, checks glyph coverage against the
font's character map, adds a family for any remaining characters (for
example punctuation the script font lacks), and hands Matplotlib the
ordered family list. Matplotlib's per-glyph fallback then draws every
character from the first family that has it.

Public entry points:

- native_shaping_available()   is the running Matplotlib able to shape?
- native_font_families(text)    ordered family list for one string
- apply_native_fonts(target)    set families on every text artist
- configure_matplotlib(texts)   one global rcParams list for many strings
- set_render_mode(mode)         "auto" (default), "native" or "qt"
"""
from __future__ import annotations

import os
import unicodedata
import warnings
from functools import lru_cache
from typing import Dict, Iterable, List, Optional, Sequence, Set

import matplotlib
from matplotlib import font_manager

from .scripts import (
    COMMON,
    INHERITED,
    detect_char_script,
    is_default_ignorable,
    segment_runs,
)

# Matplotlib's bundled family: always installed, covers Latin, Greek,
# Cyrillic, Hebrew, basic Arabic and most punctuation.
_BUNDLED_FAMILY = "DejaVu Sans"

_VALID_MODES = ("auto", "native", "qt")
_RENDER_MODE = "auto"


# ---------------------------------------------------------------------
# Capability and mode
# ---------------------------------------------------------------------

def _mpl_version_tuple() -> tuple:
    parts = []
    for p in matplotlib.__version__.split(".")[:2]:
        digits = "".join(ch for ch in p if ch.isdigit())
        parts.append(int(digits) if digits else 0)
    return tuple(parts)


@lru_cache(maxsize=1)
def native_shaping_available() -> bool:
    """
    True when the running Matplotlib shapes complex text itself.

    Requires Matplotlib 3.11 or newer built with libraqm (the official
    wheels are). Older versions place glyphs one code point at a time.
    """
    if _mpl_version_tuple() < (3, 11):
        return False
    try:
        from matplotlib import ft2font
    except Exception:  # pragma: no cover
        return False
    return bool(getattr(ft2font, "__libraqm_version__", None))


def set_render_mode(mode: str = "auto") -> str:
    """
    Choose how the ``set_multilingual_*`` functions draw text.

    - ``"auto"`` (default): native Matplotlib text when
      native_shaping_available(), otherwise the Qt raster path.
    - ``"native"``: always native text. Warns once and falls back to Qt
      when this Matplotlib cannot shape.
    - ``"qt"``: always the Qt/HarfBuzz raster path (the 0.1.x behaviour).

    Returns the previous mode.
    """
    global _RENDER_MODE
    mode = (mode or "auto").lower()
    if mode not in _VALID_MODES:
        raise ValueError(f"mode must be one of {_VALID_MODES}, got {mode!r}")
    previous, _RENDER_MODE = _RENDER_MODE, mode
    return previous


def get_render_mode() -> str:
    """The mode set by set_render_mode()."""
    return _RENDER_MODE


_WARNED_NO_NATIVE = False


def use_native_path(font_path: Optional[str] = None) -> bool:
    """
    Decide whether a call should draw native Matplotlib text.

    A call that passes ``font_path`` stays native as long as the file can
    be added to Matplotlib's font manager.
    """
    global _WARNED_NO_NATIVE
    if _RENDER_MODE == "qt":
        return False
    available = native_shaping_available()
    if _RENDER_MODE == "native" and not available and not _WARNED_NO_NATIVE:
        warnings.warn(
            f"universal_render: render mode 'native' requested but Matplotlib "
            f"{matplotlib.__version__} cannot shape complex text (needs 3.11+ "
            f"with libraqm). Falling back to the Qt raster path.",
            RuntimeWarning,
            stacklevel=3,
        )
        _WARNED_NO_NATIVE = True
    return available


# ---------------------------------------------------------------------
# Font inventory (Matplotlib's view, no Qt)
# ---------------------------------------------------------------------

@lru_cache(maxsize=1)
def _installed_families() -> Dict[str, str]:
    """lowercase family name -> canonical name, as Matplotlib sees them."""
    out: Dict[str, str] = {}
    for entry in font_manager.fontManager.ttflist:
        out.setdefault(entry.name.strip().lower(), entry.name)
    return out


def _clear_caches() -> None:
    _installed_families.cache_clear()
    _family_path.cache_clear()
    _charmap.cache_clear()
    _loads_glyphs.cache_clear()
    _families_cached.cache_clear()


def native_family_exists(family: str) -> bool:
    """True if Matplotlib's font manager knows this family."""
    return family.strip().lower() in _installed_families()


def list_native_fonts() -> List[str]:
    """All families visible to Matplotlib, sorted."""
    return sorted(set(_installed_families().values()))


@lru_cache(maxsize=512)
def _family_path(family: str) -> Optional[str]:
    if not native_family_exists(family):
        return None
    try:
        return font_manager.findfont(
            font_manager.FontProperties(family=family),
            fallback_to_default=False,
        )
    except Exception:
        return None


@lru_cache(maxsize=512)
def _charmap(path: str) -> frozenset:
    from matplotlib.ft2font import FT2Font
    try:
        return frozenset(FT2Font(path).get_charmap().keys())
    except Exception:
        return frozenset()


def _family_covers(family: str, chars: Iterable[str]) -> bool:
    path = _family_path(family)
    if path is None:
        return False
    cmap = _charmap(path)
    return all(ord(ch) in cmap for ch in chars)


def _hinting_flag():
    # The flags the Agg backend loads glyphs with (PNG output and screens).
    try:
        from matplotlib.backends.backend_agg import get_hinting_flag
        return get_hinting_flag()
    except Exception:  # pragma: no cover
        return None


@lru_cache(maxsize=2048)
def _loads_glyphs(path: str, sample: str, flags) -> bool:
    """
    True if FreeType can load and lay out ``sample`` from ``path`` with
    the given hinting flags. Some fonts cover a script in their character
    map but fail here (Windows' Mongolian Baiti under Matplotlib 3.11's
    default hinting), and one such font in a family list makes the whole
    figure fail to draw.
    """
    from matplotlib.ft2font import FT2Font
    try:
        font = FT2Font(path)
        font.set_size(12, 72)
        if flags is None:
            font.set_text(sample, 0.0)
        else:
            font.set_text(sample, 0.0, flags=flags)
        return True
    except Exception:
        return False


def _family_draws(family: str, chars: Iterable[str]) -> bool:
    """Covers every character in ``chars`` and can actually draw them."""
    chars = list(chars)
    if not _family_covers(family, chars):
        return False
    sample = "".join(dict.fromkeys(chars))[:16] or "l"
    return _loads_glyphs(_family_path(family), sample, _hinting_flag())


def _needs_glyph(ch: str) -> bool:
    """
    True if ``ch`` must be drawn from some font's character map.

    Whitespace, controls, format characters (ZWJ, ZWNJ, bidi marks) and
    other default-ignorable code points such as variation selectors are
    consumed by the shaper and need no glyph of their own. Private-use
    characters (icon fonts) and code points newer than Python's Unicode
    database do need one.
    """
    if ch.isspace() or is_default_ignorable(ch):
        return False
    return unicodedata.category(ch) not in ("Cc", "Cf", "Cs", "Zl", "Zp", "Zs")


# path -> family for files already given to Matplotlib's font manager.
# FontManager.addfont() appends a new entry on every call, so labelling
# functions that pass the same font_path many times must not repeat it.
_REGISTERED_NATIVE: Dict[str, Optional[str]] = {}


def register_native_font(font_path: str) -> Optional[str]:
    """
    Add a font file to Matplotlib's font manager and return its family.

    Registering the same file again is a no-op that returns the family.
    """
    path = os.path.abspath(os.path.expanduser(font_path))
    if path in _REGISTERED_NATIVE:
        return _REGISTERED_NATIVE[path]
    if not os.path.isfile(path):
        raise FileNotFoundError(f"Font file not found: {path}")
    font_manager.fontManager.addfont(path)
    _clear_caches()
    try:
        family = font_manager.FontProperties(fname=path).get_name()
    except Exception:  # pragma: no cover
        family = None
    _REGISTERED_NATIVE[path] = family
    return family


# ---------------------------------------------------------------------
# Family selection
# ---------------------------------------------------------------------

def _candidates_for_script(script: str, context: str = "") -> List[str]:
    """
    Candidate families for one script run. ``context`` is the whole
    string: Han runs in text that also has kana or Hangul try Japanese
    or Korean fonts first, so kanji and hanja get the regional glyph
    forms and match the font of the surrounding text.
    """
    # Imported lazily: fonts.py imports Qt classes when it is loaded, and
    # importing it must stay cheap for native-only users.
    from .fonts import script_candidates
    return script_candidates(script, context)


def _fallback_candidates() -> List[str]:
    from .fonts import SCRIPT_FONT_CANDIDATES, get_default_font
    return list(dict.fromkeys(
        [get_default_font(), *SCRIPT_FONT_CANDIDATES.get("Latin", []),
         _BUNDLED_FAMILY]
    ))


def _scan_pool() -> List[str]:
    """Every family Matplotlib knows, minus hidden and vertical faces."""
    return [f for f in list_native_fonts() if not f.startswith((".", "@"))]


@lru_cache(maxsize=2048)
def _families_cached(text: str, preferred: Optional[str], hinting=None) -> tuple:
    # ``hinting`` only keys the cache: which fonts can draw depends on it.
    chosen: List[str] = []

    def add(family: str) -> None:
        if family not in chosen:
            chosen.append(family)

    if preferred and native_family_exists(preferred):
        # Check the glyphs Matplotlib would take from it, including the
        # "lp" it measures line height with; a font it takes none from
        # cannot break drawing and is kept as the user asked.
        own = [ch for ch in text + "lp" if _needs_glyph(ch)
               and _family_covers(preferred, [ch])]
        if not own or _family_draws(preferred, own):
            add(preferred)

    for run in segment_runs(text):
        if run.script in (COMMON, INHERITED):
            continue
        letters = [ch for ch in run.text
                   if _needs_glyph(ch)
                   and detect_char_script(ch) not in (COMMON, INHERITED)]
        if not letters or any(_family_covers(f, letters) for f in chosen):
            continue
        for family in _candidates_for_script(run.script, text):
            if _family_draws(family, letters):
                add(_installed_families()[family.strip().lower()])
                break

    # Anything still uncovered (punctuation, digits, symbols, or a script
    # with no candidate installed): try the Latin list, then every font.
    missing: Set[str] = {ch for ch in text if _needs_glyph(ch)}
    for family in chosen:
        path = _family_path(family)
        cmap = _charmap(path) if path else frozenset()
        missing = {ch for ch in missing if ord(ch) not in cmap}
    if missing:
        pool = _fallback_candidates() + _scan_pool()
        for family in dict.fromkeys(pool):
            if family in chosen:
                continue
            path = _family_path(family)
            if path is None:
                continue
            cmap = _charmap(path)
            covered = {ch for ch in missing if ord(ch) in cmap}
            if covered and _family_draws(family, sorted(covered)):
                add(_installed_families()[family.strip().lower()])
                missing -= covered
            if not missing:
                break

    # Matplotlib measures the string "lp" with the same font list to size
    # every line of text, so the list must cover those two letters even
    # when the label has no Latin (Ubuntu's Noto Sans Thai has none).
    if not any(_family_covers(f, "lp") for f in chosen):
        for family in _fallback_candidates():
            if _family_draws(family, "lp"):
                add(_installed_families()[family.strip().lower()])
                break

    if not chosen:
        chosen.append(_BUNDLED_FAMILY)
    return tuple(chosen)


def native_font_families(text: str, preferred: Optional[str] = None) -> List[str]:
    """
    Ordered list of installed families that together cover ``text``.

    Pass the result as ``fontfamily=`` to any Matplotlib text call. The
    first entry is the family for the first script run; later entries
    cover other runs and any characters the earlier families lack.
    ``preferred`` is tried first when installed.
    """
    return list(_families_cached(str(text), preferred, _hinting_flag()))


def missing_native_glyphs(text: str, families: Optional[Sequence[str]] = None) -> List[str]:
    """
    Characters of ``text`` that no family in ``families`` can draw
    (defaults to native_font_families(text)). An empty list means the
    label will render without missing-glyph boxes.
    """
    families = list(families) if families is not None else native_font_families(text)
    cmaps = [_charmap(p) for p in (_family_path(f) for f in families) if p]
    return sorted({ch for ch in text if _needs_glyph(ch)
                   and not any(ord(ch) in c for c in cmaps)})


# ---------------------------------------------------------------------
# Applying families to figures
# ---------------------------------------------------------------------

def _iter_text_artists(target) -> Iterable:
    from matplotlib.text import Text
    if target is None:
        import matplotlib.pyplot as plt
        figs = [plt.figure(n) for n in plt.get_fignums()]
    elif isinstance(target, (list, tuple)):
        figs = list(target)
    else:
        figs = [target]
    seen = set()
    for obj in figs:
        for art in obj.findobj(Text):
            if id(art) not in seen:
                seen.add(id(art))
                yield art


def apply_native_fonts(target=None, preferred: Optional[str] = None,
                       skip_ascii: bool = True) -> Dict[str, List[str]]:
    """
    Give every text artist in ``target`` a family list that covers it.

    ``target`` may be a Figure, an Axes, a list of them, or None for all
    open pyplot figures. Call it after the figure is labelled and before
    saving. Pure-ASCII strings are left alone by default, so numeric
    ticks keep the user's styling.

    Tick labels created later by a locator (for example after zooming)
    are not covered; set the families for those with
    ``ax.tick_params(labelfontfamily=native_font_families(sample))``.

    Returns {label text: families} for the artists that were changed.
    """
    if not native_shaping_available():
        warnings.warn(
            f"universal_render.apply_native_fonts: Matplotlib "
            f"{matplotlib.__version__} cannot shape complex text; fonts were "
            f"set but conjuncts, joining and bidi will be wrong. Use the "
            f"set_multilingual_* functions (Qt path) on this version.",
            RuntimeWarning,
            stacklevel=2,
        )
    # Category and formatter tick labels are empty until the first draw,
    # so lay the figures out once before reading the strings.
    targets = (list(target) if isinstance(target, (list, tuple))
               else [target] if target is not None else [])
    if target is None:
        import matplotlib.pyplot as plt
        targets = [plt.figure(n) for n in plt.get_fignums()]
    for fig in {id(f): f for f in (getattr(t, "figure", t) for t in targets)}.values():
        try:
            with warnings.catch_warnings():
                # this pass runs before the fonts are fixed
                warnings.simplefilter("ignore")
                fig.draw_without_rendering()
        except Exception:
            pass

    changed: Dict[str, List[str]] = {}
    for art in _iter_text_artists(target):
        s = art.get_text()
        if not s or (skip_ascii and s.isascii()):
            continue
        fams = native_font_families(s, preferred=preferred)
        art.set_fontfamily(fams)
        changed[s] = fams
    return changed


def configure_matplotlib(texts: Optional[Iterable[str]] = None,
                         scripts: Optional[Iterable[str]] = None) -> List[str]:
    """
    Set ``rcParams["font.family"]`` to one list that covers every string
    in ``texts`` and every script name in ``scripts``.

    This is the global alternative to apply_native_fonts(): after it,
    plain ``ax.set_title(...)`` calls render correctly with no further
    changes. Returns the list that was set.
    """
    families: List[str] = []
    for script in scripts or []:
        for family in _candidates_for_script(script):
            path = _family_path(family)
            if path is None:
                continue
            own = [chr(cp) for cp in sorted(_charmap(path))
                   if detect_char_script(chr(cp)) == script][:8]
            if own and _family_draws(family, own):
                families.append(_installed_families()[family.strip().lower()])
                break
    for s in texts or []:
        if s:
            families.extend(native_font_families(s))
    families = list(dict.fromkeys(families))
    if _BUNDLED_FAMILY not in families:
        families.append(_BUNDLED_FAMILY)
    matplotlib.rcParams["font.family"] = families
    return families


def native_text_kwargs(text: str, font_family: Optional[str] = None,
                       font_path: Optional[str] = None) -> Dict[str, object]:
    """
    Keyword arguments for a native Matplotlib text call: an explicit
    family or file wins, otherwise the automatic per-script list.
    """
    if font_path:
        family = register_native_font(font_path)
        return {"fontfamily": native_font_families(text, preferred=family)}
    return {"fontfamily": native_font_families(text, preferred=font_family)}
