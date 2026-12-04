"""
Regression tests for the defects found in the 0.2.0 code review and for
the scripts added afterwards. Pure-Python checks always run; native and
Qt checks skip when that path is not available.
"""
import unicodedata
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pytest
from matplotlib import font_manager
from matplotlib.colors import LogNorm, to_hex, to_rgba

import universal_render as ur
from universal_render import fonts, native
from universal_render.renderer import QT_RENDER_AVAILABLE
from universal_render.scripts import _DIGIT_SETS

needs_native = pytest.mark.skipif(
    not ur.native_shaping_available(),
    reason="needs Matplotlib >= 3.11 with libraqm",
)
needs_qt = pytest.mark.skipif(not QT_RENDER_AVAILABLE, reason="needs PySide6")


@pytest.fixture(autouse=True)
def _clean_state():
    previous = ur.set_render_mode("auto")
    yield
    ur.set_render_mode(previous)
    for script in ("Bengali", "Han"):
        fonts._SCRIPT_FONT_OVERRIDES.pop(script, None)
    fonts._clear_resolution_caches()
    plt.close("all")


# ---------------------------------------------------------------------
# Script classification (no rendering)
# ---------------------------------------------------------------------

def test_shared_punctuation_and_signs_are_common():
    for ch in ("।", "॥", "×", "÷"):
        assert ur.detect_char_script(ch) == "Common", hex(ord(ch))
    # a Bengali sentence ending in a danda is one script, not two
    assert not ur.is_mixed_script("বাংলা ভাষা।")
    assert ur.detect_scripts("৩×৪") == {"Bengali": 2}


def test_han_extensions_and_variation_selectors():
    assert ur.detect_char_script("\U00020000") == "Han"   # extension B
    assert ur.detect_char_script("\U00031350") == "Han"   # extension H
    assert ur.detect_char_script("⼀") == "Han"       # Kangxi radical
    assert ur.detect_char_script("️") == "Inherited"
    assert ur.detect_char_script("\U000E0100") == "Inherited"


def test_new_scripts_are_detected_with_direction():
    for script, sample in ur.EXTRA_SCRIPT_TEST_SAMPLES.items():
        assert ur.detect_script(sample) == script
    for rtl in ("Syriac", "Thaana", "NKo", "Adlam", "Samaritan", "Mandaic"):
        assert ur.script_direction(rtl) == "rtl", rtl
    for ltr in ("Mongolian", "Cherokee", "Javanese", "Ol_Chiki"):
        assert ur.script_direction(ltr) == "ltr", ltr
    assert ur.is_rtl_text(ur.EXTRA_SCRIPT_TEST_SAMPLES["Thaana"])


def test_every_digit_table_is_zero_to_nine():
    for script, digits in _DIGIT_SETS.items():
        assert [unicodedata.digit(c) for c in digits] == list(range(10)), script
    assert ur.to_native_numerals(2026, "Ol_Chiki") == "᱒᱐᱒᱖"


def test_default_ignorables_need_no_glyph():
    for ch in ("️", "‍", "­", "⁦", "\U000E0101"):
        assert ur.is_default_ignorable(ch), hex(ord(ch))
        assert not native._needs_glyph(ch), hex(ord(ch))
    assert not ur.is_default_ignorable("a")
    # private-use characters (icon fonts) do need a glyph
    assert native._needs_glyph("")


def test_han_font_script_uses_context():
    assert ur.han_font_script("東京大学の研究") == "Hiragana"
    assert ur.han_font_script("大學校 연구") == "Hangul"
    assert ur.han_font_script("北京大学") == "Han"


def test_script_candidates_put_regional_fonts_first_for_han():
    japanese = fonts.SCRIPT_FONT_CANDIDATES["Hiragana"]
    korean = fonts.SCRIPT_FONT_CANDIDATES["Hangul"]
    chinese = fonts.SCRIPT_FONT_CANDIDATES["Han"]
    assert ur.script_candidates("Han", "東京の大学")[:len(japanese)] == japanese
    assert ur.script_candidates("Han", "大學校 연구")[:len(korean)] == korean
    assert ur.script_candidates("Han", "北京大学") == chinese
    # an explicit pin still comes first
    ur.set_script_font("Han", "My Pinned Font")
    assert ur.script_candidates("Han", "東京の大学")[0] == "My Pinned Font"


