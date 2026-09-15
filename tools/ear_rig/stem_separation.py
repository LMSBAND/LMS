#!/usr/bin/env python3
"""Does the FULL 84-channel cochlear shape separate instruments in a mix
better than the plugin's collapsed ~16 coarse numbers?

The experiment behind the stem-supervised master (Bryan, 2026-09-15):
each instrument is learned SOLO as a per-channel NAP template, then we
ask whether a FULL MIX can be decomposed back into its instruments --
and whether the full 84 channels beat a coarse summary at it.

    # real stems + a real mix (time-aligned bounces of the same take):
    python3 tools/ear_rig/stem_separation.py \
        --stems bass.wav drums.wav vox.wav lead.wav --mix master.wav

    # no mix? synthesize one by summing the stems (aligned):
    python3 tools/ear_rig/stem_separation.py --stems a.wav b.wav c.wav

    # quick proof on whatever WAVs you have (they become pseudo-stems):
    python3 tools/ear_rig/stem_separation.py --stems kits/1/01.wav kits/1/04.wav kits/1/08.wav

Method
------
1. Each stem -> NAP [84, T] through the reference CARFAC (cached).
2. A stem is ACTIVE in a frame when its own energy clears a fraction of
   its peak. Its TEMPLATE is the mean unit-sum 84-vector over active
   frames -- the instrument's cochlear shape, level removed.
3. The MIX (given or summed) -> NAP. Each mix frame's 84-vector is
   decomposed by non-negative least squares onto the stem templates;
   the coefficients estimate which instruments are present (the
   residual is "the room" -- find one is find all, in a loop).
4. Ground truth presence per frame = each stem's own activity. We score
   detection (F1) for the FULL-84 templates vs a COARSE-K collapse
   (channels binned down, the resolution the plugin throws away).

If full-84 F1 >> coarse F1, the discriminating signature really does
live in the resolution we've been collapsing away, and learning the
full 84 per object is justified. If not, we learned that cheaply.
"""
import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from make_naps import nap_for            # noqa: E402
from sai_ref import HOP, SR, poles       # noqa: E402

try:
    from scipy.optimize import nnls
    HAVE_NNLS = True
except Exception:
    HAVE_NNLS = False


def frame_energy(nap):
    """Per-frame total activity [n_frames], hop-summed."""
    nch, ns = nap.shape
    nf = ns // HOP
    e = np.empty(nf)
    for f in range(nf):
        e[f] = nap[:, f * HOP:(f + 1) * HOP].clip(min=0).sum()
    return e


def frame_profiles(nap):
    """Per-frame 84-vector [n_frames, 84], hop-mean, clipped >= 0."""
    nch, ns = nap.shape
    nf = ns // HOP
    p = np.empty((nf, nch))
    for f in range(nf):
        p[f] = nap[:, f * HOP:(f + 1) * HOP].clip(min=0).mean(axis=1)
    return p


def unit_sum(v, eps=1e-12):
    """Normalize each row to sum 1 -- a SHAPE, level removed."""
    s = v.sum(axis=-1, keepdims=True)
    return v / np.maximum(s, eps)


def coarsen(profiles, k):
    """Collapse 84 channels to k log-spaced bands -- the resolution the
    plugin's ~16-dim senses throw away. Channels are already ~ERB-log
    spaced (poles), so contiguous grouping is a coarser spectral
    envelope. Returns [n_frames, k]."""
    nch = profiles.shape[1]
    edges = np.linspace(0, nch, k + 1).astype(int)
    out = np.empty((profiles.shape[0], k))
    for b in range(k):
        lo, hi = edges[b], max(edges[b] + 1, edges[b + 1])
        out[:, b] = profiles[:, lo:hi].sum(axis=1)
    return out


def decompose(mix_vecs, templates):
    """Per frame, non-negative least squares of the mix vector onto the
    stem templates. Returns coefficients [n_frames, n_stems]."""
    nf = mix_vecs.shape[0]
    ns = templates.shape[0]
    A = templates.T                      # [dim, n_stems]
    coef = np.zeros((nf, ns))
    if HAVE_NNLS:
        for f in range(nf):
            coef[f], _ = nnls(A, mix_vecs[f])
    else:
        # fallback: non-negative cosine similarity, no cross-talk removal
        Tn = unit_sum(templates)
        Mn = unit_sum(mix_vecs)
        coef = np.clip(Mn @ Tn.T, 0, None)
    return coef


