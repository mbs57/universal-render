# universal_render/diagnostics.py
"""
Self-testing, benchmarking, and evaluation figure generation.

- self_test()                : does each script actually render here?
- benchmark_render()         : cold/warm render latency statistics
- save_comparison_figure()   : side-by-side default-Matplotlib vs
                               universal_render figure (paper-ready)
"""
from __future__ import annotations

import time
import warnings
from typing import Any, Dict, List, Optional, Sequence

import numpy as np

from .fonts import auto_font_fallback, font_covers_text
from .renderer import (
    clear_render_cache,
    render_text_array,
)
from .scripts import detect_script, script_direction


#: Known-tricky sample words per script: conjuncts, reordering vowels,
#: contextual joining, stacked marks. Used by self_test() and the
#: comparison figure.
SCRIPT_TEST_SAMPLES: Dict[str, str] = {
    "Bengali": "বিশ্ববিদ্যালয়ের শিক্ষার্থী",
    "Devanagari": "विश्वविद्यालय क्षेत्र",
    "Tamil": "பல்கலைக்கழகம்",
    "Telugu": "విశ్వవిద్యాలయం",
    "Kannada": "ವಿಶ್ವವಿದ್ಯಾಲಯ",
    "Malayalam": "സർവ്വകലാശാല",
    "Gujarati": "યુનિવર્સિટી",
    "Gurmukhi": "ਯੂਨੀਵਰਸਿਟੀ",
    "Odia": "ବିଶ୍ୱବିଦ୍ୟାଳୟ",
    "Sinhala": "විශ්වවිද්‍යාලය",
    "Arabic": "جامعة القاهرة",
    "Hebrew": "אוניברסיטה",
    "Thai": "มหาวิทยาลัย",
    "Lao": "ມະຫາວິທະຍາໄລ",
    "Khmer": "សាកលវិទ្យាល័យ",
    "Myanmar": "တက္ကသိုလ်",
    "Han": "大学研究",
    "Hangul": "대학교 연구",
    "Hiragana": "だいがく",
    "Greek": "Πανεπιστήμιο",
    "Cyrillic": "Университет",
    "Latin": "University",
}


def _letters(*codepoints: int) -> str:
    return "".join(chr(cp) for cp in codepoints)


#: Coverage samples for the scripts added in 0.2.1. These are short
#: letter sequences (not words) chosen to exercise joining and stacking
#: where the script has it. self_test() accepts these names as well.
EXTRA_SCRIPT_TEST_SAMPLES: Dict[str, str] = {
    "Syriac": _letters(0x0710, 0x0712, 0x0713, 0x0715, 0x0717, 0x0718),
    "Thaana": _letters(0x0780, 0x07A6, 0x0781, 0x07A8, 0x0782, 0x07AA),
    "NKo": _letters(0x07CA, 0x07D3, 0x07D5, 0x07D6, 0x07DE),
    "Adlam": _letters(0x1E922, 0x1E923, 0x1E924, 0x1E925, 0x1E926),
    "Mongolian": _letters(0x1820, 0x1821, 0x1822, 0x1823, 0x1824),
    "Cherokee": _letters(0x13A0, 0x13A1, 0x13A2, 0x13A3, 0x13A4),
    "Canadian_Aboriginal": _letters(0x1401, 0x1403, 0x1405, 0x140A),
    "Tifinagh": _letters(0x2D30, 0x2D31, 0x2D32, 0x2D33, 0x2D34),
    "Yi": _letters(0xA000, 0xA001, 0xA002, 0xA003),
    "Javanese": _letters(0xA98F, 0xA990, 0xA991, 0xA992),
    "Ol_Chiki": _letters(0x1C5A, 0x1C5B, 0x1C5C, 0x1C5D),
    "Meetei_Mayek": _letters(0xABC0, 0xABC1, 0xABC2, 0xABC3),
    "Chakma": _letters(0x11107, 0x11108, 0x11109, 0x1110A),
    "Lisu": _letters(0xA4D0, 0xA4D1, 0xA4D2, 0xA4D3),
    "Vai": _letters(0xA500, 0xA501, 0xA502, 0xA503),
    "Tai_Le": _letters(0x1950, 0x1951, 0x1952, 0x1953),
    "New_Tai_Lue": _letters(0x1980, 0x1981, 0x1982, 0x1983),
    "Balinese": _letters(0x1B13, 0x1B14, 0x1B15, 0x1B16),
    "Sundanese": _letters(0x1B8A, 0x1B8B, 0x1B8C, 0x1B8D),
    "Bopomofo": _letters(0x3105, 0x3106, 0x3107, 0x3108),
}


# ---------------------------------------------------------------------
# Self test
# ---------------------------------------------------------------------

def _ink_pixels(arr: np.ndarray) -> int:
    """Count non-transparent pixels in an RGBA uint8 array."""
    return int((arr[:, :, 3] > 0).sum())


