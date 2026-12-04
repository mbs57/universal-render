"""Per-platform report: which fonts are chosen, what is still missing,
and whether both rendering paths draw ink. Writes ci-output/."""
import json, os, platform, sys, warnings
from pathlib import Path

if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import universal_render as ur
from universal_render.diagnostics import SCRIPT_TEST_SAMPLES

out = Path("ci-output"); out.mkdir(exist_ok=True)
tag = f"{platform.system()}-mpl{matplotlib.__version__}"
report = {"platform": platform.platform(), "python": sys.version.split()[0],
          "matplotlib": matplotlib.__version__, "universal_render": ur.__version__,
          "native_shaping": ur.native_shaping_available(), "scripts": {}}

if ur.native_shaping_available():
    for script, text in SCRIPT_TEST_SAMPLES.items():
        fams = ur.native_font_families(text)
        report["scripts"][script] = {"families": fams,
                                     "missing": ur.missing_native_glyphs(text, fams)}

ur.init_renderer()
qt = ur.self_test(mode="qt", verbose=True)
report["qt_self_test"] = qt if isinstance(qt, (dict, list)) else str(qt)
if ur.native_shaping_available():
    report["native_self_test"] = ur.self_test(mode="native", verbose=True)

def chart(mode):
    ur.set_render_mode(mode)
    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot([1, 2, 3, 4, 5, 6], [3, 5, 4, 6, 5, 7], marker="o", label="s")
    ur.set_multilingual_title(ax, "বহুভাষিক প্লট — многоязычный")
    ur.set_multilingual_xlabel(ax, "أشهر السنة (2026)")
    ur.set_multilingual_ylabel(ax, "மாத விற்பனை")
    ur.set_multilingual_xticks(ax, [1, 2, 3, 4, 5, 6], ["এক", "दो", "மூன்று", "أربعة", "ห้า", "六"])
    ur.set_multilingual_legend(ax, ["বিশ্ববিদ্যালয় — University"], loc="upper left")
    ur.apply_multilingual_layout(fig, auto=True)
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        fig.savefig(out / f"chart-{tag}-{mode}.png", dpi=110)
        fig.savefig(out / f"chart-{tag}-{mode}.pdf")
    plt.close(fig)
    return sorted({str(w.message) for w in caught if "missing" in str(w.message).lower()})

from matplotlib import font_manager
report["font_families"] = sorted({f.name for f in font_manager.fontManager.ttflist})
print("Matplotlib sees", len(report["font_families"]), "families")
report["chart_warnings"] = {m: chart(m) for m in ("auto", "qt")}
(out / f"report-{tag}.json").write_text(json.dumps(report, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
miss = {k: v["missing"] for k, v in report["scripts"].items() if v["missing"]}
print(json.dumps({"tag": tag, "native_missing": miss, "chart_warnings": report["chart_warnings"]}, ensure_ascii=False, indent=1))
