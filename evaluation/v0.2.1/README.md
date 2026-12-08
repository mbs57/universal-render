# Evaluation of universal-render 0.2.1

Scripts, raw results and exported charts behind the evaluation in the paper
"Automatic font selection for multilingual scientific figures across
Matplotlib versions and platforms". All runs used universal-render 0.2.1
installed from PyPI and Matplotlib 3.11.1.

The reader study is not included: its responses are kept private to
protect the participants.

## Reproduce the tables from the raw results

```
python summarize.py
```

This prints Table 1 (22 scripts) and Table 2 (36 chart renderings) using
only the Python standard library and the files in this folder.

## Rerun the experiments

Install the pinned versions first:

```
pip install universal-render==0.2.1 matplotlib==3.11.1 PySide6-Essentials==6.12.0 pymupdf pillow numpy
```

| Paper | Command | Output |
|---|---|---|
| RQ1, Table 1 | `python scripts22/run_comparison_native.py` | `scripts22/results.csv`, `scripts22/comparison.png` |
| RQ2, Table 2, Figures 4 and 5 | `python charts/run.py` | `charts/<system>/`: PNG and PDF exports, `results.json`, `per-label.csv`, `environment.json` |
| RQ4, cost | `python timing/timing.py timing/out.json` | timing JSON |

`charts/run.py` writes into `charts/Windows/` or `charts/Linux/` depending on
the system it runs on. Font availability decides the results, so a rerun on a
machine with different fonts installed gives different font lists; the
recorded runs used:

- Windows 11 with its installed fonts (159 families visible to Matplotlib).
- Debian 13 under WSL2 with the Noto core and DejaVu font packages
  (237 families).

Each `environment.json` lists the Python and package versions, every font
file Matplotlib saw (user names in paths replaced by `<user>`), the font
families, and the manual font list used for the `manual` configuration.

## Files

- `charts/run.py`: the chart experiment. Six configurations per chart
  (`default`, `manual`, `runs`, `auto`, `apply`, `qt`) for a line chart, a
  Bengali heatmap and an Arabic and Latin bar chart.
- `charts/<system>/results.json`: per run, the fonts assigned, the
  missing-glyph warnings, the number of labels found verbatim in the PDF
  text, the number of image objects in the PDF, and the extracted PDF text.
- `charts/<system>/per-label.csv`: every intended label and whether it was
  found verbatim in the PDF text. The last column belongs to a separate
  blinded review and holds no results.
- `charts/<system>/inspect-*.png`: contact sheets of all exports.
- `scripts22/`: the 22-script comparison (missing-glyph warnings and
  ink-mask IoU against a Qt/HarfBuzz reference).
- `timing/`: the cost measurement, two runs each for 0.2.0 and 0.2.1 in
  one session on Windows.

The historical comparison on Matplotlib 3.10 is in `../compare_backends.py`
and `../results_backend_comparison.csv`. The portability check runs in the
repository's continuous-integration workflow
(`.github/workflows/cross-platform.yml`, `ci/platform_check.py`).