def _native_report(script: str, sample: str, font_size: int) -> Dict[str, Any]:
    """Check one sample on the native Matplotlib path."""
    from matplotlib.backends.backend_agg import FigureCanvasAgg
    from matplotlib.figure import Figure

    from .native import (
        missing_native_glyphs,
        native_font_families,
        native_shaping_available,
    )

    report: Dict[str, Any] = {"sample": sample, "path": "native"}
    report["detected_script"] = detect_script(sample)
    report["direction"] = script_direction(script)
    families = native_font_families(sample)
    missing = missing_native_glyphs(sample, families)
    report["font_family"] = families[0]
    report["font_families"] = families
    report["missing_glyphs"] = missing
    report["glyph_coverage"] = not missing

    fig = Figure(figsize=(6, 1.2), dpi=100)
    canvas = FigureCanvasAgg(fig)
    # Qt sizes are pixels at zoom 0.4, so the matching size in points is
    # font_size * 0.4.
    fig.text(0.02, 0.5, sample, fontfamily=families,
             fontsize=font_size * 0.4, va="center")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        canvas.draw()
    rgba = np.asarray(canvas.buffer_rgba())
    ink = int((rgba[:, :, :3] < 200).any(axis=2).sum())
    report["image_size"] = (rgba.shape[1], rgba.shape[0])
    report["ink_pixels"] = ink
    report["rendered_nonempty"] = ink > 0
    report["glyph_warnings"] = sorted({
        str(w.message) for w in caught
        if "missing" in str(w.message).lower()
    })
    report["shaping"] = native_shaping_available()
    report["ok"] = bool(
        report["detected_script"] == script
        and report["glyph_coverage"]
        and report["rendered_nonempty"]
        and not report["glyph_warnings"]
        and report["shaping"]
    )
    if not report["shaping"]:
        report["error"] = "this Matplotlib cannot shape complex text (needs 3.11+)"
    return report


def self_test(
    scripts: Optional[Sequence[str]] = None,
    font_size: int = 32,
    verbose: bool = True,
    mode: str = "auto",
) -> Dict[str, Dict[str, Any]]:
    """
    Render a known-tricky sample for each script and report whether this
    environment can display it.

    For each script: the resolved font, whether that font actually has
    the glyphs (coverage), whether the render produced visible ink, and
    a pass/fail flag. Returns {script: report} and prints a table when
    ``verbose``.

    ``mode`` picks the path to test: "auto" (default) tests the path the
    labelling functions will use here (see set_render_mode), "native"
    tests Matplotlib's own text with the automatic font lists, and "qt"
    tests the Qt raster path. ``scripts`` may also name entries of
    EXTRA_SCRIPT_TEST_SAMPLES.
    """
    from .native import use_native_path

    mode = (mode or "auto").lower()
    if mode not in ("auto", "native", "qt"):
        raise ValueError("mode must be 'auto', 'native' or 'qt'")
    native = mode == "native" or (mode == "auto" and use_native_path())

    chosen = list(scripts) if scripts else list(SCRIPT_TEST_SAMPLES)
    samples = {**EXTRA_SCRIPT_TEST_SAMPLES, **SCRIPT_TEST_SAMPLES}
    results: Dict[str, Dict[str, Any]] = {}

    for script in chosen:
        sample = samples.get(script)
        if sample is None:
            results[script] = {"ok": False, "error": "no test sample defined"}
            continue

        if native:
            try:
                results[script] = _native_report(script, sample, font_size)
            except Exception as e:
                results[script] = {"sample": sample, "path": "native",
                                   "ok": False, "error": str(e)}
            continue

        report: Dict[str, Any] = {"sample": sample, "path": "qt"}
        try:
            report["detected_script"] = detect_script(sample)
            report["direction"] = script_direction(script)
            family = auto_font_fallback(sample)
            report["font_family"] = family
            report["glyph_coverage"] = font_covers_text(family, sample)
            arr = render_text_array(sample, font_size=font_size)
            ink = _ink_pixels(arr)
            report["image_size"] = (arr.shape[1], arr.shape[0])
            report["ink_pixels"] = ink
            report["rendered_nonempty"] = ink > 0
            report["ok"] = bool(
                report["detected_script"] == script
                and report["glyph_coverage"]
                and report["rendered_nonempty"]
            )
        except Exception as e:
            report["ok"] = False
            report["error"] = str(e)
        results[script] = report

    if verbose:
        print(f"{'script':<12} {'ok':<4} {'font':<24} {'coverage':<9} {'ink_px':>8}")
        print("-" * 62)
        for script, r in results.items():
            print(
                f"{script:<12} "
                f"{'yes' if r.get('ok') else 'NO ':<4} "
                f"{str(r.get('font_family', '-')):<24} "
                f"{str(r.get('glyph_coverage', '-')):<9} "
                f"{r.get('ink_pixels', 0):>8}"
            )
        n_ok = sum(1 for r in results.values() if r.get("ok"))
        print("-" * 62)
        path = "native Matplotlib text" if native else "Qt raster path"
        print(f"{n_ok}/{len(results)} scripts render correctly in this "
              f"environment ({path})")
        errors = {r.get("error") for r in results.values() if r.get("error")}
        if len(errors) == 1 and n_ok == 0:
            print(f"reason: {errors.pop()}")

    return results


