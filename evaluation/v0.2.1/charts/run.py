from pathlib import Path
import csv, json, platform, sys, warnings, unicodedata, os
from importlib.metadata import version
os.environ.setdefault("MPLBACKEND","Agg")
if sys.platform.startswith("linux"):
    os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import font_manager
import numpy as np
import pymupdf
from PIL import Image,ImageDraw
import universal_render as ur

assert mpl.__version__=="3.11.1"
assert ur.__version__=="0.2.1", ur.__version__
MODES=["default","manual","runs","auto","apply","qt"]
# default: plain Matplotlib 3.11, no font configuration at all
# manual: hand-written per-system rcParams list (unchanged from the 0.1.3 study)
# runs:   plain Matplotlib + families from the Qt resolver (unchanged)
# auto:   0.2.1 default user API, set_multilingual_* (native text on 3.11)
# apply:  plain Matplotlib calls + ur.apply_native_fonts(fig)
# qt:     set_multilingual_* forced onto the Qt raster path
# All modes use the same point sizes: title 14, axis labels 12, ticks and
# legend at rcParams defaults, cells 10.
system=platform.system()
out=Path(__file__).resolve().parent/system
out.mkdir(exist_ok=True)
manual=(["Nirmala UI","Segoe UI","Leelawadee UI","DejaVu Sans"] if system=="Windows" else
        ["Noto Sans Bengali","Noto Sans Devanagari","Noto Sans Tamil","Noto Sans Arabic","Noto Sans Thai","DejaVu Sans"])