def f1_at_best_threshold(score, truth):
    """Best-F1 over thresholds for one instrument's presence score."""
    if truth.sum() == 0 or truth.sum() == len(truth):
        return float('nan'), float('nan')
    s = score / (score.max() + 1e-12)
    best_f1, best_t = 0.0, 0.5
    for t in np.linspace(0.02, 0.98, 49):
        pred = s >= t
        tp = np.logical_and(pred, truth).sum()
        fp = np.logical_and(pred, ~truth).sum()
        fn = np.logical_and(~pred, truth).sum()
        f1 = 2 * tp / (2 * tp + fp + fn + 1e-12)
        if f1 > best_f1:
            best_f1, best_t = f1, t
    return best_f1, best_t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--stems', nargs='+', required=True)
    ap.add_argument('--mix', default=None,
                    help='mix WAV; if omitted, stems are summed (aligned)')
    ap.add_argument('--active', type=float, default=0.08,
                    help='stem active when energy >= this fraction of its peak')
    ap.add_argument('--coarse', type=int, default=12,
                    help='K bands for the coarse (collapsed) comparison')
    args = ap.parse_args()

    names = [os.path.splitext(os.path.basename(s))[0] for s in args.stems]
    print(f'CARFAC over {len(args.stems)} stems '
          f'({"nnls" if HAVE_NNLS else "cosine fallback -- pip install scipy"})...')

    stem_naps = [nap_for(s).astype(np.float64) for s in args.stems]
    nf = min(n.shape[1] // HOP for n in stem_naps)
    nch = stem_naps[0].shape[0]

    # per-stem per-frame profiles + energy + ground-truth activity
    profs = [frame_profiles(n)[:nf] for n in stem_naps]
    energy = [frame_energy(n)[:nf] for n in stem_naps]
    active = [e >= args.active * e.max() for e in energy]

    # templates: mean unit-sum shape over the stem's active frames
    templates = np.stack([
        unit_sum(profs[i][active[i]]).mean(axis=0) if active[i].any()
        else np.ones(nch) / nch
        for i in range(len(profs))
    ])

    # the mix
    if args.mix:
        mix_nap = nap_for(args.mix).astype(np.float64)
        mix_prof = frame_profiles(mix_nap)[:nf]
    else:
        # synthesize: sum the stem NAPs (energy adds ~linearly pre-AGC;
        # this is an approximation, real bounce is better -- pass --mix)
        mix_prof = sum(profs)
        print('  (no --mix: summed stem profiles as a synthetic mix)')

    mix_vec = unit_sum(mix_prof)

    # ground-truth presence per frame
    truth = np.stack(active)             # [n_stems, n_frames]
    overlap = truth.sum(axis=0)
    print(f'{nf} frames, {nch} channels. mean simultaneous stems: '
          f'{overlap.mean():.2f} (max {overlap.max()})\n')

    # --- FULL 84 vs COARSE-K, both by NNLS decomposition ---
    results = {}
    for tag, T, M in (
        (f'FULL-{nch}', unit_sum(templates), mix_vec),
        (f'coarse-{args.coarse}',
         unit_sum(coarsen(templates, args.coarse)),
         unit_sum(coarsen(mix_prof, args.coarse))),
    ):
        coef = decompose(M, T)
        f1s = []
        for i in range(len(names)):
            f1, thr = f1_at_best_threshold(coef[:, i], truth[i])
            f1s.append(f1)
        results[tag] = np.array(f1s)

    # --- report ---
    hdr = f'{"instrument":16}' + ''.join(f'{t:>14}' for t in results)
    print(hdr)
    print('-' * len(hdr))
    for i, nm in enumerate(names):
        row = f'{nm:16}'
        for t in results:
            v = results[t][i]
            row += f'{v:14.3f}' if v == v else f'{"n/a":>14}'
        print(row)
    print('-' * len(hdr))
    means = {t: np.nanmean(results[t]) for t in results}
    row = f'{"MEAN F1":16}' + ''.join(f'{means[t]:14.3f}' for t in results)
    print(row)

    full_key = f'FULL-{nch}'
    coarse_key = f'coarse-{args.coarse}'
    lift = means[full_key] - means[coarse_key]
    print(f'\nfull-84 lift over coarse-{args.coarse}: {lift:+.3f} F1')
    print('VERDICT:', 'the resolution matters -- learn the full 84'
          if lift > 0.05 else
          'coarse is nearly as good -- the collapse was not the problem'
          if lift > -0.05 else 'coarse WINS -- full 84 overfits here')

    # --- the buried-signature survival: how much of each solo template
    #     survives in the mix where the stem is active (excitation-pattern
    #     erosion, measured per instrument) ---
    print('\nsignature survival (cosine of solo template to mix shape '
          'while the stem is active; 1.0 = untouched, low = masked):')
    for i, nm in enumerate(names):
        if not active[i].any():
            continue
        mv = mix_vec[active[i]]
        t = unit_sum(templates[i:i + 1])[0]
        cos = (mv @ t) / (np.linalg.norm(mv, axis=1) * np.linalg.norm(t) + 1e-12)
        print(f'  {nm:16} {cos.mean():.3f}  (over {active[i].sum()} active frames)')

    # save templates for reuse / plotting
    outp = os.path.join(HERE, 'cache', 'stem_templates.npz')
    np.savez(outp, templates=templates, names=names,
             poles=poles[:nch] if len(poles) >= nch else poles)
    print(f'\ntemplates -> {outp}')


if __name__ == '__main__':
    main()
