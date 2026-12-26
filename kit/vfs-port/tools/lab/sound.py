"""Compares what cars sound like in runs with PHOENIX_SOUND=1 and the view "rev". Usage: sound.py [--png OUT] RUN...
Idling (1 to 2.8 s), revving (3.3 to 6 s) and horn (7.6 to 8.4 s) are each turned into the loudness of 40 bands from 40 Hz to 12 kHz.
Printed: level in dB, then for every pair of cars how far the band profiles differ (dB, after equal loudness).
Repeats of one car, and a copy beside its stock car, show how large a difference means nothing."""
import re
import sys
import wave
from pathlib import Path

import numpy as np

PARTS = {"idle": (1, 2.8), "rev": (3.3, 6), "horn": (7.6, 8.4)}
EDGES = np.geomspace(40, 12000, 41)


def cars(run):
    run = Path(run); log = open(run/"mods/.pengvin/logs/phoenix-drive.log", errors="replace").read()
    names = {}
    said = run.with_name(run.name+".log"); listed = re.search(r"extra add-ons: (.*)", said.read_text()) if said.exists() else None
    for text in ([listed.group(1)] if listed else []):
        names |= dict(x.split("=") for x in text.split(", "))
    start = float((run/"sound-start.txt").read_text())
    with wave.open(str(run/"sound.wav")) as w:
        rate = w.getframerate(); data = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, w.getnchannels()).mean(1)/32768
    for tsv in run.glob("mods/.pengvin/data/*/views.tsv"):
        for line in tsv.read_text().splitlines():
            item, view, a, b = line.split("\t")
            if view == "rev":
                at = (float(a)-start)/1000
                yield names.get(item, item), rate, lambda x, y, at=at: data[int((at+x)*rate):int((at+y)*rate)]


def bands(x, rate):
    n = 8192; w = np.hanning(n); s = np.zeros(n//2+1); k = 0
    for i in range(0, len(x)-n, n//2):
        s += abs(np.fft.rfft(x[i:i+n]*w))**2; k += 1
    f = np.fft.rfftfreq(n, 1/rate); out = np.array([s[(f >= a) & (f < b)].sum() for a, b in zip(EDGES, EDGES[1:])])/max(k, 1)
    return 10*np.log10(out+1e-9)


if __name__ == "__main__":
    args = sys.argv[1:]; png = args[1] if args[0] == "--png" else None; args = args[2:] if png else args; rows = []; clips = []
    for r in args:
        for name, rate, cut in cars(Path("build/lab/runs")/r if not Path(r).exists() else r):
            rows.append((f"{name} {Path(r).name}", {p: bands(cut(*t), rate) for p, t in PARTS.items()}, {p: 20*np.log10(np.sqrt((cut(*t)**2).mean())+1e-6) for p, t in PARTS.items()}))
            clips.append((name, rate, cut(0, 9)))
    print(f"{'level dB':24}", *(f"{p:>7}" for p in PARTS))
    for n, _, lev in rows:
        print(f"{n:24}", *(f"{lev[p]:7.1f}" for p in PARTS))
    for p in PARTS:
        print(f"\n{p}: difference in dB"); m = np.array([b[p]-b[p].mean() for _, b, _ in rows])
        for i, (n, *_ ) in enumerate(rows):
            print(f"{n:24}", *(f"{np.sqrt(((m[i]-m[j])**2).mean()):5.1f}" for j in range(len(rows))))
    if png:
        from PIL import Image, ImageDraw
        sheet = Image.new("RGB", (900, 170*len(clips)))
        for k, (n, rate, x) in enumerate(clips):
            w = 2048; hop = max(1, len(x)//900); s = np.array([abs(np.fft.rfft(x[i:i+w]*np.hanning(w)))[:460] for i in range(0, len(x)-w, hop)]).T[::-1]
            v = np.clip((20*np.log10(s+1e-6)+60)*2.6, 0, 255).astype("u1"); sheet.paste(Image.fromarray(v).resize((900, 160)), (0, 170*k)); ImageDraw.Draw(sheet).text((5, 170*k+4), n, "yellow")
        sheet.save(png)
