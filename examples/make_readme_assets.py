"""
Rebuild the images in assets/ that the README shows.

Run from the repository root with Matplotlib 3.11 or newer:

    python examples/make_readme_assets.py

Every label is ordinary Matplotlib text; universal_render only chooses
the fonts. The images were made on Windows 11, so the fonts are the
Windows system fonts (Nirmala UI, Segoe UI, Leelawadee UI and others).
"""
import os
import sys
import warnings

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import universal_render as ur  # noqa: E402
from universal_render.diagnostics import SCRIPT_TEST_SAMPLES  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
DPI = 200

if not ur.native_shaping_available():
    sys.exit("needs Matplotlib >= 3.11 with libraqm")


def save(fig, name, **kw):
    path = os.path.join(OUT, name)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig.savefig(path, **kw)
    plt.close(fig)
    missing = {str(w.message) for w in caught if "missing from font" in str(w.message)}
    print(f"{name}: {len(missing)} missing-glyph warnings")
    return missing


def comparison():
    """Default font (left) against the automatic font list (right)."""
    rows = list(SCRIPT_TEST_SAMPLES.items())
    n = len(rows)
    # Missing-glyph boxes are wider than shaped text, so the left column
    # gets more room.
    fig, axes = plt.subplots(1, 2, figsize=(12, 0.42 * n + 0.9),
                             gridspec_kw={"width_ratios": [1.45, 1]})
    for ax, title in zip(axes, ("Matplotlib 3.11, default font",
                                "Matplotlib 3.11 + universal-render")):
        ax.set_xlim(0, 1)
        ax.set_ylim(0, n)
        ax.axis("off")
        ax.set_title(title, fontsize=13, pad=10)
    for i, (script, text) in enumerate(rows):
        y = n - i - 0.5
        axes[0].text(-0.04, y, script, fontsize=9.5, ha="right", va="center",
                     color="0.35")
        axes[0].text(0.5, y, text, fontsize=13.5, ha="center", va="center")
        axes[1].text(0.5, y, text, fontsize=13.5, ha="center", va="center",
                     fontfamily=ur.native_font_families(text))
    fig.subplots_adjust(left=0.09, right=0.99, top=0.95, bottom=0.01, wspace=0.04)
    # The left column is meant to show missing glyphs.
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        fig.savefig(os.path.join(OUT, "comparison_before_after.png"), dpi=160)
    plt.close(fig)
    print("comparison_before_after.png: left column shows the default font")


def line_plot():
    fig, ax = plt.subplots(figsize=(7, 4.4), layout="constrained")
    x = [1, 2, 3, 4, 5, 6]
    ax.plot(x, [3, 5, 4, 6, 5, 7], marker="o", label="a")
    ax.plot(x, [2, 3, 3.5, 4, 4.8, 5.5], marker="s", label="b")
    ur.set_multilingual_title(ax, "বহুভাষিক প্লট · многоязычный график", fontsize=14)
    ur.set_multilingual_xlabel(ax, "أشهر السنة (2026)")
    ur.set_multilingual_ylabel(ax, "மாத விற்பனை")
    ur.set_multilingual_xticks(ax, x, ["এক", "दो", "மூன்று", "أربعة", "ห้า", "六"])
    ur.set_multilingual_legend(ax, ["বিশ্ববিদ্যালয় (University)", "大学 · 대학교"],
                               loc="upper left")
    ax.grid(alpha=0.3)
    return save(fig, "line_plot_six_scripts.png", dpi=DPI)


def heatmap():
    words = [
        ["খুশি", "खुशी", "மகிழ்ச்சி"],
        ["فرح", "ความสุข", "joy"],
        ["দুঃখ", "दुख", "சோகம்"],
    ]
    data = np.array([[0.82, 0.91, 0.76], [0.35, 0.48, 0.88], [0.05, 0.67, 0.71]])
    fig, ax = plt.subplots(figsize=(6, 5.2), layout="constrained")
    ur.multilingual_heatmap(
        ax, data, labels=words,
        row_labels=["আনন্দ", "سعادة", "দুঃখ"],
        col_labels=["বাংলা", "हिन्दी", "தமிழ்"],
        title="Emotion · আবেগ · عاطفة",
        cmap="viridis", cell_font_size=None,
    )
    for t in ax.texts:
        t.set_fontsize(15)
    return save(fig, "heatmap_six_scripts.png", dpi=DPI)


