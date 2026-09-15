#!/usr/bin/env python3
"""The LOSS matrix: when an instrument is NOT there, what shape is the hole?

Bryan: "do the correlation matrix, but compare the loss when it's not
there." The loss = whole - sans_X = exactly what vanished when horn X
was muted. Two heatmaps:

  LEFT  -- loss[removed] vs fingerprint[Y]: does the hole look like the
           instrument that left, and not the others? (diagonal bright)
  RIGHT -- loss[i] vs loss[j]: are the three holes distinct from each
           other? (off-diagonal dim = each absence is its own thing)

    python3 tools/ear_rig/loss_matrix.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from make_naps import nap_for                              # noqa: E402
from stem_separation import frame_profiles, frame_energy, unit_sum        # noqa: E402

import matplotlib                                          # noqa: E402
matplotlib.use('Agg')
import matplotlib.pyplot as plt                            # noqa: E402

ND = os.path.expanduser('~/Desktop/chords/NEWTEST')
OUT = os.path.join(HERE, 'out')
HORNS = ['trumpet', 'tenor', 'bari']
ALONE = {'trumpet': 'TRUMPETALONE.wav', 'tenor': 'TENOR ALONE.wav', 'bari': 'BARRYALONE.wav'}
SANS = {'trumpet': 'SANSTRUMPET.wav', 'tenor': 'SANSTENORSAX.wav', 'bari': 'SANSBARISAX.wav'}


def P(p):
    return frame_profiles(nap_for(os.path.join(ND, p)).astype(np.float64))


def Ea(p):
    return frame_energy(nap_for(os.path.join(ND, p)).astype(np.float64))


def cos(a, b):
    return (a @ b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12)


def heat(ax, M, rlab, clab, title):
    off = M[~np.eye(len(M), dtype=bool)] if M.shape[0] == M.shape[1] else M.flatten()
    im = ax.imshow(M, cmap='magma', vmin=max(0, off.min() - 0.03), vmax=1.0)
    ax.set_xticks(range(len(clab))); ax.set_xticklabels(clab, rotation=30, ha='right')
    ax.set_yticks(range(len(rlab))); ax.set_yticklabels(rlab)
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            ax.text(j, i, f'{M[i,j]:.2f}', ha='center', va='center',
                    color='white' if M[i, j] < 0.85 else 'black', fontsize=10)
    ax.set_title(title, fontsize=11)
    return im


def main():
    whole = P('WHOLE BAND.wav')
    alone = {h: P(ALONE[h]) for h in HORNS}
    aen = {h: Ea(ALONE[h]) for h in HORNS}
    sans = {h: P(SANS[h]) for h in HORNS}
    nf = min([len(whole)] + [len(alone[h]) for h in HORNS] + [len(sans[h]) for h in HORNS])
    whole = whole[:nf]
    active = {h: aen[h][:nf] >= 0.08 * aen[h].max() for h in HORNS}

    fp = {h: unit_sum(alone[h][:nf][active[h]]).mean(axis=0) for h in HORNS}
    loss = {h: unit_sum(np.clip(whole - sans[h][:nf], 0, None)[active[h]]).mean(axis=0)
            for h in HORNS}

    # LEFT: loss vs fingerprint
    A = np.array([[cos(loss[r], fp[c]) for c in HORNS] for r in HORNS])
    # RIGHT: loss vs loss
    B = np.array([[cos(loss[i], loss[j]) for j in HORNS] for i in HORNS])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13, 5.6))
    im1 = heat(ax1, A, [f'remove {h}' for h in HORNS], HORNS,
               'The hole vs the instrument\n(does the loss look like who left?)')
    ax1.set_ylabel('what was removed'); ax1.set_xlabel('looks like...')
    fig.colorbar(im1, ax=ax1, fraction=0.046)
    im2 = heat(ax2, B, [f'loss·{h}' for h in HORNS], [f'loss·{h}' for h in HORNS],
               'Hole vs hole\n(is each absence its own shape?)')
    fig.colorbar(im2, ax=ax2, fraction=0.046)
    fig.suptitle('LOSS matrices -- what vanishes when a horn is NOT there',
                 fontsize=13)
    fig.tight_layout()
    p = os.path.join(OUT, 'g5_loss_matrix.png'); fig.savefig(p, dpi=115)

    print('diagonal (hole matches who left):',
          {h: round(A[i, i], 3) for i, h in enumerate(HORNS)})
    print('worst off-diagonal (hole looks like someone else):',
          round(A[~np.eye(3, dtype=bool)].max(), 3))
    print('hole-vs-hole off-diagonal (should be lower = distinct absences):',
          round(B[~np.eye(3, dtype=bool)].max(), 3))
    print('wrote', p)


if __name__ == '__main__':
    main()
