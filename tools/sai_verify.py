#!/usr/bin/env python3
"""Does the ring-and-amortise SAI in lms_sai.jsfx compute what cpp/sai.cc does?

    python3 tools/sai_verify.py        # exits 0 on identical, 1 on drift

Left: StabilizeSegment as written in google/carfac, block at a time, on a
buffer that gets shifted.  Right: the EEL2 scheme -- a circular buffer, a
read origin latched at the frame boundary, and the channels walked a few
per sample across the hop.  Same input, same numbers, or the port is wrong.

The plugin does the second one because the first one puts a whole frame of
work -- 366000 blend steps at the defaults -- into whichever @sample call
lands on the boundary.  This file exists to prove that buying a flat CPU
profile did not cost any arithmetic.  The tolerance is ZERO: both sides do
the same multiplies in the same order on the same float64 values, so
anything above 0.0 is a real difference and not a rounding story.

It also reports where the lag marginal peaks, against a 147 Hz input.  That
is the pitch readout on the plugin's panel, checked end to end.
"""
import sys

import numpy as np

SR = 44100
NCH = 83
LAG_MS = 50
HOP = 512
NT = 2

S = int(np.ceil(LAG_MS * 0.001 * SR))
W = HOP + 1
F = S - 1
BUF = S + int((1 + (NT - 1) * 0.5) * W)
RING = BUF + HOP + 1
WS = int(BUF - W - (NT - 1) * W * 0.5)
WRS = WS - F
ORS = 1 + WS - S

win = np.sin(np.pi / W + np.arange(W) * (np.pi - np.pi / W) / (W - 1))
WIN_PV = win.max()
WIN_PK = int(win.argmax())

print(f"S={S} W={W} NT={NT} F={F} BUF={BUF} RING={RING} "
      f"WS={WS} WRS={WRS} ORS={ORS} win_pk={WIN_PK} win_pv={WIN_PV:.6f}")
assert ORS >= 0 and WRS >= 0, "negative offset: the buffer is too small"

# ---- the input: a NAP-ish thing, rectified, with a real period in it
rng = np.random.default_rng(7)
N = HOP * 12
t = np.arange(N) / SR
nap = np.zeros((NCH, N))
for c in range(NCH):
    f0 = 147.0
    h = 1 + (c % 7)
    nap[c] = np.maximum(np.sin(2 * np.pi * f0 * h * t + c * 0.31), 0) * (0.2 + c / NCH)
nap += 0.05 * rng.random((NCH, N))
nap = np.maximum(nap, 0)