def test_every_known_script_has_font_candidates():
    missing = [s for s in ur.KNOWN_SCRIPTS
               if s not in ("Common", "Inherited")
               and s not in fonts.SCRIPT_FONT_CANDIDATES]
    assert missing == []


def test_language_table_points_at_known_scripts():
    assert set(ur.LANGUAGE_TO_SCRIPT.values()) <= set(ur.KNOWN_SCRIPTS)
    assert ur.language_to_script("dhivehi") == "Thaana"
    assert ur.language_to_script("Santali") == "Ol_Chiki"
    assert ur.language_to_script("mongolian") == "Cyrillic"
    assert ur.language_to_script("traditional mongolian") == "Mongolian"


def test_style_colour_defaults_are_drawable():
    from universal_render.mpl_support import _style_color
    with matplotlib.rc_context({"legend.labelcolor": "None", "axes.titlecolor": "auto",
                                "text.color": "0.2"}):
        assert _style_color(None, "legend") == "0.2"
        assert _style_color(None, "title") == "0.2"
    with matplotlib.rc_context({"legend.labelcolor": "linecolor"}):
        assert _style_color(None, "legend") == matplotlib.rcParams["text.color"]
    assert _style_color("C2", "legend") == "C2"


# ---------------------------------------------------------------------
# Native path
# ---------------------------------------------------------------------

@needs_native
def test_font_path_is_registered_once(monkeypatch):
    path = font_manager.findfont("DejaVu Sans")
    native._REGISTERED_NATIVE.pop(path, None)
    calls = []
    original = font_manager.fontManager.addfont
    monkeypatch.setattr(font_manager.fontManager, "addfont",
                        lambda p: (calls.append(p), original(p))[1])
    fig, ax = plt.subplots()
    for _ in range(3):
        ur.set_multilingual_title(ax, "বাংলা", font_path=path)
    ur.set_multilingual_xticks(ax, [0, 1], ["এক", "দুই"], font_path=path)
    assert len(calls) == 1


@needs_native
def test_set_script_font_reaches_native_lists():
    sample = "বাংলা লেখা"
    first = ur.native_font_families(sample)[0]
    letters = [c for c in sample if not c.isspace()]
    others = [f for f in native._scan_pool()
              if f != first and native._family_covers(f, letters)]
    if not others:
        pytest.skip("only one installed font covers Bengali")
    ur.set_script_font("Bengali", others[0])
    assert ur.native_font_families(sample)[0] == others[0]


@needs_native
def test_variation_selector_is_not_reported_missing():
    assert ur.missing_native_glyphs("ok️") == []
    assert ur.missing_native_glyphs("\U0010FFFD", ["DejaVu Sans"]) == ["\U0010FFFD"]


@needs_native
def test_fonts_that_fail_to_load_are_skipped(monkeypatch):
    sample = "বাংলা লেখা"
    first = ur.native_font_families(sample)[0]
    bad_path = native._family_path(first)
    real = native._loads_glyphs
    monkeypatch.setattr(native, "_loads_glyphs",
                        lambda path, text, flags: path != bad_path and real(path, text, flags))
    native._families_cached.cache_clear()
    assert first not in ur.native_font_families(sample)


@needs_native
def test_mongolian_text_draws_without_error():
    # Windows' Mongolian Baiti covers the script but fails to load under
    # Matplotlib 3.11's default hinting; picking it broke every draw.
    sample = ur.EXTRA_SCRIPT_TEST_SAMPLES["Mongolian"]
    fig = plt.figure()
    fig.text(0.1, 0.5, sample, fontfamily=ur.native_font_families(sample))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fig.canvas.draw()


@needs_native
def test_han_runs_follow_japanese_context():
    japanese = [f for f in fonts.SCRIPT_FONT_CANDIDATES["Hiragana"]
                if native._family_covers(f, "東京の")]
    if not japanese:
        pytest.skip("no Japanese font installed")
    fams = ur.native_font_families("東京の大学")
    assert fams[0] == native._installed_families()[japanese[0].lower()]


