"""Chosen pictures enlarged: grid.py OUT.png X0,Y0,X1,Y1 WIDTH ROW...   ROW = RUN/PICTURE,RUN/PICTURE (without .png), crop in the 1280x720 picture"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

R = Path(__file__).resolve().parents[2]/"build/lab/runs"
out, crop, W, rows = sys.argv[1], tuple(map(int, sys.argv[2].split(","))), int(sys.argv[3]), [r.split(",") for r in sys.argv[4:]]
H = W*(crop[3]-crop[1])//(crop[2]-crop[0]); s = Image.new("RGB", (W*max(map(len, rows)), H*len(rows)))
for j, r in enumerate(rows):
    for i, n in enumerate(r):
        run, pic = n.split("/"); p = R/run/"views"/(pic+".png"); p = p if p.exists() else p.with_suffix(".jpg")  # tidy.py makes JPEG of older runs
        x = Image.open(p).convert("RGB").crop(crop).resize((W, H)) if p.exists() else Image.new("RGB", (W, H))
        ImageDraw.Draw(x).text((5, 5), n+("" if p.exists() else ": no picture"), fill="yellow"); s.paste(x, (i*W, j*H))
s.save(out); print(out, s.size)
