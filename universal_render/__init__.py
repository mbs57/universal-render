# universal_render/__init__.py

"""
universal_render: automatic script-aware text for Matplotlib.

Two rendering paths share one API:

- Native (default on Matplotlib 3.11+ with libraqm): Matplotlib shapes
  the text itself and keeps it as vector glyphs in PDF and SVG. This
  package picks an ordered list of installed fonts that covers every
  script run in each string, so labels do not fall back to boxes.
- Qt (Matplotlib older than 3.11, or set_render_mode("qt")): text is
  shaped by Qt's HarfBuzz stack, embedded as image artists, and placed
  by a figure-level layout manager.

Typical usage:

    import universal_render as ur
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots()
    ax.plot([1, 2, 3], [3, 1, 4])

    ur.set_multilingual_title(ax, "বাংলা শিরোনাম")     # Bengali
    ur.set_multilingual_xlabel(ax, "أشهر السنة")        # Arabic (RTL)
    ur.set_multilingual_ylabel(ax, "மாத விற்பனை")       # Tamil
    ur.set_multilingual_xticks(ax, [1, 2, 3], ["एक", "दो", "तीन"])  # Hindi
    ur.apply_multilingual_layout(fig, auto=True)

Or label a figure with plain Matplotlib calls and fix the fonts once:

    ax.set_title("भारत 中国")
    ur.apply_native_fonts(fig)
"""

__version__ = "0.2.1"

# ---------------------------------------------------------------------
# Backend / environment
# ---------------------------------------------------------------------

from .backend import (
    init_renderer,
    ensure_qt_application,
    get_renderer_status,
    check_environment,
    is_headless_environment,
    is_notebook_environment,
    is_colab_environment,
    is_kaggle_environment,
    reset_renderer_state,
)

# ---------------------------------------------------------------------
# Script detection
# ---------------------------------------------------------------------

from .scripts import (
    KNOWN_SCRIPTS,
    RTL_SCRIPTS,
    TextRun,
    detect_char_script,
    detect_script,
    detect_scripts,
    describe_text,
    han_font_script,
    is_default_ignorable,
    is_mixed_script,
    is_rtl_text,
    script_direction,
    scripts_with_native_digits,
    segment_runs,
    to_native_numerals,
)

# Roadmap-compatible alias
script_detection_auto = detect_script

# ---------------------------------------------------------------------
# Font management
# ---------------------------------------------------------------------

from .fonts import (
    SCRIPT_FONT_CANDIDATES,
    auto_font_fallback,
    coverage_report,
    family_exists,
    find_font_for_script,
    font_covers_text,
    font_info,
    get_default_font,
    get_script_font,
    list_available_fonts,
    list_registered_fonts,
    register_font,
    register_fonts,
    resolve_font,
    resolve_fonts_for_runs,
    script_candidates,
    set_default_font,
    set_script_font,
    validate_font,
)

# ---------------------------------------------------------------------
# Rendering
# ---------------------------------------------------------------------

from .renderer import (
    render_text,
    render_text_array,
    render_mixed_text,
    render_paragraph,
    render_text_qimage,
    render_paragraph_qimage,
    measure_text,
    clear_render_cache,
    get_render_cache_info,
    set_render_cache_maxsize,
    set_render_defaults,
    get_render_defaults,
)

# ---------------------------------------------------------------------
# Layout
# ---------------------------------------------------------------------

from .layout import (
    get_layout_manager,
    clear_layout_manager,
)

# ---------------------------------------------------------------------
# Matplotlib-facing APIs
# ---------------------------------------------------------------------

from .mpl_support import (
    set_multilingual_legend,
    set_multilingual_numeric_ticks,
    set_multilingual_title,
    set_multilingual_xlabel,
    set_multilingual_ylabel,
    set_multilingual_suptitle,
    set_multilingual_xticks,
    set_multilingual_yticks,
    add_multilingual_cell_text,
    multilingual_text,
    annotate_multilingual,
    multilingual_paragraph,
    apply_multilingual_layout,
)

# ---------------------------------------------------------------------
# High-level API
# ---------------------------------------------------------------------

