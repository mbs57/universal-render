"""
Tests for the native Matplotlib path (Matplotlib 3.11+ with libraqm).
Skipped automatically on older Matplotlib.
"""
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pytest
from matplotlib.text import Text

import universal_render as ur
from universal_render import native

pytestmark = pytest.mark.skipif(
    not ur.native_shaping_available(),
    reason="needs Matplotlib >= 3.11 with libraqm",
)

LABELS = [
    "বহুভাষিক প্লট — многоязычный",  # Bengali + Cyrillic
    "الفترة (2026)",          # Arabic + punctuation
    "भारत 中国",                # Hindi + Chinese
    "மாத விற்பனை",  # Tamil
    "ห้า",                                   # Thai
]


@pytest.fixture(autouse=True)
def _native_mode():
    previous = ur.set_render_mode("auto")
    yield
    ur.set_render_mode(previous)
    plt.close("all")


def _draw_warnings(fig):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig.canvas.draw()
    return [str(w.message) for w in caught if "missing from font" in str(w.message)]


def test_families_cover_every_label():
    for s in LABELS:
        fams = ur.native_font_families(s)
        assert fams, s
        assert ur.missing_native_glyphs(s, fams) == [], (s, fams)


def test_mixed_label_gets_one_family_per_script():
    fams = ur.native_font_families(LABELS[2])
    assert len(fams) >= 2


def test_set_multilingual_functions_return_native_text():
    fig, ax = plt.subplots()
    ax.bar([0, 1, 2], [3, 1, 2], label="x")
    t = ur.set_multilingual_title(ax, LABELS[0])
    x = ur.set_multilingual_xlabel(ax, LABELS[1])
    y = ur.set_multilingual_ylabel(ax, LABELS[3])
    ticks = ur.set_multilingual_xticks(ax, [0, 1, 2], LABELS[2:5])
    leg = ur.set_multilingual_legend(ax, [LABELS[4]])
    for artist in (t, x, y, *ticks):
        assert isinstance(artist, Text)
    assert leg.get_texts()[0].get_text() == LABELS[4]
    assert _draw_warnings(fig) == []


def test_no_images_in_pdf_text_layer(tmp_path):
    fig, ax = plt.subplots()
    ur.set_multilingual_title(ax, LABELS[2])
    ur.set_multilingual_xlabel(ax, LABELS[1])
    fig.savefig(tmp_path / "out.pdf")
    data = (tmp_path / "out.pdf").read_bytes()
    assert b"/Subtype /Image" not in data


def test_apply_native_fonts_fixes_plain_matplotlib_calls():
    fig, ax = plt.subplots()
    ax.set_title(LABELS[0])
    ax.set_xlabel(LABELS[2])
    changed = ur.apply_native_fonts(fig)
    assert LABELS[0] in changed and LABELS[2] in changed
    assert _draw_warnings(fig) == []


def test_apply_native_fonts_covers_categorical_tick_labels():
    """Category labels are empty until the first draw; they must be fixed too."""
    fig, ax = plt.subplots()
    ax.bar([LABELS[0], LABELS[1], LABELS[2]], [1, 2, 3])
    with warnings.catch_warnings():
        warnings.simplefilter("error")  # apply itself must not warn
        changed = ur.apply_native_fonts(fig)
    assert LABELS[0] in changed and LABELS[2] in changed
    assert _draw_warnings(fig) == []


def test_default_matplotlib_fails_without_selection():
    """Control: the same label with Matplotlib's default family warns."""
    fig, ax = plt.subplots()
    ax.set_title(LABELS[0], fontfamily="DejaVu Sans")
    assert _draw_warnings(fig)


def test_configure_matplotlib_sets_global_list():
    old = list(matplotlib.rcParams["font.family"])
    try:
        fams = ur.configure_matplotlib(texts=LABELS)
        assert matplotlib.rcParams["font.family"] == fams
        fig, ax = plt.subplots()
        ax.set_title(LABELS[2])
        assert _draw_warnings(fig) == []
    finally:
        matplotlib.rcParams["font.family"] = old


def test_explicit_family_comes_first():
    fams = ur.native_font_families(LABELS[3], preferred="DejaVu Sans")
    assert fams[0] == "DejaVu Sans"


def test_native_size_follows_legacy_pixels():
    fig, ax = plt.subplots()
    t = ur.set_multilingual_title(ax, LABELS[4], font_size=30)
    assert abs(t.get_fontsize() - 30 * 0.40) < 1e-6
    t = ur.set_multilingual_title(ax, LABELS[4], fontsize=14)
    assert t.get_fontsize() == 14


def test_qt_mode_still_available():
    ur.set_render_mode("qt")
    assert not native.use_native_path()
    with pytest.raises(ValueError):
        ur.set_render_mode("bogus")


def test_every_list_covers_latin_metrics_string():
    """Matplotlib sizes each line by measuring "lp" with the label's font
    list; a list without Latin coverage warns (seen with Ubuntu's Noto
    Sans Thai)."""
    from universal_render.diagnostics import SCRIPT_TEST_SAMPLES
    for text in list(SCRIPT_TEST_SAMPLES.values()) + LABELS:
        fams = ur.native_font_families(text)
        assert ur.missing_native_glyphs("lp", fams) == [], (text, fams)
