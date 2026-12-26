"""One picture per view with all cars of one or more runs side by side, named. sheet.py OUT.png VIEW[,VIEW...] RUN... [--names]
Rows are views (the last picture of each), columns the cars of each run, in the order they were spawned."""
import re, sys
from pathlib import Path
from PIL import Image, ImageDraw
RUNS = Path(__file__).resolve().parents[2]/"build/lab/runs"
out, views, runs = sys.argv[1], sys.argv[2].split(","), sys.argv[3:]
cols = []
for r in runs:
    names = dict(x.split("=") for x in re.search(r"extra add-ons: (.*)", (RUNS/(r+".out")).read_text())[1].split(", "))
    cols += [(r, item, car) for item, car in names.items()]
W, H = (640, 360) if len(cols) < 4 else (480, 270)
sheet = Image.new("RGB", (W*len(cols), H*len(views)), "black"); d = ImageDraw.Draw(sheet)
for x, (r, item, car) in enumerate(cols):
    for y, v in enumerate(views):
        v, _, pick = v.partition(":")  # view:N takes the N-th picture
        f = sorted((RUNS/r/"views").glob(f"{item}-{v}.*"))+sorted((RUNS/r/"views").glob(f"{item}-{v}[0-9]*.*"), key=lambda p: int(re.search(r"(\d+)\.\w+$", p.name)[1]))
        f = [p for p in f if re.fullmatch(re.escape(f"{item}-{v}")+r"\d*\.(png|jpg)", p.name)]  # tidy.py makes JPEG of older runs
        if f:
            sheet.paste(Image.open(f[int(pick) if pick else -1]).convert("RGB").resize((W, H)), (x*W, y*H))
        d.text((x*W+6, y*H+4), f"{car} {r} {v}{'' if f else ': no picture'}", fill="yellow", font_size=18)
sheet.save(out); print(out, sheet.size)