def dump(name,data):
    (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
families=sorted({f.name for f in font_manager.fontManager.ttflist})
dump("environment.json",dict(platform=platform.platform(),python=sys.version,versions={k:version(k) for k in ["matplotlib","PySide6-Essentials","Pillow","PyMuPDF","numpy"]},ur_source=ur.__file__,ur_version=getattr(ur,"__version__","unknown"),font_files=sorted({str(f.fname) for f in font_manager.fontManager.ttflist}),families=families,manual=manual,manual_unavailable=[f for f in manual if f not in families],manual_post_run_changes=0))
heat=["বিশ্ববিদ্যালয়","শিক্ষার্থী","শ্রদ্ধা","স্বাস্থ্য","প্রশ্ন","ক্ষেত্র","গ্রন্থ","দৃষ্টি","শ্রেণি","যুক্তি","শক্তি","সম্পর্ক","বন্ধু","ব্যক্তি","কর্ম","অঙ্ক"]
cases={
"line":("বহুভাষিক প্লট — многоязычный","أشهر السنة","மாத விற்பனை",["এক","दो","மூன்று","أربعة","ห้า","six"],"বিশ্ববিদ্যালয় — University"),
"heatmap":("বাংলা যুক্তাক্ষর — Matrix","নমুনা","শ্রেণি",["ক","খ","গ","ঘ"],None),
"bidi":("القاهرة Cairo ٢٠٢٦ — Q4","الفترة (2026)","القيمة USD",["يناير A1","فبراير B2","مارس C3","أبريل D4"],"إجمالي Total ٢٠٢٦")}
records=[]; scores=[]
for case,(title,xlabel,ylabel,ticks,legend) in cases.items():
 for mode in MODES:
    mpl.rcdefaults()
    ur.set_render_mode("qt" if mode=="qt" else "auto")
    api = mode in ("auto","qt")
    mpl.rcParams["pdf.fonttype"]=42
    if mode=="manual": mpl.rcParams["font.family"]=manual
    fig,ax=plt.subplots(figsize=(7,5),dpi=100)
    items=[]; roles=[]; assigned={}
    def mark(role,text,artist=None):
        roles.append((role,text))
        if artist is not None: items.append(artist)
    x=list(range(len(ticks))) if case=="heatmap" else list(range(1,len(ticks)+1))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        if case=="line": handle,=ax.plot(x,[3,5,4,6,5,7],marker="o")
        elif case=="bidi": handle=ax.bar(x,[4,6,3,7])
        else: ax.imshow(np.arange(16).reshape(4,4),cmap="Blues",vmin=0,vmax=30)
        for role,txt,fs,pt in [("title",title,34,14),("xlabel",xlabel,26,12),("ylabel",ylabel,26,12)]:
            if api:
                art=getattr(ur,"set_multilingual_"+role)(ax,txt,fontsize=pt)
                mark(role,txt,art if mode=="auto" else None)
            else: mark(role,txt,getattr(ax,"set_"+role)(txt,fontsize=pt))
        for axis,positions,labels in [("x",x,ticks)]+([("y",x,["১","২","৩","৪"])] if case=="heatmap" else []):
            if api:
                res=getattr(ur,"set_multilingual_"+axis+"ticks")(ax,positions,labels)
                arts=list(res) if mode=="auto" else [None]*len(labels)
            else:
                getattr(ax,"set_"+axis+"ticks")(positions,labels)
                arts=getattr(ax,"get_"+axis+"ticklabels")()
            for i,(label,artist) in enumerate(zip(labels,arts)): mark(axis+str(i),label,artist)
        if legend:
            if api:
                leg=ur.set_multilingual_legend(ax,[legend],[handle],loc="upper left")
                mark("legend",legend,leg.get_texts()[0] if mode=="auto" else None)
            else: mark("legend",legend,ax.legend([handle],[legend],loc="upper left").get_texts()[0])
        if case=="heatmap":
            for i,word in enumerate(heat):
                row,col=divmod(i,4)
                if api:
                    c=ur.add_multilingual_cell_text(ax,row,col,word,rows=4,cols=4,fontsize=10)
                    mark("cell"+str(i),word,c if mode=="auto" else None)
                else: mark("cell"+str(i),word,ax.text(col,row,word,ha="center",va="center",fontsize=10))
        if mode=="runs":
            for art in items:
                txt=art.get_text()
                fam=list(dict.fromkeys(r["family"] for r in ur.resolve_fonts_for_runs(txt)))
                if fam: art.set_fontfamily(fam)
                assigned[txt]=fam
        if mode=="apply":
            assigned=ur.apply_native_fonts(fig)
        if mode=="auto":
            assigned={a.get_text():list(a.get_fontfamily()) for a in items}
        if api: ur.apply_multilingual_layout(fig,auto=True)
        else: fig.tight_layout()
        for ext in ["png","pdf"]: fig.savefig(out/f"{case}-{mode}.{ext}",dpi=200,bbox_inches="tight")
        plt.close(fig)
    msgs=sorted({str(w.message) for w in caught})
    with pymupdf.open(out/f"{case}-{mode}.pdf") as pdf:
        page=pdf[0]; txt=unicodedata.normalize("NFC",page.get_text())
        pix=page.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5))
        preview=Image.frombytes("RGB",(pix.width,pix.height),pix.samples)
        nimages=len(page.get_image_info())
    hits=0
    for role,label in roles:
        match=unicodedata.normalize("NFC",label) in txt
        hits+=match
        scores.append([case,mode,role,label,match,"pending"])
    records.append(dict(chart=case,mode=mode,fonts=assigned,warnings=msgs,labels=len(roles),exact_pdf_hits=hits,images=nimages,pdf_text=txt))
    if mode==MODES[0]: sheet=Image.new("RGB",(len(MODES)*480,2*370),"white")
    col=MODES.index(mode)
    for row,img in enumerate([Image.open(out/f"{case}-{mode}.png").convert("RGB"),preview]):
        img.thumbnail((478,340)); sheet.paste(img,(col*480,row*370+24))
        ImageDraw.Draw(sheet).text((col*480+5,row*370+4),f"{mode}   {['PNG','PDF'][row]}",fill="black")
    if mode=="qt": sheet.save(out/f"inspect-{case}.png")
dump("results.json",records)
with (out/"per-label.csv").open("w",encoding="utf-8-sig",newline="") as f:
    writer=csv.writer(f); writer.writerow(["chart","mode","role","intended_label","exact_pdf_substring","independent_reader_status"]); writer.writerows(scores)
print([(r["chart"],r["mode"],r["exact_pdf_hits"],r["labels"],len(r["warnings"])) for r in records])

