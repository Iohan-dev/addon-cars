"""Builds MAP.md, the map of how the systems of a vehicle depend on each other, from the "depends_on" and "affects" of the findings.
  depmap.py            writes MAP.md and prints systems without a link and one-sided links
  depmap.py ID         everything that rests on this finding, and everything it rests on"""
import collections, sys
from locations import ROOT
sys.path.insert(0, str(ROOT/"checks"))
from check_findings import load


def links(F):
    """{(from, to)}: "to" rests on "from" """
    return {(d, k) for k, f in F.items() for d in f.get("depends_on", [])} | {(k, a) for k, f in F.items() for a in f.get("affects", [])}


def reach(L, start, back=False):
    seen, todo = set(), [start]
    while todo:
        x = todo.pop()
        for a, b in L:
            a, b = (b, a) if back else (a, b)
            if a == x and b not in seen:
                seen.add(b); todo.append(b)
    return seen


def main():
    F, _ = load(); L = links(F); system = {k: f["system"] for k, f in F.items()}
    if sys.argv[1:]:
        k = sys.argv[1]; print("rests on:", *sorted(reach(L, k, True))); print("carries:", *sorted(reach(L, k))); return
    between = collections.defaultdict(list)
    for a, b in sorted(L):
        if system[a] != system[b]:
            between[system[a], system[b]].append(f"{a} → {b}")
    out = ["# How the systems depend on each other", "", "Written by `tools/depmap.py` from the links in the findings; do not edit. An arrow A → B means: B rests on A, so a change of A can break B.", "",
           "```mermaid", "flowchart LR"]
    out += [f"  {a} -->|{len(v)}| {b}" for (a, b), v in sorted(between.items())]+["```", "", "| From | To | Links |", "|---|---|---|"]
    out += [f"| {a} | {b} | {', '.join(v)} |" for (a, b), v in sorted(between.items())]
    carry = sorted(((len(reach(L, k)), k) for k in F), reverse=True)[:12]
    out += ["", "## What carries the most", "", "| Finding | Level | Others resting on it | Claim |", "|---|---|---|---|"]
    out += [f"| {k} | {F[k]['level']} | {n} | {F[k]['claim']} |" for n, k in carry if n]
    (ROOT/"MAP.md").write_text("\n".join(out)+"\n")
    linked = {x for p in between for x in p}
    print(f"{len(F)} findings, {len(L)} links, {len(between)} pairs of systems; systems without a link to others: {sorted(set(system.values())-linked)}")
    print("findings without any link:", *sorted(k for k in F if not any(k in l for l in L)))


if __name__ == "__main__":
    main()
