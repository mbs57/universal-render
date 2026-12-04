"""Make the demo notebook install the checked-out package instead of PyPI."""
import json, sys
src, dst = sys.argv[1], sys.argv[2]
nb = json.load(open(src, encoding="utf-8"))
for c in nb["cells"]:
    if c["cell_type"] == "code":
        s = "".join(c["source"]).replace("%pip -q install --upgrade universal-render",
                                         "# universal-render installed from the checkout by CI")
        c["source"] = s
json.dump(nb, open(dst, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
