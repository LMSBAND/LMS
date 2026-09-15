#!/usr/bin/env python3
"""Do the notes collapse into the instrument? The factorization, drawn.

Bryan, 2026-09-15: "any instrument can play any note, but no sax sounds
like a piano." So in a PITCH-INVARIANT timbre space, three different
guitar chords (different NOTES, same instrument) should cluster into one
point far from the sax -- while in the RAW pitch-sensitive space they
should scatter, because different notes look different.

Sources: EMAJ / GMAJ / DMIN (guitar, three different chords) + the sax
(MIX1 solo) + the band (MIX1 minus sax). Prints two cosine-similarity
matrices -- raw 84-channel vs pitch-invariant mod-spec -- and a 2-D map.
If the three guitars fuse under mod-spec and split under raw-84, the
factorization is real and visible.

    python3 tools/ear_rig/timbre_space.py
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
OUT = os.path.join(HERE, 'out')
os.makedirs(OUT, exist_ok=True)

SOURCES = [
    ('gtr:Emaj', 'EMAJ.wav', 'guitar'),
    ('gtr:Gmaj', 'GMAJ.wav', 'guitar'),
    ('gtr:Dmin', 'DMIN.wav', 'guitar'),
    ('SAX',      'MIX1SAXSOLO.wav', 'sax'),
    ('band',     'MIX1SAXmute.wav', 'band'),
]


def fingerprints(path):
    prof = frame_profiles(nap_for(path).astype(np.float64))
    en = frame_energy(nap_for(path).astype(np.float64))
    on = en[:len(prof)] >= 0.08 * en.max()
    if not on.any():
        on = np.ones(len(prof), bool)
    u = unit_sum(prof[on])
    raw = u.mean(axis=0)                                    # 84-ch shape
    mod = np.abs(np.fft.rfft(u, axis=1))[:, 1:].mean(axis=0)  # pitch-invariant
    return raw, mod


def cosmat(vecs):
    V = np.stack([v / (np.linalg.norm(v) + 1e-12) for v in vecs])
    return V @ V.T


def show(name, M, labels):
    print(f'\n{name} cosine similarity')
    print('           ' + ''.join(f'{l:>10}' for l in labels))
    for i, l in enumerate(labels):
        print(f'{l:>10} ' + ''.join(f'{M[i, j]:10.3f}' for j in range(len(labels))))


def main():
    labels = [s[0] for s in SOURCES]
    raws, mods = [], []
    for _, fn, _ in SOURCES:
        r, m = fingerprints(os.path.join(CH, fn))
        raws.append(r); mods.append(m)

    Mr = cosmat(raws)
    Mm = cosmat(mods)
    show('RAW 84-channel (pitch-sensitive)', Mr, labels)
    show('PITCH-INVARIANT mod-spec (timbre)', Mm, labels)

    g = [0, 1, 2]
    def within(M, idx):
        vals = [M[i, j] for a, i in enumerate(idx) for j in idx[a+1:]]
        return np.mean(vals)
    def between(M, idx, other):
        return np.mean([M[i, j] for i in idx for j in other])
    others = [3, 4]
    print('\nguitar-to-guitar vs guitar-to-others (higher within, lower between'
          ' = the notes collapsed into the instrument):')
    print(f'  RAW 84:   within-guitar {within(Mr, g):.3f}   '
          f'guitar-vs-others {between(Mr, g, others):.3f}   '
          f'gap {within(Mr, g) - between(Mr, g, others):+.3f}')
    print(f'  mod-spec: within-guitar {within(Mm, g):.3f}   '
          f'guitar-vs-others {between(Mm, g, others):.3f}   '
          f'gap {within(Mm, g) - between(Mm, g, others):+.3f}')

    # 2-D map (classical MDS on 1-cos distance) for each space
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt

        def mds(M):
            D = 1 - M
            n = len(D)
            J = np.eye(n) - np.ones((n, n)) / n
            B = -0.5 * J @ (D ** 2) @ J
            w, V = np.linalg.eigh(B)
            idx = np.argsort(w)[::-1][:2]
            return V[:, idx] * np.sqrt(np.maximum(w[idx], 0))

        colors = {'guitar': '#3a86ff', 'sax': '#e63946', 'band': '#888'}
        fig, axes = plt.subplots(1, 2, figsize=(11, 5))
        for ax, (title, M) in zip(axes, [('raw 84 (pitch-sensitive)', Mr),
                                          ('mod-spec (pitch-invariant)', Mm)]):
            P = mds(M)
            for i, (lab, _, grp) in enumerate(SOURCES):
                ax.scatter(*P[i], c=colors[grp], s=140)
                ax.annotate(lab, P[i], xytext=(6, 4), textcoords='offset points')
            ax.set_title(title); ax.set_xticks([]); ax.set_yticks([])
        fig.suptitle('Do the notes collapse into the instrument?  '
                     'guitar chords (blue) should fuse only on the right')
        fig.tight_layout()
        p = os.path.join(OUT, 'timbre_space.png')
        fig.savefig(p, dpi=120)
        print(f'\nmap -> {p}')
    except Exception as e:
        print(f'(no plot: {e})')


if __name__ == '__main__':
    main()
