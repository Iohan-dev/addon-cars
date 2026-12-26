"""All pictures of views that show something happening, in time order. Usage: strip.py OUT.png RUN VIEW[,VIEW...]"""
import re
import sys
from pathlib import Path

from PIL import Image, ImageDraw

out, run, views = sys.argv[1:]; d = Path(__file__).resolve().parents[2]/"build/lab/runs"/run/"views"; views = views.split(",")
name = re.compile(rf"(\w+)-({'|'.join(views)})(\d*)\.(?:png|jpg)"); rows = {}
for p in d.iterdir():
    if m := name.fullmatch(p.name):
        rows.setdefault(m[1], []).append((views.index(m[2]), int(m[3] or 0), p))
sheet = Image.new("RGB", (320*max(map(len, rows.values())), 180*len(rows)))
for y, car in enumerate(sorted(rows)):
    for x, (_, _, p) in enumerate(sorted(rows[car])):
        sheet.paste(Image.open(p).convert("RGB").resize((320, 180)), (320*x, 180*y)); ImageDraw.Draw(sheet).text((320*x+4, 180*y+4), p.stem, "yellow")
sheet.save(out)
