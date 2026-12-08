"""RQ4 cost measurement, run once per installed universal-render version.

Usage: python timing.py OUTPUT.json
Windows, Matplotlib 3.11.1. Selection: each of the 22 sample words once
in a fresh process (first call, caches filling as in normal use), then
again from the cache. Figures: title, two axis labels and three tick
labels, then a full draw; median of 10 repetitions after 2 warm-up runs.
"""
import json
import statistics
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import universal_render as ur
from universal_render.diagnostics import SCRIPT_TEST_SAMPLES

assert matplotlib.__version__ == "3.11.1"
out = {"universal_render": ur.__version__, "matplotlib": matplotlib.__version__}

first, cached = {}, []
for script, text in SCRIPT_TEST_SAMPLES.items():
    t0 = time.perf_counter()
    ur.native_font_families(text)
    first[script] = (time.perf_counter() - t0) * 1e3
for script, text in SCRIPT_TEST_SAMPLES.items():
    t0 = time.perf_counter()
    for _ in range(1000):
        ur.native_font_families(text)
    cached.append((time.perf_counter() - t0) / 1000 * 1e6)
out["first_call_ms"] = first
out["first_call_ms_max"] = max(first.values())
out["cached_call_us_median"] = statistics.median(cached)

TITLE, XL, YL = "বহুভাষিক প্লট", "أشهر السنة", "மாத விற்பனை"
TICKS = ["এক", "दो", "ห้า"]


def labelled(mode):
    fig, ax = plt.subplots(figsize=(6, 4))
    ax.plot([0, 1, 2], [1, 3, 2])
    if mode == "plain":
        ax.set_title("Multilingual plot")
        ax.set_xlabel("Months of the year")
        ax.set_ylabel("Monthly sales")
        ax.set_xticks([0, 1, 2], ["one", "two", "five"])
    else:
        ur.set_render_mode("qt" if mode == "qt" else "auto")
        ur.set_multilingual_title(ax, TITLE)
        ur.set_multilingual_xlabel(ax, XL)
        ur.set_multilingual_ylabel(ax, YL)
        ur.set_multilingual_xticks(ax, [0, 1, 2], TICKS)
    fig.canvas.draw()
    plt.close(fig)


for mode in ("native", "plain", "qt"):
    for _ in range(2):
        labelled(mode)
    times = []
    for _ in range(10):
        t0 = time.perf_counter()
        labelled(mode)
        times.append((time.perf_counter() - t0) * 1e3)
    out[f"figure_ms_median_{mode}"] = statistics.median(times)

json.dump(out, open(sys.argv[1], "w", encoding="utf-8"), indent=2, ensure_ascii=False)
print({k: (round(v, 2) if isinstance(v, float) else v) for k, v in out.items() if k != "first_call_ms"})
