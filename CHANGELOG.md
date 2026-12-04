# Changelog

## 0.2.1

0.2.0 was not uploaded to PyPI. Installing 0.2.1 from PyPI brings the 0.2.0 changes listed below as well.

Fixes from a full code review, each with a regression test (`tests/test_review_fixes.py`), and more scripts.

Native path
- A font that covers a script but fails to load in FreeType with Matplotlib's hinting is no longer chosen. Windows' Mongolian Baiti did this, and any figure containing Mongolian text failed to draw with `RuntimeError: failed to load glyph`.
- `font_path=` is registered with Matplotlib once. Before, every labelling call added the file to the font manager again.
- `set_script_font` and `set_default_font` now apply to the native path; previously cached font lists kept the old choice. The default font is also tried first for punctuation and other leftover characters.
- Variation selectors and other default-ignorable code points no longer count as missing glyphs; private-use characters (icon fonts) now do.
- The fallback scan skips hidden (`.`) and vertical (`@`) font faces.
- `apply_multilingual_layout` keeps a figure's own layout engine (`layout="constrained"` and so on) instead of replacing it with `tight_layout`.
- Tick labels honour `ha=`; labels rotated by a negative angle are anchored on the left.

Qt path
- Any Matplotlib colour works (`"C1"`, `"tab:red"`, `"0.5"`, RGB tuples); these used to render black. Eight-digit hex is read as `#RRGGBBAA`, as in Matplotlib.
- `apply_multilingual_layout(auto=True)` measures the margins again until they settle. Labels that do not fit are clamped at the figure edge while being measured, so one pass reserved too little room: on a 5 x 3.2 inch figure the x label hung below the edge. Labels now keep the intended padding at every figure size, which leaves a slightly larger bottom margin than 0.2.0 on most figures.
- Mixed-script labels no longer get a bitmap font. The full-font scan added for macOS could pick Windows' 8514oem for a label such as "Emotion, আবেগ, عاطفة", drawing mojibake. Coverage is now judged on the label's dominant script, and bitmap fonts are skipped.

Both paths
- `color=None` is the new default and follows the active Matplotlib style (text, title, label, tick and legend colours). Legends also take their frame colours from rcParams.
- `set_multilingual_legend` without `handles=` works for unlabelled artists, as `ax.legend(labels)` does, and says how many artists it found when the counts differ.
- `multilingual_heatmap` places cells and ticks from the image extent and origin, so `origin="lower"` and `extent=` work, and picks black or white text from the colour actually drawn (norm and NaN cells included).
- `self_test(mode=...)` tests the path that will be used ("auto"), or "native" or "qt" explicitly. Without PySide6 it used to report 0/22.

Scripts
- Danda (U+0964, U+0965) and the multiplication and division signs are Common, so "বাংলা।" is no longer reported as mixed Bengali and Devanagari.
- Han extensions B to H, CJK radicals and the variation selector supplement are classified.
- Han text with kana uses Japanese fonts and Han text with Hangul uses Korean fonts (`han_font_script`, `script_candidates`).
- 33 more scripts with candidate fonts (Syriac, Thaana, N'Ko, Adlam, Mongolian, Cherokee, Canadian Syllabics, Tifinagh, Yi, Javanese, Ol Chiki, Meetei Mayek, Chakma and others), RTL direction for seven of them, native digits for 17 more scripts, 51 more language names and `EXTRA_SCRIPT_TEST_SAMPLES`.

## 0.2.0

Matplotlib 3.11 shapes complex scripts natively. This release builds on that instead of replacing it.

- New native path, used by default on Matplotlib 3.11+ with libraqm: `set_multilingual_*`, `localize_axes` and `multilingual_heatmap` now produce ordinary Matplotlib text (vector glyphs in PDF and SVG) with an automatically selected, coverage-checked font list per string. Older Matplotlib keeps the Qt/HarfBuzz raster path.
- New functions: `native_font_families`, `apply_native_fonts`, `configure_matplotlib`, `missing_native_glyphs`, `native_shaping_available`, `set_render_mode`, `get_render_mode`, `list_native_fonts`, `register_native_font`. Font discovery for the native path uses Matplotlib's font manager and needs no Qt.
- `resolve_fonts_for_runs` adds a fallback family for punctuation and symbols the script font lacks (found on Debian, where Noto Naskh Arabic has no parentheses).
- Legends built from `BarContainer` handles keep the bar colour instead of a grey key.
- Qt path sizes now match Matplotlib: `fontsize=` is in points and unstyled labels use rcParams sizes. Tick and legend labels were previously drawn at about 6 pt. The legacy `font_size=` pixel argument is unchanged.
- `register_font` also registers the file with Matplotlib.

## 0.1.3

- Tick-to-axis gap raised to 20 px.

## 0.1.2

- Loud warning when Qt already runs offscreen on Windows or macOS.

## 0.1.1

- Fixed blank rendering under `QT_QPA_PLATFORM=offscreen` on Windows and macOS.
