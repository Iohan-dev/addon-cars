"""Clips of cars from runs with PHOENIX_SOUND=1, for a person to listen to.
Usage: clips.py OUT DB RUN:CAR:VIEW:FROM:TO=NAME...
Every clip is made louder by the same DB, so that they compare as in the game. CAR may have #2 behind it for its second round.
Prints the level of each clip and warns of cut peaks and of gaps in the recording."""
import re, sys, wave
from pathlib import Path

import numpy as np


def takes(run):
    """(car, view, rate, sound from A to B s of the view) for every view on show in the run"""
    run = Path("build/lab/runs")/run; text = run.with_name(run.name+".log").read_text(errors="replace")
    m = re.search(r"extra add-ons: (.*)", text); names = dict(x.split("=") for x in m[1].split(", ") if "=" in x) if m else {}
    start = float((run/"sound-start.txt").read_text())
    with wave.open(str(run/"sound.wav")) as w:
        rate, ch = w.getframerate(), w.getnchannels(); data = np.frombuffer(w.readframes(w.getnframes()), "<i2").reshape(-1, ch)/32768
    for tsv in sorted(run.glob("mods/.pengvin/data/*/views.tsv")):
        for line in tsv.read_text().splitlines():
            item, view, a, _ = line.split("\t"); at = (float(a)-start)/1000
            yield names.get(item, item), view, rate, lambda x, y, at=at, d=data, r=rate: d[max(0, int((at+x)*r)):int((at+y)*r)]


def main():
    out, gain = Path(sys.argv[1]), 10**(float(sys.argv[2])/20); out.mkdir(parents=True, exist_ok=True)
    for job in sys.argv[3:]:
        src, name = job.split("="); run, car, view, a, b = src.split(":"); car, _, nth = car.partition("#")
        found = [(r, cut) for c, v, r, cut in takes(run) if c == car and v == view]
        rate, cut = found[int(nth or 1)-1]; x = cut(float(a), float(b))
        gaps = int((np.convolve((np.abs(x).max(1) == 0).astype(int), np.ones(rate//100), "valid") >= rate//100).any())
        level = 20*np.log10(np.sqrt((x**2).mean())+1e-9); y = x*gain; top = np.abs(y).max()
        fade = np.minimum(1, np.minimum(np.arange(len(y)), np.arange(len(y))[::-1])/(0.05*rate))[:, None]
        with wave.open(str(out/f"{name}.wav"), "wb") as w:
            w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(rate); w.writeframes((np.clip(y*fade, -1, 1)*32767).astype("<i2").tobytes())
        print(f"{name}: {len(x)/rate:.1f} s, recorded at {level:.1f} dB", "PEAKS CUT" if top > 1 else "", "GAP IN THE RECORDING" if gaps else "")


if __name__ == "__main__":
    main()
