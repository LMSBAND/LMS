#!/usr/bin/env python3
"""The clean same-family test: trumpet vs tenor vs bari, peeled from one
mix. No guitar, no density confound -- three single-note horns (two of
them saxophones), and each one toggled out of an otherwise-identical mix.

Files (~/Desktop/chords/NEWTEST): TRUMPETALONE, TENOR ALONE, BARRYALONE,
WHOLE BAND, SANSTRUMPET, SANSTENORSAX, SANSBARISAX.

Test 1 -- TRACEABLE + SPECIFIC. Learn each horn's timbre from its ALONE
stem. Basis = the three horn templates. margin[read][removed] = that
horn's coefficient in the WHOLE band minus in the mix-with-`removed`-
gone, over frames where `removed` plays. Diagonal (remove X, watch X's
coef) = is X traceable in the master. Off-diagonal (remove Y, watch X) =
specificity; should be ~0 (X is still there). Run raw-84 (high-res) vs
mod-spec (pitch-invariant).

Test 2 -- CROSS-SONG. This song's tenor template vs a DIFFERENT song's
full mix (MIX1) and vs a guitar chord (no horn). Does the horn fingerprint
generalize / stay honest off this song?

Writes report + a plot of the three 84-channel horn fingerprints.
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

ND = os.path.expanduser('~/Desktop/chords/NEWTEST')
CH = os.path.expanduser('~/Desktop/chords')
OUT = os.path.join(HERE, 'out')
os.makedirs(OUT, exist_ok=True)

HORNS = ['trumpet', 'tenor', 'bari']
ALONE = {'trumpet': 'TRUMPETALONE.wav', 'tenor': 'TENOR ALONE.wav',
         'bari': 'BARRYALONE.wav'}
SANS = {'trumpet': 'SANSTRUMPET.wav', 'tenor': 'SANSTENORSAX.wav',
        'bari': 'SANSBARISAX.wav'}
WHOLE = 'WHOLE BAND.wav'

R = []
def say(s=''):
    print(s); R.append(s)


def prof(path):
    return frame_profiles(nap_for(path).astype(np.float64))


def en(path):
    return frame_energy(nap_for(path).astype(np.float64))


def feat(p, mode):
    if mode == 'mod':
        return np.abs(np.fft.rfft(unit_sum(p), axis=1))[:, 1:]
    return unit_sum(p)


def main():
    whole = prof(os.path.join(ND, WHOLE))
    alone = {h: prof(os.path.join(ND, ALONE[h])) for h in HORNS}
    aen = {h: en(os.path.join(ND, ALONE[h])) for h in HORNS}
    sans = {h: prof(os.path.join(ND, SANS[h])) for h in HORNS}

    nf = min([len(whole)] + [len(alone[h]) for h in HORNS]
             + [len(sans[h]) for h in HORNS])
    whole = whole[:nf]
    for h in HORNS:
        alone[h] = alone[h][:nf]; sans[h] = sans[h][:nf]; aen[h] = aen[h][:nf]
    active = {h: aen[h] >= 0.08 * aen[h].max() for h in HORNS}

    say('# Horns: trumpet vs tenor vs bari, peeled from one mix\n')
    say(f'{nf} frames. active frames -- '
        + ', '.join(f'{h} {active[h].sum()}' for h in HORNS) + '\n')

    # THE DIFFERENCE METHOD: whole - sans_H IS horn H's own contribution to
    # the mix cochleagram. Does it look like H's isolated fingerprint, and
    # NOT the others? Diagonal high + off-diagonal low = traceable AND
    # specific in the master, even buried. (raw 84-channel.)
    tmpl = {h: unit_sum(alone[h][active[h]]).mean(axis=0) for h in HORNS}
    say('## DIFFERENCE METHOD -- cos( whole - sans[removed] , template[read] )')
    say('read \\ removed' + ''.join(f'{h:>10}' for h in HORNS)
        + '     (diag = it IS that horn; off-diag lower = specific)')
    diffs = {}
    for r in HORNS:
        d = np.clip(whole - sans[r], 0, None)[active[r]]
        diffs[r] = unit_sum(d).mean(axis=0)
    for k in HORNS:
        row = f'read {k:9}'
        for r in HORNS:
            c = (diffs[r] @ tmpl[k]) / (np.linalg.norm(diffs[r])
                                        * np.linalg.norm(tmpl[k]) + 1e-12)
            row += f'{c:10.3f}'
        say(row)
    match = np.mean([ (diffs[h] @ tmpl[h]) / (np.linalg.norm(diffs[h])
                     * np.linalg.norm(tmpl[h]) + 1e-12) for h in HORNS])
    say(f'  (diagonal mean = {match:.3f} -- how much each horn looks like '
        f'itself in the master)\n')

    # per-horn 2-element basis [that horn, the mix WITHOUT it] -- the exact
    # clean setup that gave the sax +0.5. Avoids 3 collinear sax templates.
    for mode, mname in (('raw', 'raw 84-channel (high-res)'),
                        ('mod', 'pitch-invariant mod-spec')):
        say(f'## {mname} -- margin[read horn][removed horn]')
        say('remove ->   ' + ''.join(f'{h:>10}' for h in HORNS)
            + '     (diagonal = traceable; off-diag should be ~0)')
        diagv = []
        for ki, k in enumerate(HORNS):
            # basis: horn k's own timbre + the mix without k (its "rest")
            hk = feat(alone[k][active[k]], mode).mean(axis=0)
            restk = feat(sans[k], mode).mean(axis=0)
            T = unit_sum(np.stack([hk, restk]))
            cw = decompose(feat(whole, mode), T)[:, 0]
            row = f'read {k:7} '
            for ri, r in enumerate(HORNS):
                cs = decompose(feat(sans[r], mode), T)[:, 0]
                m = cw[active[r]].mean() - cs[active[r]].mean()
                row += f'{m:10.3f}'
                if ki == ri:
                    diagv.append(m)
            say(row)
        say(f'  (diagonal mean = {np.mean(diagv):.3f})\n')

    # === Test 2: cross-song, MIXES ONLY ===
    # this song's tenor fingerprint, matched (cosine) against the in-context
    # tenor contribution of ANOTHER song (MIX1: SAXSOLO=that tenor alone,
    # SAXmute=that song minus its tenor, so SAXSOLO's shape is that tenor).
    say('## Cross-song, MIXES ONLY -- does this tenor print match another '
        'song, and stay low where that song has no tenor?')
    te_t = tmpl['tenor']                                   # this song's tenor print
    try:
        m1_solo = unit_sum(prof(os.path.join(CH, 'MIX1SAXSOLO.wav'))).mean(axis=0)
        m1_mute = unit_sum(prof(os.path.join(CH, 'MIX1SAXmute.wav'))).mean(axis=0)
        def cos(a, b):
            return (a @ b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12)
        say(f'  this-song tenor print vs: MIX1 tenor-alone {cos(te_t, m1_solo):.3f}'
            f'   MIX1-minus-tenor(other horns) {cos(te_t, m1_mute):.3f}')
        say('  (higher on the other song\'s TENOR than on that song with the '
            'tenor removed = the tenor fingerprint transfers across songs)')
    except Exception as e:
        say(f'  (cross-song skipped: {e})')

    # === plot the three fingerprints ===
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        f = poles[:whole.shape[1]]
        fig, ax = plt.subplots(figsize=(10, 4))
        for h in HORNS:
            ax.plot(f, unit_sum(alone[h][active[h]]).mean(axis=0), label=h, lw=1.8)
        ax.set_xscale('log'); ax.set_xlabel('channel CF (Hz)')
        ax.set_ylabel('normalized activity')
        ax.set_title('84-channel fingerprints: trumpet vs tenor vs bari '
                     '(two of these are saxophones)')
        ax.legend(); fig.tight_layout()
        p = os.path.join(OUT, 'horn_fingerprints.png'); fig.savefig(p, dpi=120)
        say(f'\nfingerprint plot -> {p}')
    except Exception as e:
        say(f'(no plot: {e})')

    with open(os.path.join(OUT, 'horns_report.md'), 'w') as fh:
        fh.write('\n'.join(R) + '\n')


if __name__ == '__main__':
    main()
