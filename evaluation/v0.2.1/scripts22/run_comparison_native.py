"""Run with Python, Matplotlib 3.11, Pillow, NumPy and universal-render installed."""
from pathlib import Path
import csv
import warnings
import numpy as np
import matplotlib as mpl
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.font_manager import FontProperties, findfont
from PIL import Image, ImageDraw, ImageFont, ImageChops
import PySide6
import universal_render as ur
from universal_render.diagnostics import SCRIPT_TEST_SAMPLES

out = Path(__file__).resolve().parent
mpl.rcdefaults()
assert mpl.__version__.startswith("3.11.")
assert ur.__version__=="0.2.1"
ur.init_renderer()

def crop(im):
    box = ImageChops.invert(im).getbbox()
    assert box and box[0] > 0 and box[2] < im.width
    return im.crop(box)

def agg(text, props):
    fig = Figure(figsize=(22,2), dpi=100, facecolor="white")
    canvas = FigureCanvasAgg(fig)
    fig.text(.5,.5,text,fontproperties=props,ha="center",va="center")
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        canvas.draw()
    messages = [str(w.message).lower() for w in caught]
    missing = any("glyph" in msg and "missing" in msg for msg in messages)
    return crop(Image.fromarray(np.asarray(canvas.buffer_rgba())).convert("L")), missing

def mask(im):
    return np.asarray(im.resize((512,64),Image.Resampling.LANCZOS)) < 240

def overlap(a,b):
    x,y=mask(a),mask(b)
    return np.logical_and(x,y).sum()/np.logical_or(x,y).sum()

rows=[]
images=[]
for script,text in SCRIPT_TEST_SAMPLES.items():
    # 0.2.1: Qt-free selector over Matplotlib's own font inventory
    fams=ur.native_font_families(text)
    family=fams[0]
    path=findfont(FontProperties(family=[family]),fallback_to_default=False)
    default,w1=agg(text,FontProperties(size=31.68))
    selected,w2=agg(text,FontProperties(family=fams,size=31.68))
    arr=Image.fromarray(ur.render_text_array(text,font_size=44,font_family=family)).convert("RGBA")
    white=Image.new("RGBA",arr.size,"white")
    white.alpha_composite(arr)
    qt=white.convert("L")
    qt=qt.crop(ImageChops.invert(qt).getbbox())
    rows.append((script,text,' + '.join(fams),Path(path).name,w1,w2,overlap(default,qt),overlap(selected,qt)))
    images.append((script,[default,selected,qt]))
fields=['script','text','selected_families','font_file','default_missing_glyph_warning','selected_missing_glyph_warning','default_ink_iou','selected_ink_iou']
with (out/'results.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    writer=csv.writer(stream)
    writer.writerow(fields)
    writer.writerows(rows)

font=ImageFont.truetype('segoeui.ttf',30)
bold=ImageFont.truetype('segoeuib.ttf',30)
widths=[185,445,570,570]
canvas=Image.new("L",(sum(widths),80+len(rows)*77),255)
draw=ImageDraw.Draw(canvas)
for i,name in enumerate(['Script','Agg default','Agg selected font','Universal Render']):
    draw.text((sum(widths[:i])+8,25),name,font=bold,fill=0)
for i,(script,imgs) in enumerate(images):
    y=80+i*77
    draw.line((0,y,canvas.width,y),fill=215)
    draw.text((8,y+38),script,anchor='lm',font=font,fill=0)
    for j,im in enumerate(imgs,1):
        im.thumbnail((widths[j]-20,70),Image.Resampling.LANCZOS)
        canvas.paste(im,(sum(widths[:j])+8,y+(77-im.height)//2))
canvas.save(out/'comparison.png')
print(mpl.__version__,PySide6.__version__,findfont(FontProperties()),[(k,v) for k,v in mpl.rcParams.items() if 'layout_engine' in k])
for row in rows: print(row[0],row[4:6],*(round(x,3) for x in row[-2:]))
print('median',np.median([r[-2:] for r in rows],axis=0))
