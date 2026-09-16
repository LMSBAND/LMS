#!/usr/bin/env python3
"""Two clean tests on ONE real horn (the tenor), no guitar, no confound.

1. NOTE-INVARIANCE. Split the tenor's own frames by the pitch IT is
   playing. The RAW 84-channel shape should shift (the harmonic comb
   moves with the note); the pitch-invariant timbre feature (mod-spec)
   should stay put. That's "timbre is pitch-indifferent" proven on a
   single instrument across its own range.

2. LEARNING CURVE. How much tenor does it need to hear before its
   fingerprint locks? Train on the first T seconds, measure how close
   that is to the full-take fingerprint. The "minutes not years" number.

    python3 tools/ear_rig/note_curve.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from make_naps import nap_for                              # noqa: E402
from lms_measure import wav_read                           # noqa: E402
from sai_ref import poles, SR, HOP                         # noqa: E402
from stem_separation import frame_profiles, frame_energy, unit_sum        # noqa: E402

import matplotlib                                          # noqa: E402
matplotlib.use('Agg')
import matplotlib.pyplot as plt                            # noqa: E402

ND = os.path.expanduser('~/Desktop/chords/NEWTEST')
OUT = os.path.join(HERE, 'out')
TENOR = os.path.join(ND, 'TENOR ALONE.wav')


def modspec(p):
    return np.abs(np.fft.rfft(unit_sum(p), axis=1))[:, 1:]


def f0_per_frame(mono, nframes):
    """Cheap autocorrelation pitch per hop -> f0 (Hz) or 0."""
    lo, hi = int(SR / 800), int(SR / 80)          # 80..800 Hz
    W = 1024
    f0 = np.zeros(nframes)
    for f in range(nframes):
        s = f * HOP
        w = mono[s:s + W]
        if len(w) < W:
            break
        w = w - w.mean()
        ac = np.correlate(w, w, 'full')[W - 1:]
        if ac[0] <= 0:
            continue
        seg = ac[lo:hi]
        if len(seg) == 0:
            continue
        k = lo + int(np.argmax(seg))
        if ac[k] > 0.3 * ac[0]:
            f0[f] = SR / k
    return f0


def main():
    prof = frame_profiles(nap_for(TENOR).astype(np.float64))
    en = frame_energy(nap_for(TENOR).astype(np.float64))[:len(prof)]
    x, sr = wav_read(TENOR)
    mono = x.mean(axis=1) if x.ndim == 2 else x
    nf = min(len(prof), len(mono) // HOP)
    prof, en = prof[:nf], en[:nf]
    f0 = f0_per_frame(mono, nf)
    active = (en >= 0.08 * en.max()) & (f0 > 0)
    semis = np.where(f0 > 0, 69 + 12 * np.log2(np.maximum(f0, 1) / 440), 0)

    # ---- 1. note-invariance: bin by pitch, compare features ----
    sm = semis[active]
    lo, hi = np.percentile(sm, 5), np.percentile(sm, 95)
    edges = np.linspace(lo, hi, 5)                 # 4 pitch bins across its range
    bins = []
    for b in range(4):
        m = active & (semis >= edges[b]) & (semis < edges[b + 1])
        if m.sum() > 20:
            bins.append((f'{edges[b]:.0f}-{edges[b+1]:.0f} st', prof[m]))
    raw_fp = [unit_sum(p).mean(axis=0) for _, p in bins]
    mod_fp = [unit_sum(modspec(p)).mean(axis=0) for _, p in bins]

    def crossmean(fps):
        c = [float((a @ b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
             for i, a in enumerate(fps) for b in fps[i + 1:]]
        return np.mean(c)

    print('NOTE-INVARIANCE on the tenor (across the notes it plays):')
    print(f'  pitch bins: {[b[0] for b in bins]}')
    print(f'  raw 84-channel cross-bin similarity : {crossmean(raw_fp):.3f}'
          '  (drops -> the comb moves with the note)')
    print(f'  pitch-invariant mod-spec cross-bin  : {crossmean(mod_fp):.3f}'
          '  (stays high -> timbre survives the note)')

    # ---- 2. learning curve ----
    on_all = en >= 0.08 * en.max()
    full = unit_sum(modspec(prof[on_all])).mean(axis=0)
    Ts = [0.25, 0.5, 1, 2, 4, 8, 16]
    conv = []
    for T in Ts:
        k = int(T * SR / HOP)
        m = on_all.copy(); m[k:] = False
        if m.sum() < 5:
            conv.append(np.nan); continue
        t = unit_sum(modspec(prof[m])).mean(axis=0)
        conv.append(float((t @ full) / (np.linalg.norm(t) * np.linalg.norm(full) + 1e-12)))
    print('\nLEARNING CURVE (fingerprint vs full-take, mod-spec):')
    for T, c in zip(Ts, conv):
        print(f'  {T:5.2f}s  {c:.3f}' if c == c else f'  {T:5.2f}s  n/a')
    locked = next((T for T, c in zip(Ts, conv) if c == c and c >= 0.98), None)
    print(f'  locks (>=0.98) by ~{locked}s' if locked else '  never hit 0.98')

    # ---- plots ----
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 4.6))
    f = poles[:prof.shape[1]]
    for (lab, _), fp in zip(bins, raw_fp):
        a1.plot(f, fp, label=lab, lw=1.4)
    a1.set_xscale('log'); a1.set_title('RAW 84-channel by note\n(comb shifts = pitch-sensitive)')
    a1.set_xlabel('CF (Hz)'); a1.legend(fontsize=8)
    for (lab, _), fp in zip(bins, mod_fp):
        a2.plot(fp, label=lab, lw=1.4)
    a2.set_title('Pitch-invariant timbre by note\n(lies on top of itself = note-invariant)')
    a2.set_xlabel('spectral-modulation bin'); a2.legend(fontsize=8)
    fig.suptitle('Note-invariance on ONE tenor: the notes move, the instrument doesn\'t')
    fig.tight_layout()
    p1 = os.path.join(OUT, 'g6_note_invariance.png'); fig.savefig(p1, dpi=115)

    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    xs = [T for T, c in zip(Ts, conv) if c == c]
    ys = [c for c in conv if c == c]
    ax.semilogx(xs, ys, 'o-', color='#2a9d8f', lw=2)
    ax.axhline(0.98, ls='--', color='#888', label='0.98 locked')
    ax.set_xlabel('seconds of tenor heard'); ax.set_ylabel('fingerprint vs full-take')
    ax.set_title('Learning curve: how fast the tenor fingerprint locks in')
    ax.legend(); ax.grid(alpha=0.3, which='both')
    fig.tight_layout()
    p2 = os.path.join(OUT, 'g7_learning_curve.png'); fig.savefig(p2, dpi=115)
    print('\nwrote', p1, 'and', p2)


if __name__ == '__main__':
    main()