@needs_native
def test_native_colours_follow_the_style_sheet():
    with plt.style.context("dark_background"):
        fig, ax = plt.subplots()
        ax.plot([0, 1], [0, 1])
        title = ur.set_multilingual_title(ax, "বাংলা")
        xlabel = ur.set_multilingual_xlabel(ax, "সময়")
        ticks = ur.set_multilingual_xticks(ax, [0, 1], ["এক", "দুই"])
        note = ur.multilingual_text(ax, 0.5, 0.5, "নোট", coord="axes")
        white = to_hex("white")
        assert to_hex(title.get_color()) == white
        assert to_hex(xlabel.get_color()) == white
        assert to_hex(note.get_color()) == white
        assert all(to_hex(t.get_color()) == white for t in ticks)
    # an explicit colour still wins
    fig, ax = plt.subplots()
    assert to_hex(ur.set_multilingual_title(ax, "বাংলা", color="C3").get_color()) == to_hex("C3")


@needs_native
def test_legend_for_unlabelled_lines():
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    ax.plot([0, 1], [1, 0])
    legend = ur.set_multilingual_legend(ax, ["এক", "দুই"])
    assert [t.get_text() for t in legend.get_texts()] == ["এক", "দুই"]
    with pytest.raises(ValueError, match="3 legend labels but 2"):
        ur.set_multilingual_legend(ax, ["এক", "দুই", "তিন"])


@needs_native
def test_layout_keeps_the_figure_engine():
    from matplotlib.layout_engine import ConstrainedLayoutEngine
    fig, ax = plt.subplots(layout="constrained")
    ur.set_multilingual_title(ax, "বাংলা")
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        ur.apply_multilingual_layout(fig, auto=True)
    assert isinstance(fig.get_layout_engine(), ConstrainedLayoutEngine)
    # a figure without an engine is still tightened, and twice is fine
    fig2, ax2 = plt.subplots()
    ur.set_multilingual_title(ax2, "বাংলা")
    ur.apply_multilingual_layout(fig2, auto=True)
    ur.apply_multilingual_layout(fig2, auto=True)


@needs_native
def test_native_tick_alignment():
    fig, ax = plt.subplots()
    labels = ["এক", "দুই"]
    ha = lambda ts: {t.get_horizontalalignment() for t in ts}
    assert ha(ur.set_multilingual_xticks(ax, [0, 1], labels, rotation=45)) == {"right"}
    assert ha(ur.set_multilingual_xticks(ax, [0, 1], labels, rotation=-30)) == {"left"}
    assert ha(ur.set_multilingual_xticks(ax, [0, 1], labels, rotation=45, ha="left")) == {"left"}
    assert ha(ur.set_multilingual_xticks(ax, [0, 1], labels, ha="left")) == {"left"}
    assert ha(ur.set_multilingual_yticks(ax, [0, 1], labels)) == {"right"}


def _cell_positions(ax, cells):
    fig = ax.figure
    fig.canvas.draw()
    out = {}
    for a in cells:
        disp = a.get_transform().transform(a.get_position())
        out[a.get_text()] = tuple(np.round(ax.transData.inverted().transform(disp), 6))
    return out


@needs_native
def test_heatmap_cells_follow_origin_and_extent():
    labels = [["r0c0", "r0c1"], ["r1c0", "r1c1"]]
    data = np.array([[0.0, 1.0], [2.0, 3.0]])

    fig, ax = plt.subplots()
    _, arts = ur.multilingual_heatmap(ax, data, labels=labels, colorbar=False,
                                      imshow_kwargs={"origin": "lower"})
    pos = _cell_positions(ax, arts["cells"])
    assert pos["r0c0"] == (0.0, 0.0) and pos["r1c1"] == (1.0, 1.0)

    fig, ax = plt.subplots()
    _, arts = ur.multilingual_heatmap(ax, data, labels=labels, colorbar=False,
                                      row_labels=["ক", "খ"], col_labels=["গ", "ঘ"],
                                      imshow_kwargs={"extent": (0, 10, 0, 4)})
    pos = _cell_positions(ax, arts["cells"])
    assert pos["r0c0"] == (2.5, 3.0) and pos["r1c1"] == (7.5, 1.0)
    assert list(ax.get_xticks()) == [2.5, 7.5]
    assert list(ax.get_yticks()) == [3.0, 1.0]


