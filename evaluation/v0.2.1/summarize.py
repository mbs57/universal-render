"""Print Tables 1 and 2 of the paper from the raw results in this folder.

Usage: python summarize.py
Needs only the Python standard library.
"""
import csv
import json
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
MODES = ["default", "manual", "runs", "auto", "apply", "qt"]
CHARTS = ["line", "heatmap", "bidi"]
SYSTEMS = {"Windows": "Windows", "Linux": "Debian"}


def table1():
    rows = list(csv.DictReader(open(HERE / "scripts22" / "results.csv", encoding="utf-8-sig")))
    print("Table 1: 22 scripts, Matplotlib 3.11.1 on Windows 11")
    print(f"{'Script':<12}{'Selected family':<28}{'Warn (default)':<16}{'IoU default':>12}{'IoU selected':>14}")
    for r in rows:
        warn = "yes" if r["default_missing_glyph_warning"] == "True" else "no"
        print(f"{r['script']:<12}{r['selected_families']:<28}{warn:<16}"
              f"{float(r['default_ink_iou']):>12.2f}{float(r['selected_ink_iou']):>14.2f}")
    n_warn = sum(r["default_missing_glyph_warning"] == "True" for r in rows)
    n_sel = sum(r["selected_missing_glyph_warning"] == "True" for r in rows)
    print(f"{'Median':<12}{'':<28}{f'{n_warn}/{len(rows)}':<16}"
          f"{statistics.median(float(r['default_ink_iou']) for r in rows):>12.2f}"
          f"{statistics.median(float(r['selected_ink_iou']) for r in rows):>14.2f}")
    print(f"(selected list: missing-glyph warnings for {n_sel}/{len(rows)} scripts)\n")


def table2():
    data = {}
    for system in SYSTEMS:
        recs = json.load(open(HERE / "charts" / system / "results.json", encoding="utf-8"))
        env = json.load(open(HERE / "charts" / system / "environment.json", encoding="utf-8"))
        labels = list(csv.DictReader(open(HERE / "charts" / system / "per-label.csv", encoding="utf-8-sig")))
        data[system] = (recs, env, labels)
    print("Table 2: 36 chart renderings, Matplotlib 3.11.1")
    print("Warnings: distinct missing-glyph messages, line / heatmap / Arabic-Latin chart.")
    print("Found in PDF: intended labels (of 45) recovered verbatim from the PDF text.")
    print(f"{'Configuration':<15}{'Warn Windows':<15}{'Warn Debian':<15}{'Names':<8}{'Label images':<14}{'Found in PDF'}")
    for mode in MODES:
        cells, names, images, found = [], [], None, []
        for system, (recs, env, labels) in data.items():
            by_chart = {r["chart"]: r for r in recs if r["mode"] == mode}
            cells.append(" / ".join(str(len(by_chart[c]["warnings"])) for c in CHARTS))
            names.append(len(env["manual"]) if mode == "manual" else 0)
            # the heatmap itself is one image object in every mode; subtract it
            base = sum(r["images"] for r in recs if r["mode"] == "default")
            images = sum(by_chart[c]["images"] for c in CHARTS) - base
            mine = [r for r in labels if r["mode"] == mode]
            found.append(f"{sum(r['exact_pdf_substring'] == 'True' for r in mine)}")
        name_cell = " / ".join(map(str, names)) if mode == "manual" else "0"
        print(f"{mode:<15}{cells[0]:<15}{cells[1]:<15}{name_cell:<8}{images:<14}{' / '.join(found)}")


if __name__ == "__main__":
    table1()
    table2()
