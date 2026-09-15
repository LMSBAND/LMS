#!/usr/bin/env python3
"""Cross-mix sax: learn the sax on ONE mix, find it in the OTHERS.

Bryan's decisive test of the pitch/timbre factorization (2026-09-15):
if timbre is pitch-invariant instrument identity, a sax template from
MIX1 should still detect the sax in MIX2/MIX3 -- where it plays
DIFFERENT NOTES. And the sharp prediction: a pitch-INVARIANT feature
(the spectral-modulation profile) should generalize across mixes, while
the raw 84-channel template -- which encodes MIX1's specific notes --
should degrade off-diagonal.

    python3 tools/ear_rig/cross_mix_sax.py

Prints two 3x3 matrices (train x test) of the measured-absence MARGIN
(sax reading present minus muted): one for the raw 84, one for the
pitch-invariant mod-spec. Diagonal = same mix (baseline). Off-diagonal
= different melody. If mod-spec holds off-diagonal and 84 drops, the
factorization is real: learn the pitch-invariant timbre, not the notes.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from make_naps import nap_for                              # noqa: E402
from stem_separation import (frame_profiles, frame_energy, unit_sum,      # noqa: E402
                             decompose)

CH = os.path.expanduser('~/Desktop/chords')


def modspec_frames(prof):
    """Per-frame spectral-modulation magnitude: |rfft| across channels,
    DC dropped. Pitch-covariant -- a pitch shift is a phase term."""
    return np.abs(np.fft.rfft(unit_sum(prof), axis=1))[:, 1:]


def load(n, kind):
    name = f'MIX{n}SAX{"SOLO" if kind=="solo" else ("mute" if n==1 else "MUTE")}.wav'
    p = os.path.join(CH, name)
    nap = nap_for(p).astype(np.float64)
    return frame_profiles(nap), frame_energy(nap)


def main():
    mixes = [1, 2, 3]
    solo, mute, sax_on = {}, {}, {}
    for n in mixes:
        ps, es = load(n, 'solo')
        pr, er = load(n, 'mute')
        nf = min(len(ps), len(pr))
        solo[n] = ps[:nf]
        mute[n] = pr[:nf]
        sax_on[n] = es[:nf] >= 0.08 * es[:nf].max()

    def sax_template_84(n):
        on = sax_on[n]
        return unit_sum(solo[n][on]).mean(axis=0)

    def rest_template_84(n):
        er = frame_energy(nap_for(os.path.join(
            CH, f'MIX{n}SAX{"mute" if n==1 else "MUTE"}.wav')).astype(np.float64))
        on = er[:len(mute[n])] >= 0.08 * er.max()
        return unit_sum(mute[n][on]).mean(axis=0) if on.any() \
            else unit_sum(mute[n]).mean(axis=0)

    def sax_template_mod(n):
        return modspec_frames(solo[n][sax_on[n]]).mean(axis=0)

    def rest_template_mod(n):
        return modspec_frames(mute[n]).mean(axis=0)

    def margin_84(train, test):
        Ts = sax_template_84(train)
        Tr = rest_template_84(test)               # local band as the other source
        T = unit_sum(np.stack([Ts, Tr]))
        mix = unit_sum(solo[test] + mute[test])
        onlyrest = unit_sum(mute[test])
        c_pres = decompose(mix, T)[:, 0]
        c_abs = decompose(onlyrest, T)[:, 0]
        return c_pres[sax_on[test]].mean() - c_abs.mean()

    def margin_mod(train, test):
        Ts = sax_template_mod(train)
        Tr = rest_template_mod(test)
        T = unit_sum(np.stack([Ts, Tr]))
        mix = unit_sum(modspec_frames(solo[test] + mute[test]))
        onlyrest = unit_sum(modspec_frames(mute[test]))
        c_pres = decompose(mix, T)[:, 0]
        c_abs = decompose(onlyrest, T)[:, 0]
        return c_pres[sax_on[test]].mean() - c_abs.mean()

    for label, fn in (('RAW 84-channel template (encodes the notes)', margin_84),
                      ('PITCH-INVARIANT mod-spec template (timbre only)', margin_mod)):
        print(f'\n{label}')
        print('measured-absence margin  (rows = trained on, cols = tested on)')
        print('           ' + ''.join(f'  test{m:>2}' for m in mixes))
        diag, off = [], []
        for tr in mixes:
            row = f'  train{tr}  '
            for te in mixes:
                m = fn(tr, te)
                row += f'  {m:+6.3f}'
                (diag if tr == te else off).append(m)
            print(row)
        print(f'  diagonal (same mix) mean {np.mean(diag):+.3f}   '
              f'off-diagonal (diff melody) mean {np.mean(off):+.3f}   '
              f'retention {100*np.mean(off)/max(np.mean(diag),1e-9):.0f}%')


if __name__ == '__main__':
    main()
