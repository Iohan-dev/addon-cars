"""Makes a blind listening test out of runs with PHOENIX_SOUND=1 and the view "rev".
Usage: blind.py OUT ROUNDS STOCK=COPY,... [--also CAR] RUN[:CAR,...]...
RUN:CAR,... takes only these cars from a run, e.g. when a copy did not have its donor's sounds there.
Each round is a folder with one named clip per stock car and the same number of copies as X, Y, Z in random order; every clip is used once.
The key goes into OUT-key.txt and is not printed: open it only after the answers are in."""
import random, sys, wave
from pathlib import Path

import numpy as np

from sound import cars


def save(path, rate, x):
    x = x-x.mean(); x = x/max(1e-6, np.abs(x).max())*0.7  # equally loud, so that loudness gives nothing away
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(int(rate)); w.writeframes((x*32767).astype("<i2").tobytes())


def main():
    a = sys.argv[1:]; also = a.pop(a.index("--also")+1) if "--also" in a else None; a = [x for x in a if x != "--also"]
    out, rounds, pairs, runs = Path(a[0]), int(a[1]), dict(p.split("=") for p in a[2].split(",")), a[3:]; clips = {}
    for r in runs:
        r, _, only = r.partition(":")
        for name, rate, cut in cars(Path("build/lab/runs")/r):
            if only and name not in only.split(","):
                continue
            # After the radio is off and a chirp that only Vitello bodies have (0.7 s), and without the horn (7.6 s): both could give the car away.
            x = cut(1.4, 7.2)
            if len(x) > 5.5*rate:
                clips.setdefault(name, []).append((r, rate, x))
    dice = random.SystemRandom(); key = []
    for v in clips.values():
        dice.shuffle(v)
    for i in range(1, rounds+1):
        d = out/f"round{i}"; d.mkdir(parents=True); letters = list("XYZWVU"[:len(pairs)]); dice.shuffle(letters)
        for (stock, copy), letter in zip(pairs.items(), letters):
            for name, file in ((stock, f"stock-{stock}"), (copy, letter)):
                r, rate, x = clips[name].pop(); save(d/f"{file}.wav", rate, x)
            key.append(f"round {i}: {letter} = {stock} (copy {copy}, run {r})")
    if also:
        r, rate, x = clips[also].pop(); save(out/"what-is-this.wav", rate, x)
    Path(f"{out}-key.txt").write_text("\n".join(sorted(key))+"\n"); print(rounds, "rounds in", out, "- clips left:", {k: len(v) for k, v in clips.items()})


if __name__ == "__main__":
    main()