def styling():
    fig, ax = plt.subplots(figsize=(7, 4.8), layout="constrained")
    months = ["জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে"]
    ax.plot(range(5), [2, 4, 3, 5, 4.5], marker="o", color="C2")
    ax.fill_between(range(5), [2, 4, 3, 5, 4.5], alpha=0.12, color="C2")
    ur.set_multilingual_suptitle(fig, "বার্ষিক প্রতিবেদন ২০২৬", fontsize=16, weight="bold")
    ur.set_multilingual_title(ax, "মাসিক বিক্রয় · تقرير شهري", loc="left", fontsize=12)
    ur.set_multilingual_xticks(ax, range(5), months, rotation=35)
    ur.set_multilingual_numeric_ticks(ax, script="Bengali", axis="y",
                                      positions=[2, 3, 4, 5])
    ur.set_multilingual_xlabel(ax, "महीना")
    ur.set_multilingual_ylabel(ax, "மதிப்பு")
    ur.annotate_multilingual(ax, "সর্বোচ্চ", xy=(3, 5), xytext=(1.6, 4.85),
                             arrowprops=dict(arrowstyle="->", color="0.3"))
    ax.set_ylim(1.5, 5.5)
    ax.grid(alpha=0.3)
    return save(fig, "styling_showcase.png", dpi=DPI)


# Language names in their own scripts.
ENDONYMS = [
    "বাংলা", "हिन्दी", "தமிழ்", "తెలుగు", "ಕನ್ನಡ", "മലയാളം", "ગુજરાતી",
    "ਪੰਜਾਬੀ", "ଓଡ଼ିଆ", "සිංහල", "العربية", "اردو", "فارسی", "עברית",
    "ไทย", "ລາວ", "ខ្មែរ", "မြန်မာ", "中文", "日本語", "한국어", "Русский",
    "Ελληνικά", "ქართული", "Հայերեն", "አማርኛ", "བོད་ཡིག", "ދިވެހި", "ᏣᎳᎩ",
    "ⵜⴰⵎⴰⵣⵉⵖⵜ", "ᱥᱟᱱᱛᱟᱲᱤ", "ߒߞߏ", "English",
]


def banner():
    """README header: the package name over language names in many scripts."""
    bg, fg = "#0f1b2d", "#ffffff"
    fig = plt.figure(figsize=(12, 3.6), facecolor=bg)
    shades = ["#7fb3ff", "#a9cbff", "#5c95e6", "#c7dcff", "#8fc1e8"]
    k = 0
    # one row of names above the package name, two below it
    layout = [(0.885, ENDONYMS[0:11]), (0.205, ENDONYMS[11:22]), (0.075, ENDONYMS[22:33])]
    for y, names in layout:
        xs = np.linspace(0.045, 0.955, len(names))
        for x, name in zip(xs, names):
            fig.text(x, y, name, ha="center", va="center", fontsize=15,
                     color=shades[k % len(shades)],
                     fontfamily=ur.native_font_families(name))
            k += 1
    fig.text(0.5, 0.58, "universal-render", ha="center", va="center",
             fontsize=50, color=fg, weight="bold",
             fontfamily=ur.native_font_families("universal-render"))
    fig.text(0.5, 0.385, "automatic fonts for every script in Matplotlib",
             ha="center", va="center", fontsize=16, color="#c7dcff",
             fontfamily=ur.native_font_families("a"))
    return save(fig, "banner.png", dpi=150, facecolor=bg)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    comparison()
    line_plot()
    heatmap()
    styling()
    banner()
