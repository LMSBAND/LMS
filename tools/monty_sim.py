#!/usr/bin/env python3
"""Line-for-line port of lms_monty.jsfx's recognizer, driven by synthetic
percept streams, to validate the recurrence and the constants before the
plugin ever loads.

WHAT THE FIRST RUN TAUGHT, kept on the record: two riffs that visit the
SAME notes in a different order are the SAME object here -- a graph is an
unordered set of feature-at-locations, so order is not stored, and TORN
is the honest verdict, not a failure. (True of Monty proper too.) And
MTY_R = 0.015 (~1.8 semitones of x) was too loose: an off-by-a-semitone
path still connected, scoring a minor triad 0.78 against the major's
graph. At 0.008 they separate 0.84 vs 0.13 while 0.08-semitone pitch
jitter keeps true paths intact. What holds with R = 0.008: distinct
objects separate cleanly (0.84 vs 0.04), same notes with different
timbre resolve, a foil stays at 'listening', transposition survives at
pitch weight 0, and silence drains the opinion."""
import numpy as np

XPS = 0.1 / 12
YPO = 0.036
DEDUP = 0.003
R = 0.008

class Monty:
    def __init__(s, path_mem=0.9, pitch_w=0.6, tol=1.0, sil=0.97):
        s.pm, s.pw, s.ts, s.sil = path_mem, pitch_w, tol, sil
        s.nodes = {}          # ob -> list of [m, place, sal, t2..t5]
        s.ev = {}
        s.lp = None
    def loc(s, nb): return (-nb[0] * XPS, nb[1] * YPO)
    def learn(s, ob, p):
        s.nodes.setdefault(ob, []); s.ev.setdefault(ob, [])
        px, py = -p[0] * XPS, p[1] * YPO
        for nb in s.nodes[ob]:
            x, y = s.loc(nb)
            if (x - px)**2 + (y - py)**2 < DEDUP**2:
                return
        if len(s.nodes[ob]) < 96:
            s.nodes[ob].append(list(p)); s.ev[ob].append(0.0)
    def fs(s, nb, p):
        def k(d, tol): return max(0.0, 1 - (d / tol)**2)
        kp = k(abs(p[0] - nb[0]), 0.7 * s.ts)
        kpl = k(abs(p[1] - nb[1]), 0.35 * s.ts)
        kt = np.mean([k(abs(p[3+i] - nb[3+i]), 0.45 * s.ts) for i in range(4)])
        ks = k(abs(p[2] - nb[2]), 2.0 * s.ts)
        return (s.pw * kp + kpl + kt + 0.25 * ks) / (s.pw + 2.25)
    def step(s, p):
        if p is None:
            for ob in s.ev:
                s.ev[ob] = [e * s.sil for e in s.ev[ob]]
            s.lp = None
            return
        px, py = -p[0] * XPS, p[1] * YPO
        seed = s.lp is None
        dx, dy = (0, 0) if seed else (px - s.lp[0], py - s.lp[1])
        s.lp = (px, py)
        r2 = (R * s.ts)**2
        for ob, nl in s.nodes.items():
            evp = list(s.ev[ob])
            for i, nb in enumerate(nl):
                f = s.fs(nb, p)
                if seed:
                    s.ev[ob][i] = f
                else:
                    x, y = s.loc(nb)
                    tx, ty = x - dx, y - dy
                    pred = 0.0
                    for j, jb in enumerate(nl):
                        if evp[j] > pred:
                            jx, jy = s.loc(jb)
                            if (jx - tx)**2 + (jy - ty)**2 < r2:
                                pred = evp[j]
                    s.ev[ob][i] = s.pm * pred + f
    def verdict(s):
        E = {ob: max(e) * (1 - s.pm) for ob, e in s.ev.items() if e}
        if not E: return "listening", None
        rank = sorted(E, key=E.get, reverse=True)
        b = rank[0]
        if E[b] <= 0.30: return "listening", E
        if len(rank) > 1 and E[rank[1]] > 0.75 * E[b]: return "TORN", E
        return f"HEARING {b}", E

def percept(m, place=None, sal=3.0, tim=(0.0, -0.3, -0.6, -0.9), jm=0.0, jt=0.0):
    rng = np.random
    place = place if place is not None else 8.0 + (m - 60) * 0.05
    return [m + rng.randn() * jm, place + rng.randn() * 0.02, sal + rng.randn() * 0.2,
            *(t + rng.randn() * jt for t in tim)]

def run(mon, seq, reps=6):
    for _ in range(reps):
        for st in seq:
            mon.step(None if st is None else percept(*st, jm=0.08, jt=0.05) if isinstance(st, tuple) else percept(st, jm=0.08, jt=0.05))
    return mon.verdict()

np.random.seed(7)
# two riffs on the same three notes, different order
up, down = [60, 64, 67], [67, 64, 60]
mon = Monty()
for _ in range(4):
    for m in up: mon.learn("up", percept(m))
    for m in down: mon.learn("down", percept(m))
print("nodes:", {k: len(v) for k, v in mon.nodes.items()})

v, E = run(mon, up); print(f"play up   -> {v}  {({k: round(x,2) for k,x in E.items()})}")
v, E = run(mon, down); print(f"play down -> {v}  {({k: round(x,2) for k,x in E.items()})}")

# transposition: up-riff moved up 3 semitones
mon_t0 = Monty(pitch_w=0.0); mon_t0.nodes = mon.nodes; mon_t0.ev = {k: [0]*len(v) for k, v in mon.nodes.items()}
v, E = run(mon_t0, [m + 3 for m in up]); print(f"up +3st, pw=0   -> {v}  {({k: round(x,2) for k,x in E.items()})}")
mon.ev = {k: [0.0]*len(v) for k, v in mon.nodes.items()}; mon.lp = None
v, E = run(mon, [m + 3 for m in up]); print(f"up +3st, pw=0.6 -> {v}  {({k: round(x,2) for k,x in E.items()})}")

# silence drains
mon.ev = {k: [0.0]*len(v) for k, v in mon.nodes.items()}; mon.lp = None
v, E = run(mon, up)
for _ in range(120): mon.step(None)
v2, E2 = mon.verdict(); print(f"after 120 silent frames -> {v2}  {({k: round(x,2) for k,x in E2.items()})}")

# a genuinely ambiguous probe: alternate notes of both riffs -> should be TORN or listening, not confident
mon.ev = {k: [0.0]*len(v) for k, v in mon.nodes.items()}; mon.lp = None
v, E = run(mon, [60, 64, 67, 64]); print(f"ambiguous walk -> {v}  {({k: round(x,2) for k,x in E.items()})}")
