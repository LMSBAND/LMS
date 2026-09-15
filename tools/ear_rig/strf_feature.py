#!/usr/bin/env python3
"""The 2-D STRF timbre feature: pitch-invariant AND detail-preserving.

The 1-D |FFT|-across-channels mod-spec fused the guitar notes (good) but
over-blurred instruments (bad). The fix the research points to
(Chi/Ru/Shamma 2005): the 2-D MODULATION spectrum of the cochleagram --
scale (cycles/octave, across channels) x rate (Hz, across time). A pitch
shift slides the pattern along the channel axis = a phase term, so the
magnitude is pitch-invariant; but the full 2-D pattern keeps the
spectral-envelope + temporal detail that tells instruments apart.

    python3 tools/ear_rig/strf_feature.py

Reports, for RAW-84 vs 1-D mod-spec vs 2-D STRF, the timbre-clustering
gap (three guitar chords should fuse; sax/band stay far) -- the honest
score for each feature.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from make_naps import nap_for                              # noqa: E402
from stem_separation import frame_profiles, frame_energy, unit_sum        # noqa: E402

CH = os.path.expanduser('~/Desktop/chords')

SOURCES = [
    ('gtr:Emaj', 'EMAJ.wav', 'guitar'),
    ('gtr:Gmaj', 'GMAJ.wav', 'guitar'),
    ('gtr:Dmin', 'DMIN.wav', 'guitar'),
    ('SAX',      'MIX1SAXSOLO.wav', 'sax'),
    ('band',     'MIX1SAXmute.wav', 'band'),
]

WIN = 48        # time frames per STRF window (~0.55 s at hop 512 / 44.1k)
HOP_W = 24      # window hop
NS = 12         # scale bins kept (cyc/channel-ish)
NR = 12         # rate bins kept (Hz-ish)


def active_cochleagram(path):
    prof = frame_profiles(nap_for(path).astype(np.float64))
    en = frame_energy(nap_for(path).astype(np.float64))
    on = en[:len(prof)] >= 0.08 * en.max()
    if not on.any():
        on = np.ones(len(prof), bool)
    return prof, on


def feat_raw(prof, on):
    return unit_sum(prof[on]).mean(axis=0)


def feat_mod1(prof, on):
    return np.abs(np.fft.rfft(unit_sum(prof[on]), axis=1))[:, 1:].mean(axis=0)


def feat_strf(prof, on):
    """2-D modulation magnitude over sliding time windows of the log
    cochleagram; averaged. Low-freq quadrant kept (the informative
    scales/rates), DC-in-scale dropped (pitch/level)."""
    x = np.log1p(prof)                    # compress; envelope emphasis
    x = x - x.mean(axis=1, keepdims=True)  # per-frame remove mean (level)
    T = len(x)
    acc, cnt = None, 0
    for s in range(0, max(1, T - WIN + 1), HOP_W):
        w = x[s:s + WIN]
        if len(w) < WIN or not on[s:s + WIN].any():
            continue
        F = np.abs(np.fft.rfft2(w))        # [rate, scale] magnitude
        F = F[:NR, :NS]
        F[0, 0] = 0                        # kill DC
        acc = F if acc is None else acc + F
        cnt += 1
    if cnt == 0:
        F = np.abs(np.fft.rfft2(x[:WIN] if T >= WIN else
                                np.pad(x, ((0, WIN - T), (0, 0)))))[:NR, :NS]
        return F.flatten()
    return (acc / cnt).flatten()


def cosmat(vecs):
    V = np.stack([v / (np.linalg.norm(v) + 1e-12) for v in vecs])
    return V @ V.T


def gap(M):
    g = [0, 1, 2]
    others = [3, 4]
    within = np.mean([M[i, j] for a, i in enumerate(g) for j in g[a+1:]])
    between = np.mean([M[i, j] for i in g for j in others])
    return within, between, within - between


def main():
    data = [active_cochleagram(os.path.join(CH, fn)) for _, fn, _ in SOURCES]
    labels = [s[0] for s in SOURCES]

    print(f'{"feature":16}{"within-gtr":>12}{"gtr-vs-others":>15}{"GAP":>9}'
          f'{"guitars fused?":>16}')
    print('-' * 68)
    for name, fn in (('raw 84', feat_raw),
                     ('1-D mod-spec', feat_mod1),
                     ('2-D STRF', feat_strf)):
        vecs = [fn(p, o) for p, o in data]
        M = cosmat(vecs)
        w, b, g = gap(M)
        fused = 'yes' if w > 0.95 else 'partly' if w > 0.9 else 'no'
        print(f'{name:16}{w:12.3f}{b:15.3f}{g:+9.3f}{fused:>16}')

    print('\nGAP = within-guitar minus guitar-vs-others. Higher is better:'
          ' the notes collapse into ONE instrument while instruments stay'
          ' apart. Raw keeps the gap but scatters the notes; 1-D fuses the'
          ' notes but kills the gap; the 2-D STRF should do BOTH.')
    print('dims: raw 84 =', len(feat_raw(*data[0])),
          '| 1-D =', len(feat_mod1(*data[0])),
          '| 2-D STRF =', len(feat_strf(*data[0])))


if __name__ == '__main__':
    main()
