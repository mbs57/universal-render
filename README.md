<p align="center">
  <img src="https://raw.githubusercontent.com/mbs57/universal-render/master/assets/banner.png" alt="universal-render: language names in 33 scripts, drawn as Matplotlib text with fonts chosen by universal-render" width="900">
</p>

<h1 align="center">universal-render</h1>

<p align="center">
  <b>Automatic script-aware fonts and complex-script text for Matplotlib and Seaborn.</b>
</p>

<p align="center">
  <a href="https://pypi.org/project/universal-render/"><img alt="PyPI" src="https://img.shields.io/pypi/v/universal-render"></a>
  <img alt="Python" src="https://img.shields.io/badge/python-3.9%2B-blue">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-green">
  <img alt="Scripts" src="https://img.shields.io/badge/scripts%20verified-22-orange">
  <img alt="Tests" src="https://img.shields.io/badge/tests-82%20passing-brightgreen">
</p>

<p align="center">
  <a href="https://colab.research.google.com/github/mbs57/universal-render/blob/master/notebooks/universal_render_demo.ipynb"><img alt="Open in Colab" src="https://colab.research.google.com/assets/colab-badge.svg"></a>
  <a href="https://kaggle.com/kernels/welcome?src=https://github.com/mbs57/universal-render/blob/master/notebooks/universal_render_demo.ipynb"><img alt="Open in Kaggle" src="https://kaggle.com/static/images/open-in-kaggle.svg"></a>
</p>

---

Complex-script labels in a figure need two things: the text must be **shaped** (Bengali conjuncts, Tamil and Thai vowel placement, Arabic joining and right-to-left order) and every character needs a **font** that contains it.

- **Matplotlib 3.11 and newer** shape text natively (libraqm, HarfBuzz, SheenBidi). They still draw only what the configured fonts contain, and the default font has no glyphs for most complex scripts, so labels come out as boxes (▯▯▯) until you name a suitable font for every script in every string.
- **Matplotlib 3.10 and older** cannot shape. Even with the right font, letters appear in the wrong arrangement, and no warning is printed.

`universal_render` covers both cases with one API:

| Matplotlib | What `set_multilingual_*` does | Output |
|---|---|---|
| 3.11+ (default) | Detects the scripts in each string, picks an installed font for every script run, checks glyph coverage, adds a fallback for leftover characters such as punctuation, and passes the ordered list to Matplotlib | Native text, vector glyphs in PDF and SVG |
| older, or `set_render_mode("qt")` | Shapes the text with Qt's HarfBuzz stack and places it with a figure-level layout manager | High-resolution image artists |

## Before / after