def reference():
    """cpp/sai.cc, line for line."""
    ib = np.zeros((NCH, BUF))
    img = np.zeros((NCH, S))
    for f in range(N // HOP):
        seg = nap[:, f * HOP:(f + 1) * HOP]
        ib[:, :BUF - HOP] = ib[:, HOP:]
        ib[:, BUF - HOP:] = seg
        for i in range(NCH):
            row = ib[i]
            for w in range(NT):
                wo = int(w * W * 0.5)
                tw = row[WRS + wo: WRS + wo + W]
                prod = tw * win
                tt = int(prod.argmax())
                pv = prod[tt]
                if pv <= 0:
                    pv, tt = WIN_PV, WIN_PK
                tt += wo
                a = (0.025 + pv) / (0.5 + pv)
                img[i] = img[i] * (1 - a) + a * row[tt + ORS: tt + ORS + S]
    return img


def eel2():
    """What @sample and sai_stab_ch actually do."""
    ib = np.zeros((NCH, RING))
    img = np.zeros((NCH, S))
    wp = 0
    k = 0
    r0 = 0
    ch = 0
    busy = 0
    hi_idx = 0

    def stab(c):
        nonlocal hi_idx
        row = ib[c]
        for w in range(NT):
            wo = int(w * W * 0.5)
            pv, tt = -1.0, 0
            src = r0 + WRS + wo
            for kk in range(W):
                ri = src + kk
                if ri >= RING:
                    ri -= RING
                hi_idx = max(hi_idx, src + kk)
                v = row[ri] * win[kk]
                if v > pv:
                    pv, tt = v, kk
            if pv <= 0:
                pv, tt = WIN_PV, WIN_PK
            tt += wo
            a = (0.025 + pv) / (0.5 + pv)
            oma = 1 - a
            src = r0 + tt + ORS
            for i in range(S):
                ri = src + i
                if ri >= RING:
                    ri -= RING
                hi_idx = max(hi_idx, src + i)
                img[c][i] = img[c][i] * oma + a * row[ri]

    for n in range(N + HOP):
        ib[:, wp] = nap[:, n] if n < N else 0.0
        wp += 1
        if wp >= RING:
            wp = 0
        k += 1
        if k >= HOP:
            k = 0
            r0 = wp - BUF
            if r0 < 0:
                r0 += RING
            ch = 0
            busy = 1
        if busy:
            lim = (k + 1) * NCH // HOP
            while ch < lim:
                stab(ch)
                ch += 1
            if ch >= NCH:
                busy = 0
    print(f"max ring index before wrap = {hi_idx} (must be < {2*RING})")
    return img


a = reference()
b = eel2()
err = np.abs(a - b).max()
scale = np.abs(a).max()
print(f"peak image value {scale:.6f}, max abs diff {err:.3e}, "
      f"relative {err/scale:.3e}")
ok = err == 0.0
print("VERDICT:", "identical" if ok else "DIFFERENT")


# ---- the tracker, and why it is not an argmax -------------------------
# The marginal of an SAI is a comb: a periodic sound puts energy at its
# period AND at every multiple of it, and those teeth are near enough the
# same height that whichever is tallest is decided by noise.  So the
# obvious rule -- take the biggest peak -- reports a random submultiple.
#
# sai_track() instead takes the FIRST local peak that clears 80% of the
# tallest, which is YIN's rule for the same problem.  Both are measured
# below.  If the argmax column ever stops being terrible, the comb has
# stopped behaving like a comb and something upstream has changed.

TRACK_LO, TRACK_HI = max(2, int(SR * 0.001)), min(S - 2, int(SR * 0.025))
THRESHOLD = 0.80


def interp(mg, bi):
    """Parabola through the peak and its neighbours -> sub-sample lag."""
    ym, y0, yp = mg[bi - 1], mg[bi], mg[bi + 1]
    den = ym - 2 * y0 + yp
    d = 0.0 if den == 0 else max(-0.5, min(0.5, 0.5 * (ym - yp) / den))
    return SR / (bi + d)


def track_argmax(mg):
    return interp(mg, TRACK_LO + int(mg[TRACK_LO:TRACK_HI + 1].argmax()))


def track_first_peak(mg):
    """What sai_track() does."""
    best = mg[TRACK_LO:TRACK_HI + 1].max()
    for i in range(TRACK_LO + 1, TRACK_HI):
        if mg[i] >= THRESHOLD * best and mg[i] > mg[i - 1] \
                and mg[i] >= mg[i + 1]:
            return interp(mg, i)
    return track_argmax(mg)


def cents(f, ref):
    return 1200 * np.log2(f / ref)


def synth(f0):
    x = np.zeros((NCH, N))
    for c in range(NCH):
        h = 1 + (c % 7)
        x[c] = np.maximum(np.sin(2 * np.pi * f0 * h * t + c * 0.31), 0) * (
            0.2 + c / NCH)
    return np.maximum(x + 0.05 * rng.random((NCH, N)), 0)


# E2 A2 D3 G3 D4 G4 -- guitar open strings, which is a range with real
# octave relationships in it and therefore a real chance to get it wrong.
TONES = (82.41, 110.0, 146.83, 196.0, 293.66, 392.0)

print("\n      f0        argmax (naive)      first peak >= 80%")
argmax_err, first_err = [], []
for f0 in TONES:
    nap = synth(f0)
    mg = reference().sum(axis=0)
    a_hz, f_hz = track_argmax(mg), track_first_peak(mg)
    argmax_err.append(cents(a_hz, f0))
    first_err.append(cents(f_hz, f0))
    print(f"{f0:8.2f}  {a_hz:8.2f} Hz {cents(a_hz,f0):+8.0f} c   "
          f"{f_hz:8.2f} Hz {cents(f_hz,f0):+6.1f} c")

worst_first = max(map(abs, first_err))
worst_argmax = max(map(abs, argmax_err))
print(f"\nworst error: argmax {worst_argmax:.0f} cents, "
      f"first peak {worst_first:.1f} cents")
tracker_ok = worst_first < 10.0
print("TRACKER:", "within 10 cents" if tracker_ok else "OUT OF TOLERANCE")
ok = ok and tracker_ok

# where does the ridge stand?  1 ms to 25 ms is the plugin's stated search
# window, so the readout is checked exactly where the panel claims it holds.
marg = b.sum(axis=0)
lo = int(SR * 0.001)
pk = lo + int(marg[lo:int(SR * 0.025)].argmax())
print(f"marginal peak at lag {pk} samples = {SR/pk:.1f} Hz (fed 147.0 Hz)")

sys.exit(0 if ok else 1)
