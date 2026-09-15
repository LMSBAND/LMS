#!/usr/bin/env python3
"""More tests, more graphs -- real horns, mixes only, no guitar.

    python3 tools/ear_rig/horn_graphs.py

1. cochleagrams of the three isolated horns (84 channels x time).
2. cross-source timbre heatmap: this song's trumpet/tenor/bari + the
   OTHER song's tenors -- do all the tenors cluster across songs?
3. detectability vs burial: attenuate the tenor in the mix, watch its
   timbre stop being recoverable (the sensitivity floor).
4. with vs without the top-down prior (blind decomposition vs
   attention-guided difference) -- the "brains need a guess" bar.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from make_naps import nap_for                              # noqa: E402
from sai_ref import poles                                  # noqa: E402
from stem_separation import (frame_profiles, frame_energy, unit_sum,      # noqa: E402
                             decompose)

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt                            # noqa: E402

ND = os.path.expanduser('~/Desktop/chords/NEWTEST')
CH = os.path.expanduser('~/Desktop/chords')
OUT = os.path.join(HERE, 'out')
os.makedirs(OUT, exist_ok=True)


def P(path):
    return frame_profiles(nap_for(path).astype(np.float64))


def E(path):
    return frame_energy(nap_for(path).astype(np.float64))


def cos(a, b):
    return (a @ b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12)


def main():
    tr = P(os.path.join(ND, 'TRUMPETALONE.wav'))
    te = P(os.path.join(ND, 'TENOR ALONE.wav'))
    ba = P(os.path.join(ND, 'BARRYALONE.wav'))
    whole = P(os.path.join(ND, 'WHOLE BAND.wav'))
    sans_te = P(os.path.join(ND, 'SANSTENORSAX.wav'))
    te_e = E(os.path.join(ND, 'TENOR ALONE.wav'))
    f = poles[:tr.shape[1]]

    # ---- 1. cochleagrams ----
    fig, axes = plt.subplots(3, 1, figsize=(11, 8), sharex=True)
    for ax, (nm, p) in zip(axes, [('trumpet', tr), ('tenor', te), ('bari', ba)]):
        seg = np.log1p(p[:800].T)                          # [ch, time]
        ax.imshow(seg, aspect='auto', origin='lower', cmap='magma',
                  extent=[0, seg.shape[1], 0, seg.shape[0]])
        ax.set_ylabel(f'{nm}\nchannel')
    axes[-1].set_xlabel('time (frames)')
    fig.suptitle('Cochleagrams: the shape of the 84 over time '
                 '(trumpet bright/high, bari low, tenor between)')
    fig.tight_layout()
    p1 = os.path.join(OUT, 'g1_cochleagrams.png'); fig.savefig(p1, dpi=110)

    # ---- 2. cross-source timbre heatmap ----
    def fp(p, e):
        on = e[:len(p)] >= 0.08 * e.max()
        return unit_sum(p[on] if on.any() else p).mean(axis=0)
    srcs = [
        ('trumpet', tr, E(os.path.join(ND, 'TRUMPETALONE.wav'))),
        ('tenor', te, te_e),
        ('bari', ba, E(os.path.join(ND, 'BARRYALONE.wav'))),
    ]
    for n in (1, 2, 3):
        pth = os.path.join(CH, f'MIX{n}SAXSOLO.wav')
        if os.path.exists(pth):
            srcs.append((f'tenor·mix{n}', P(pth), E(pth)))
    labels = [s[0] for s in srcs]
    prints = [fp(s[1], s[2]) for s in srcs]
    M = np.array([[cos(a, b) for b in prints] for a in prints])
    fig, ax = plt.subplots(figsize=(7.5, 6.5))
    im = ax.imshow(M, cmap='viridis', vmin=M[~np.eye(len(M), dtype=bool)].min())
    ax.set_xticks(range(len(labels))); ax.set_xticklabels(labels, rotation=45, ha='right')
    ax.set_yticks(range(len(labels))); ax.set_yticklabels(labels)
    for i in range(len(labels)):
        for j in range(len(labels)):
            ax.text(j, i, f'{M[i,j]:.2f}', ha='center', va='center',
                    color='white' if M[i, j] < 0.9 else 'black', fontsize=8)
    fig.colorbar(im, label='timbre cosine similarity')
    ax.set_title('Timbre similarity: do all the tenors cluster across songs?')
    fig.tight_layout()
    p2 = os.path.join(OUT, 'g2_timbre_heatmap.png'); fig.savefig(p2, dpi=110)

    # ---- 3. detectability vs burial ----
    on = te_e[:min(len(whole), len(sans_te))] >= 0.08 * te_e.max()
    n = min(len(whole), len(sans_te), len(on))
    whole_, sans_ = whole[:n], sans_te[:n]
    on = on[:n]
    contrib = whole_ - sans_                                # the tenor in-context
    te_tmpl = fp(te, te_e)
    alphas = np.array([1.0, 0.7, 0.5, 0.35, 0.25, 0.15, 0.1, 0.05, 0.0])
    match = []
    for a in alphas:
        mix_a = np.clip(sans_ + a * contrib, 0, None)
        d = np.clip(mix_a - sans_, 0, None)[on]            # what the prior recovers
        prof_d = unit_sum(d).mean(axis=0)
        match.append(cos(prof_d, te_tmpl) if a > 0 else 0.0)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    db = [(-100 if a == 0 else 20 * np.log10(a)) for a in alphas]
    ax.plot(db[:-1], match[:-1], 'o-', color='#e63946', lw=2)
    ax.set_xlabel('tenor level in the mix (dB, 0 = as recorded)')
    ax.set_ylabel('timbre recovered (cosine to tenor print)')
    ax.set_title('Detectability vs burial: how quiet before the tenor\'s '
                 'timbre is lost (with the prior)')
    ax.grid(alpha=0.3)
    fig.tight_layout()
    p3 = os.path.join(OUT, 'g3_burial.png'); fig.savefig(p3, dpi=110)

    # ---- 4. with vs without prior ----
    # blind: NNLS of the WHOLE mix onto [tenor, sans-tenor], margin whole vs sans
    Tb = unit_sum(np.stack([te_tmpl, fp(sans_te, te_e)]))
    blind = (decompose(unit_sum(whole_), Tb)[on, 0].mean()
             - decompose(unit_sum(sans_), Tb)[on, 0].mean())
    prior = match[0]                                       # difference method, full level
    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.bar(['blind\n(no prior)', 'attention\n(with prior)'], [blind, prior],
           color=['#888', '#2a9d8f'])
    for i, v in enumerate([blind, prior]):
        ax.text(i, v + 0.02, f'{v:.2f}', ha='center', fontsize=12)
    ax.set_ylabel('tenor recovered')
    ax.set_title('Why brains need a guess: buried tenor,\nblind vs attention-guided')
    ax.set_ylim(0, 1.05)
    fig.tight_layout()
    p4 = os.path.join(OUT, 'g4_prior.png'); fig.savefig(p4, dpi=110)

    print('wrote:', p1, p2, p3, p4, sep='\n  ')
    print(f'\nblind margin {blind:.3f}  vs  attention-guided {prior:.3f}')
    print('tenor clusters with the other-song tenors:',
          {labels[j]: round(M[1, j], 2) for j in range(len(labels)) if j != 1})


if __name__ == '__main__':
    main()