from .highlevel import (
    LANGUAGE_TO_SCRIPT,
    font_for_language,
    language_to_script,
    localize_axes,
    localized_numerals,
    multilingual_bar_labels,
    multilingual_heatmap,
    set_language_font,
    supported_languages,
)

# ---------------------------------------------------------------------
# Native Matplotlib text (3.11+)
# ---------------------------------------------------------------------

from .native import (
    apply_native_fonts,
    configure_matplotlib,
    get_render_mode,
    list_native_fonts,
    missing_native_glyphs,
    native_font_families,
    native_shaping_available,
    register_native_font,
    set_render_mode,
)

# ---------------------------------------------------------------------
# Diagnostics / evaluation
# ---------------------------------------------------------------------

from .diagnostics import (
    EXTRA_SCRIPT_TEST_SAMPLES,
    SCRIPT_TEST_SAMPLES,
    benchmark_render,
    save_comparison_figure,
    self_test,
)


def text(ax, *args, **kwargs):
    """
    Short alias for multilingual_text(), so you can write:

        import universal_render as ur
        ur.text(ax, 0.5, 0.5, "বাংলা / العربية / ไทย", coord="axes")
    """
    return multilingual_text(ax, *args, **kwargs)


__all__ = [
    "__version__",
    # backend
    "init_renderer",
    "ensure_qt_application",
    "get_renderer_status",
    "check_environment",
    "is_headless_environment",
    "is_notebook_environment",
    "is_colab_environment",
    "is_kaggle_environment",
    "reset_renderer_state",
    # scripts
    "KNOWN_SCRIPTS",
    "RTL_SCRIPTS",
    "TextRun",
    "detect_char_script",
    "detect_script",
    "detect_scripts",
    "describe_text",
    "han_font_script",
    "is_default_ignorable",
    "is_mixed_script",
    "is_rtl_text",
    "script_direction",
    "script_detection_auto",
    "scripts_with_native_digits",
    "segment_runs",
    "to_native_numerals",
    # fonts
    "SCRIPT_FONT_CANDIDATES",
    "auto_font_fallback",
    "coverage_report",
    "family_exists",
    "find_font_for_script",
    "font_covers_text",
    "font_info",
    "get_default_font",
    "get_script_font",
    "list_available_fonts",
    "list_registered_fonts",
    "register_font",
    "register_fonts",
    "resolve_font",
    "resolve_fonts_for_runs",
    "script_candidates",
    "set_default_font",
    "set_script_font",
    "validate_font",
    # renderer
    "render_text",
    "render_text_array",
    "render_mixed_text",
    "render_paragraph",
    "render_text_qimage",
    "render_paragraph_qimage",
    "measure_text",
    "clear_render_cache",
    "get_render_cache_info",
    "set_render_cache_maxsize",
    "set_render_defaults",
    "get_render_defaults",
    # layout
    "get_layout_manager",
    "clear_layout_manager",
    # mpl support
    "set_multilingual_legend",
    "set_multilingual_numeric_ticks",
    "set_multilingual_title",
    "set_multilingual_xlabel",
    "set_multilingual_ylabel",
    "set_multilingual_suptitle",
    "set_multilingual_xticks",
    "set_multilingual_yticks",
    "add_multilingual_cell_text",
    "multilingual_text",
    "annotate_multilingual",
    "multilingual_paragraph",
    "apply_multilingual_layout",
    "text",
    # high-level
    "LANGUAGE_TO_SCRIPT",
    "font_for_language",
    "language_to_script",
    "localize_axes",
    "localized_numerals",
    "multilingual_bar_labels",
    "multilingual_heatmap",
    "set_language_font",
    "supported_languages",
    # native Matplotlib text
    "apply_native_fonts",
    "configure_matplotlib",
    "get_render_mode",
    "list_native_fonts",
    "missing_native_glyphs",
    "native_font_families",
    "native_shaping_available",
    "register_native_font",
    "set_render_mode",
    # diagnostics
    "EXTRA_SCRIPT_TEST_SAMPLES",
    "SCRIPT_TEST_SAMPLES",
    "benchmark_render",
    "save_comparison_figure",
    "self_test",
]
