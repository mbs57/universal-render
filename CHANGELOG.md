# Changelog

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