Both columns are ordinary Matplotlib 3.11 text. Left: the default font. Right: the font list universal-render picks for each string. 22 scripts, Windows 11, no font configuration. Every image in this README is rebuilt by [`examples/make_readme_assets.py`](https://github.com/mbs57/universal-render/blob/master/examples/make_readme_assets.py).

<p align="center">
  <img src="https://raw.githubusercontent.com/mbs57/universal-render/master/assets/comparison_before_after.png" alt="Matplotlib 3.11 default font vs universal-render across 22 scripts" width="900">
</p>

## Quick example

```python
import matplotlib.pyplot as plt
import universal_render as ur

fig, ax = plt.subplots()
ax.plot([1, 2, 3], [3, 1, 4])

ur.set_multilingual_title(ax, "বাংলা শিরোনাম")        # Bengali, font chosen automatically
ur.set_multilingual_xlabel(ax, "أشهر السنة (2026)")    # Arabic, right to left
ur.set_multilingual_ylabel(ax, "மாத விற்பனை")          # Tamil
ur.set_multilingual_xticks(ax, [1, 2, 3], ["एक", "दो", "三"])  # Hindi and Chinese
ur.apply_multilingual_layout(fig, auto=True)

plt.savefig("plot.pdf")   # on Matplotlib 3.11+ the labels stay selectable text
```

Already labelled the figure with plain Matplotlib calls? Fix the fonts in one line (Matplotlib 3.11+):

```python
ax.set_title("বহুভাষিক / 多语言 / multilingual")
ur.apply_native_fonts(fig)          # every label gets fonts that cover it
```

Or set one global font list for a set of strings or scripts:

```python
ur.configure_matplotlib(scripts=["Bengali", "Arabic", "Han"])
ax.set_title("...")                 # plain Matplotlib calls now render correctly
```

<p align="center">
  <img src="https://raw.githubusercontent.com/mbs57/universal-render/master/assets/line_plot_six_scripts.png" alt="Line plot with Bengali, Cyrillic, Tamil, Arabic, Hindi, Thai and English labels" width="640">
</p>

### One-call helpers

```python
# Label a whole plot at once; each string picks its own fonts
ur.localize_axes(
    ax,
    title="বিক্রয় প্রতিবেদন ২০২৬",
    xlabel="महीना", ylabel="மதிப்பு",
    xticklabels=["জানু", "फ़र", "மார்", "April"],
    legend_labels=["পূর্বাভাস"],
)

# Annotated heatmap with native Bengali digits and automatic text contrast
ur.multilingual_heatmap(
    ax, data, value_format=".2f", value_script="Bengali",
    row_labels=["ঢাকা", "চট্টগ্রাম", "খুলনা"],
    col_labels=["جودة", "คุณภาพ", "Quality"],
    title="গুণমান ম্যাট্রিক্স",
)

ur.native_font_families("भारत 中国")   # ['Nirmala UI', 'Microsoft YaHei'] on Windows
ur.self_test()                          # per-script render check for this machine
ur.self_test(mode="qt")                 # the same check for the Qt path
```

<p align="center">
  <img src="https://raw.githubusercontent.com/mbs57/universal-render/master/assets/heatmap_six_scripts.png" alt="Heatmap with per-cell text in five scripts" width="480">
  <img src="https://raw.githubusercontent.com/mbs57/universal-render/master/assets/styling_showcase.png" alt="Bold suptitle, left-aligned mixed-script title, rotated Bengali ticks" width="480">
</p>

## Features

- Unicode script detection and mixed-script run segmentation (`detect_script`, `segment_runs`)
- Per-run font selection validated against each font's character map, with a coverage fallback for punctuation and symbols the script font lacks
- Native Matplotlib text on 3.11+, Qt/HarfBuzz shaping on older versions, chosen automatically (`set_render_mode` to override)
- Mixed scripts in one label, for example Hindi with Chinese, or Arabic with Latin and both digit systems
- Han characters take Japanese fonts when the label also has kana, and Korean fonts when it has Hangul, so kanji and hanja get their regional glyph forms
- Fonts that cover a script but fail to load in Matplotlib are skipped instead of breaking the figure
- Native numerals for 33 scripts (`to_native_numerals(2026, "Bengali")` gives `২০২৬`)
- Labels follow the active Matplotlib style (for example `plt.style.use("dark_background")`) unless you pass `color=`
- Drop-in replacements for titles, axis labels, tick labels, legends, annotations and heatmap cell text, with Matplotlib's sizes and styling options (`fontsize`, `weight`, `italic`, `alpha`, `rotation`, `loc`)
- Qt path: a layout manager that keeps labels placed at any `savefig(dpi=..., bbox_inches="tight")`
- Works headless on Colab, Kaggle and CI
- `bangla_render` compatibility: `import universal_render.compat as br`

## API overview

| Area | Functions |
|---|---|
| Native Matplotlib text (3.11+) | `native_font_families`, `apply_native_fonts`, `configure_matplotlib`, `missing_native_glyphs`, `native_shaping_available`, `set_render_mode`, `register_native_font` |
| High-level (one call) | `localize_axes`, `multilingual_heatmap`, `multilingual_bar_labels`, `language_to_script`, `set_language_font`, `font_for_language`, `localized_numerals`, `supported_languages` |
| Script detection | `detect_script`, `segment_runs`, `is_rtl_text`, `is_mixed_script`, `describe_text`, `to_native_numerals`, `script_direction`, `han_font_script`, `is_default_ignorable` |
| Fonts | `script_candidates`, `set_script_font`, `set_default_font`; Qt: `auto_font_fallback`, `find_font_for_script`, `resolve_fonts_for_runs`, `register_font`, `validate_font`, `font_covers_text`, `coverage_report` |
| Rendering (Qt) | `render_text`, `render_text_array`, `render_mixed_text`, `render_paragraph`, `measure_text`, `set_render_defaults`, render cache controls |
| Matplotlib | `set_multilingual_title/xlabel/ylabel/suptitle`, `set_multilingual_xticks/yticks/numeric_ticks`, `set_multilingual_legend`, `multilingual_text`, `annotate_multilingual`, `add_multilingual_cell_text`, `multilingual_paragraph`, `apply_multilingual_layout` |
| Diagnostics | `self_test(mode="auto" / "native" / "qt")`, `benchmark_render`, `save_comparison_figure`, `SCRIPT_TEST_SAMPLES`, `EXTRA_SCRIPT_TEST_SAMPLES` |
| bangla-render compat | `import universal_render.compat as br`; every `set_bangla_*` name works unchanged |

Sizes: `fontsize=` is in points, as in Matplotlib. The older `font_size=` argument is a Qt pixel size drawn at 0.4 points per pixel and keeps working unchanged. With neither, labels use Matplotlib's rcParams sizes.

## Supported script families

| Family | Scripts (verified by `self_test()`) | Direction |
|---|---|---|
| Indic / Brahmic | Bengali, Devanagari (Hindi/Marathi/Nepali), Tamil, Telugu, Kannada, Malayalam, Gujarati, Gurmukhi (Punjabi), Odia, Sinhala | LTR |
| Right-to-left | Arabic (Arabic/Urdu/Persian), Hebrew | RTL |
| Southeast Asian | Thai, Lao, Khmer, Myanmar | LTR |
| East Asian | Han (Chinese), Hangul (Korean), Hiragana (Japanese) | LTR |
| European | Latin, Greek, Cyrillic | LTR |

Detection also covers Katakana, Bopomofo, Tibetan, Georgian, Armenian and Ethiopic. `language_to_script()` maps 110 language names.

Further scripts have detection, candidate fonts and a coverage sample in `EXTRA_SCRIPT_TEST_SAMPLES`. Whether they render depends on the fonts installed; check with `ur.self_test(scripts=list(ur.EXTRA_SCRIPT_TEST_SAMPLES))`.

| Direction | Scripts |
|---|---|
| RTL | Syriac, Thaana (Dhivehi), N'Ko, Adlam, Samaritan, Mandaic, Hanifi Rohingya |
| LTR | Cherokee, Canadian Syllabics, Mongolian, Tifinagh, Yi, Lisu, Vai, Bamum, Javanese, Balinese, Sundanese, Ol Chiki, Meetei Mayek, Chakma, Limbu, Lepcha, Tai Le, New Tai Lue, Tai Tham, Tai Viet, Syloti Nagri, Saurashtra, Kayah Li, Cham, Osage |

On Windows 11 with no extra fonts, all 20 sampled scripts render on the Qt path and 19 on the native path. The exception is Mongolian: Windows' Mongolian Baiti fails to load under Matplotlib 3.11's default hinting, so it is skipped and the text shows boxes. Setting `matplotlib.rcParams["text.hinting"] = "force_autohint"` makes it usable, or install Noto Sans Mongolian.

## Evaluation

On Windows with Matplotlib 3.11.1, rendering 22 scripts with Matplotlib's default font produced missing-glyph warnings for 16 of them. With the fonts `universal_render` selects, none did, and the median ink overlap with the Qt/HarfBuzz reference rose from 0.229 to 0.852.

A portability check rendered three multilingual charts (a mixed-script line chart, a 4×4 Bengali heatmap and an Arabic and Latin bar chart) on Windows 11 and a clean Debian 13 install, comparing a hand-written per-system font list, automatic per-run selection and the Qt path. Automatic selection needed no font names from the caller. It surfaced one defect, a script font without parentheses on Debian, which the punctuation fallback now handles; a regression test reproduces it on any OS.

Historical note: on Matplotlib 3.10 the same-font comparison in [`evaluation/`](https://github.com/mbs57/universal-render/tree/master/evaluation) showed Bengali and Arabic rendered unshaped with zero warnings, and the Windows wheels of mplcairo and Pillow shipping without Raqm. That still holds for those versions and wheels.

## Installation

```bash
pip install universal-render
```

Or run the [demo notebook](https://github.com/mbs57/universal-render/blob/master/notebooks/universal_render_demo.ipynb) on
[Colab](https://colab.research.google.com/github/mbs57/universal-render/blob/master/notebooks/universal_render_demo.ipynb) or
[Kaggle](https://kaggle.com/kernels/welcome?src=https://github.com/mbs57/universal-render/blob/master/notebooks/universal_render_demo.ipynb) (on Kaggle, enable *Internet* in the notebook settings).

Fonts: Windows works out of the box (Nirmala UI, Segoe UI, Leelawadee UI and others). On Linux and Colab, install Noto fonts (`fonts-noto-core`, `fonts-noto-cjk`); the candidate tables pick them up automatically. PySide6 on a minimal Linux install also needs `libglib2.0-0`.

## Tests

```bash
pytest tests/
```

`tests/test_native.py` runs on Matplotlib 3.11+ and is skipped on older versions.

## Limitations

- Native path: each label gets one ordered font list, and Matplotlib picks a font per character cluster, so a cluster that mixes scripts (a combining mark from one script on a letter from another) cannot be split across fonts.
- Native path: tick labels created later by a locator (for example after interactive zooming) keep their old fonts; set them with `ax.tick_params(labelfontfamily=ur.native_font_families(sample))`.
- Qt path: text is embedded as high-resolution images, so PDF and SVG contain images rather than selectable glyphs, and rotated tick labels are centre-anchored under their tick.
- Vertical writing modes are not supported: traditional Mongolian is drawn horizontally.

## Citation

If you use universal-render in academic work, please cite the bangla-render paper for now: M. B. Shuvo, *bangla-render*, SoftwareX (2026), [doi:10.1016/j.softx.2026.102649](https://doi.org/10.1016/j.softx.2026.102649). A paper on the multilingual framework is in preparation.

## License

[MIT](https://github.com/mbs57/universal-render/blob/master/LICENSE) © 2026 Mrinal Basak Shuvo