# ---------------------------------------------------------------------
# Benchmark
# ---------------------------------------------------------------------

def benchmark_render(
    texts: Optional[Sequence[str]] = None,
    font_size: int = 32,
    repeats: int = 20,
) -> Dict[str, Any]:
    """
    Measure render latency, cold (cache cleared each call) and warm
    (cache hits). Returns per-text and aggregate statistics in
    milliseconds — the raw material for the paper's performance table.
    """
    if texts is None:
        texts = list(SCRIPT_TEST_SAMPLES.values())

    per_text: List[Dict[str, Any]] = []

    for text in texts:
        cold: List[float] = []
        for _ in range(repeats):
            clear_render_cache()
            t0 = time.perf_counter()
            render_text_array(text, font_size=font_size)
            cold.append((time.perf_counter() - t0) * 1000.0)

        # Prime the cache once, then measure hits
        render_text_array(text, font_size=font_size)
        warm: List[float] = []
        for _ in range(repeats):
            t0 = time.perf_counter()
            render_text_array(text, font_size=font_size)
            warm.append((time.perf_counter() - t0) * 1000.0)

        per_text.append({
            "text": text,
            "script": detect_script(text),
            "cold_ms_mean": float(np.mean(cold)),
            "cold_ms_std": float(np.std(cold)),
            "warm_ms_mean": float(np.mean(warm)),
            "warm_ms_std": float(np.std(warm)),
        })

    return {
        "font_size": font_size,
        "repeats": repeats,
        "per_text": per_text,
        "cold_ms_mean_overall": float(np.mean([r["cold_ms_mean"] for r in per_text])),
        "warm_ms_mean_overall": float(np.mean([r["warm_ms_mean"] for r in per_text])),
    }


# ---------------------------------------------------------------------
# Before/after comparison figure
# ---------------------------------------------------------------------

def save_comparison_figure(
    output_path: str,
    samples: Optional[Dict[str, str]] = None,
    font_size: int = 30,
    dpi: int = 200,
    left_title: str = "Matplotlib default",
    right_title: str = "universal_render",
):
    """
    Produce a two-column figure: each sample rendered by Matplotlib's
    own text engine (left) and by universal_render (right). This is the
    before/after evidence figure for each script family.

    ``samples`` maps a row label to the text, defaulting to
    SCRIPT_TEST_SAMPLES. Returns the Matplotlib figure.

    Matplotlib emits "glyph missing" warnings for the left panel; that
    is the defect being demonstrated, so those warnings are suppressed.
    """
    import warnings

    import matplotlib.pyplot as plt
    from matplotlib.offsetbox import AnnotationBbox, OffsetImage

    if samples is None:
        samples = dict(SCRIPT_TEST_SAMPLES)

    n = len(samples)
    fig_h = max(2.0, 0.62 * n + 1.0)
    fig, axes = plt.subplots(1, 2, figsize=(11, fig_h))

    for ax, title in zip(axes, (left_title, right_title)):
        ax.set_xlim(0, 1)
        ax.set_ylim(0, n)
        ax.set_title(title, fontsize=13)
        ax.axis("off")

    for i, (label, text) in enumerate(samples.items()):
        y = n - i - 0.5

        # Row label on the left margin of the left panel
        axes[0].text(
            -0.02, y, label, fontsize=10, ha="right", va="center",
            transform=axes[0].transData, clip_on=False,
        )

        # Left: Matplotlib's own text engine (typically broken shaping)
        axes[0].text(
            0.5, y, text, fontsize=font_size * 0.55,
            ha="center", va="center",
        )

        # Right: Qt-shaped image artist
        arr = render_text_array(text, font_size=font_size) / 255.0
        oi = OffsetImage(arr, zoom=0.5)
        ab = AnnotationBbox(
            oi, (0.5, y), frameon=False, box_alignment=(0.5, 0.5),
            annotation_clip=False,
        )
        axes[1].add_artist(ab)

    with warnings.catch_warnings():
        warnings.filterwarnings("ignore", message=".*[Gg]lyph.*missing.*")
        warnings.filterwarnings("ignore", message=".*does not support.*")
        fig.tight_layout()
        fig.savefig(output_path, dpi=dpi, bbox_inches="tight")
    return fig
