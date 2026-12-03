import os
import sys
import warnings
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.patches import Rectangle
from matplotlib.colors import same_color
import universal_render as ur
from universal_render.mpl_support import _build_legend_handle_box

def test_punctuation_fallback_and_agg():
    label = "الفترة (2026)"
    runs = ur.resolve_fonts_for_runs(label)
    assert "".join(run["text"] for run in runs) == label
    fonts = list(dict.fromkeys(run["family"] for run in runs))
    fig = Figure()
    fig.text(.1,.5,label,fontfamily=fonts)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        FigureCanvasAgg(fig).draw()
    assert not any("missing from font" in str(w.message) for w in caught)


def test_punctuation_fallback_when_script_font_lacks_it(monkeypatch):
    """The Linux case: the Arabic font has no parentheses. Fake that on
    any OS by hiding U+0028/U+0029 from the primary family."""
    from universal_render import fonts

    label = "الفترة (2026)"
    primary = fonts.find_font_for_script("Arabic", sample_text=label)
    real_from_font = fonts.QRawFont.fromFont

    class _NoParens:
        def __init__(self, raw):
            self._raw = raw

        def supportsCharacter(self, cp):
            if cp in (0x28, 0x29):
                return False
            return self._raw.supportsCharacter(cp)

    def fake_from_font(qfont):
        raw = real_from_font(qfont)
        return _NoParens(raw) if qfont.family() == primary else raw

    monkeypatch.setattr(fonts.QRawFont, "fromFont", staticmethod(fake_from_font))
    runs = ur.resolve_fonts_for_runs(label)
    assert "".join(r["text"] for r in runs) == label
    paren_fonts = {r["family"] for r in runs if "(" in r["text"] or ")" in r["text"]}
    assert paren_fonts and primary not in paren_fonts

def test_bar_container_key():
    bars = Figure().subplots().bar([1],[2],color="teal")
    key = _build_legend_handle_box(bars)
    rect = next(child for child in key.get_children() if isinstance(child,Rectangle))
    assert same_color(rect.get_facecolor(),bars.patches[0].get_facecolor())

if __name__ == "__main__":
    ur.init_renderer()
    print("Platform:",ur.ensure_qt_application().platformName() if hasattr(ur,"ensure_qt_application") else os.environ.get("QT_QPA_PLATFORM"))
    test_punctuation_fallback_and_agg()
    test_bar_container_key()
    print("Both regression checks passed.")