@needs_native
def test_heatmap_text_contrast_uses_the_norm():
    data = np.array([[1.0, 300.0, np.nan, 1000.0]])
    fig, ax = plt.subplots()
    _, arts = ur.multilingual_heatmap(ax, data, labels=[["a", "b", "c", "d"]],
                                      colorbar=False,
                                      imshow_kwargs={"norm": LogNorm(1, 1000)})
    colours = [to_hex(a.get_color()) for a in arts["cells"]]
    # 300 is bright yellow-green under LogNorm (it was dark under a linear map);
    # the NaN cell shows the white axes background
    assert colours == [to_hex("white"), to_hex("black"), to_hex("black"), to_hex("black")]


@needs_native
def test_self_test_native_mode():
    res = ur.self_test(scripts=["Bengali", "Arabic", "Latin"], mode="native", verbose=False)
    assert all(r["path"] == "native" and r["ok"] for r in res.values()), res


@needs_native
def test_self_test_extra_scripts_render_when_a_font_covers_them():
    res = ur.self_test(scripts=list(ur.EXTRA_SCRIPT_TEST_SAMPLES), mode="native",
                       verbose=False)
    for script, r in res.items():
        if r.get("glyph_coverage"):
            assert r["ok"], (script, r)


# ---------------------------------------------------------------------
# Qt path
# ---------------------------------------------------------------------

@needs_qt
@pytest.mark.parametrize("colour", ["tab:red", "C1", "0.5", (0.0, 0.5, 1.0)])
def test_qt_accepts_matplotlib_colours(colour):
    from universal_render.renderer import render_text_array
    arr = render_text_array("Ab", font_size=40, color=colour)
    ink = arr[arr[:, :, 3] == 255][:, :3]
    expected = np.round(np.array(to_rgba(colour)[:3]) * 255)
    assert len(ink) and np.abs(ink.mean(axis=0) - expected).max() <= 2


@needs_qt
def test_qt_reads_eight_digit_hex_as_rgba():
    from universal_render.renderer import render_text_array
    arr = render_text_array("Ab", font_size=40, color="#ff000080")
    alpha = arr[:, :, 3]
    assert alpha.max() <= 129
    strongest = arr[alpha == alpha.max()][:, :3].mean(axis=0)
    assert strongest[0] > 200 and strongest[2] < 30


@needs_qt
def test_qt_colours_follow_the_style_sheet():
    ur.set_render_mode("qt")
    with plt.style.context("dark_background"):
        fig, ax = plt.subplots()
        item = ur.set_multilingual_title(ax, "বাংলা")
        group = ur.set_multilingual_xticks(ax, [0, 1], ["এক", "দুই"])
    assert to_hex(item.color) == to_hex("white")
    assert to_hex(group.color) == to_hex("white")


@needs_qt
def test_qt_legend_for_unlabelled_lines():
    ur.set_render_mode("qt")
    fig, ax = plt.subplots()
    ax.plot([0, 1], [0, 1])
    ax.plot([0, 1], [1, 0])
    assert ur.set_multilingual_legend(ax, ["এক", "দুই"]) is not None


@needs_qt
def test_qt_mixed_label_gets_a_real_font():
    # No font covers Latin, Bengali and Arabic at once; the full scan used
    # to settle on Windows' bitmap font 8514oem, which drew mojibake.
    from PySide6.QtGui import QFontDatabase
    ur.init_renderer()
    family = ur.auto_font_fallback("Emotion — আবেগ — عاطفة")
    assert QFontDatabase.isSmoothlyScalable(family), family
    assert ur.font_covers_text(family, "Emotion")
    for raster in ("8514oem", "Terminal", "Fixedsys"):
        if ur.family_exists(raster):
            assert not fonts._scannable(raster)


@needs_qt
def test_qt_auto_layout_keeps_xlabel_inside_short_figures():
    # The x label is clamped at the figure edge while margins are first
    # measured, so a single pass left it hanging off a 3.2-inch figure.
    ur.set_render_mode("qt")
    fig, ax = plt.subplots(figsize=(5, 3.2))
    ax.plot([1, 2, 3], [1, 3, 2])
    ur.set_multilingual_xlabel(ax, "সময়")
    ur.set_multilingual_xticks(ax, [1, 2, 3], ["এক", "দুই", "তিন"])
    manager = ur.apply_multilingual_layout(fig, auto=True)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    label = manager._get_item("xlabel", ax=ax).artist.get_window_extent(renderer)
    ticks = manager._total_x_tick_bbox(ax, renderer)
    assert label.y0 >= 0
    assert label.y1 <= ticks.y0  # still below the tick labels
