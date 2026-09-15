#!/usr/bin/env python3
"""Negative control: an UNTRAINED template must NOT find the sax.

If the measured-absence margin is real, only the actual sax template
should track the sax. Random templates and a structure-destroyed
(channel-shuffled) sax template should read ~0 -- otherwise the whole
effect is NNLS finding "more energy" and the sax result means nothing.

    python3 tools/ear_rig/neg_control.py

Per mix, margin = sax coefficient with the sax IN the mix minus with it
muted, for: the real sax template, 40 random templates (mean/std/max),
and a shuffled-sax template. Real should be big; controls ~0.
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
rng = np.random.default_rng(0)


def modspec(prof):
    return np.abs(np.fft.rfft(unit_sum(prof), axis=1))[:, 1:]


def load(n):
    solo = f'MIX{n}SAXSOLO.wav'
    mute = f'MIX{n}SAX{"mute" if n==1 else "MUTE"}.wav'
    ps = frame_profiles(nap_for(os.path.join(CH, solo)).astype(np.float64))
    es = frame_energy(nap_for(os.path.join(CH, solo)).astype(np.float64))
    pr = frame_profiles(nap_for(os.path.join(CH, mute)).astype(np.float64))
    nf = min(len(ps), len(pr))
    return ps[:nf], es[:nf], pr[:nf]


def margin(cand, rest, mix, onlyrest, sax_on):
    T = unit_sum(np.stack([cand, rest]))
    cp = decompose(mix, T)[:, 0]
    ca = decompose(onlyrest, T)[:, 0]
    return cp[sax_on].mean() - ca.mean()


def main():
    print(f'{"mix":>5}{"REAL sax":>12}{"random mean":>14}{"random std":>12}'
          f'{"random max":>12}{"shuffled":>11}')
    print('-' * 66)
    for n in (1, 2, 3):
        ps, es, pr = load(n)
        sax_on = es >= 0.08 * es.max()
        Ms = modspec(ps)
        Mr = modspec(pr)
        mixv = unit_sum(modspec(ps + pr))
        onlyrest = unit_sum(Mr)
        rest_t = unit_sum(Mr).mean(axis=0)

        real_t = unit_sum(Ms[sax_on]).mean(axis=0)
        m_real = margin(real_t, rest_t, mixv, onlyrest, sax_on)

        dim = len(real_t)
        rand_margins = []
        for _ in range(40):
            rt = rng.random(dim)
            rand_margins.append(margin(rt, rest_t, mixv, onlyrest, sax_on))
        rand_margins = np.array(rand_margins)

        shuf_t = real_t.copy()
        rng.shuffle(shuf_t)
        m_shuf = margin(shuf_t, rest_t, mixv, onlyrest, sax_on)

        print(f'{n:>5}{m_real:12.3f}{rand_margins.mean():14.3f}'
              f'{rand_margins.std():12.3f}{rand_margins.max():12.3f}{m_shuf:11.3f}')

    print('\nreal should dwarf random/shuffled. if random/shuffled also '
          'find the sax, the margin is an artifact, not recognition.')


if __name__ == '__main__':
    main()
