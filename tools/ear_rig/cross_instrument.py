#!/usr/bin/env python3
"""Adversarial: swap the toggled instrument. Could falsify everything.

A real instrument detector fires for ITS instrument and IGNORES a
different one being added/removed. So build a sax template and a guitar
template, then run measured-absence two ways on the SAME horn bed:
  - tenor toggles (bed vs bed+sax)
  - guitar toggles (bed vs bed+guitar, a DIFFERENT chord than trained)
A 2x2 margin matrix (template x what-toggles). If it's diagonal
(sax->sax high, guitar->guitar high, off-diagonal ~0) the detectors are
instrument-specific and the claim stands. If the off-diagonal lights up
-- the sax template firing on a guitar, or vice versa -- it was never
recognizing an instrument, only "something changed," and the whole sax
result is an artifact.

Pitch-invariant mod-spec feature. Guitar trained on EMAJ, tested on
GMAJ (different note) -- so guitar detection is also cross-note.

    python3 tools/ear_rig/cross_instrument.py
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


def prof_en(name):
    p = frame_profiles(nap_for(os.path.join(CH, name)).astype(np.float64))
    e = frame_energy(nap_for(os.path.join(CH, name)).astype(np.float64))
    return p, e[:len(p)]


def pad_to(p, n):
    if len(p) >= n:
        return p[:n]
    return np.vstack([p, np.zeros((n - len(p), p.shape[1]))])


def modspec(prof):
    return np.abs(np.fft.rfft(unit_sum(prof), axis=1))[:, 1:]


def template(prof, on):
    return unit_sum(modspec(prof[on])).mean(axis=0)


def margin(cand_t, bed_t, present_prof, absent_prof, on):
    T = unit_sum(np.stack([cand_t, bed_t]))
    cp = decompose(unit_sum(modspec(present_prof)), T)[:, 0]
    ca = decompose(unit_sum(modspec(absent_prof)), T)[:, 0]
    return cp[on].mean() - ca.mean()


def main():
    bed, bed_e = prof_en('MIX1SAXmute.wav')       # trumpet+bari+band, no tenor
    sax, sax_e = prof_en('MIX1SAXSOLO.wav')       # the tenor alone
    gtr_train, _ = prof_en('EMAJ.wav')            # guitar, one chord
    gtr_test, gtr_te = prof_en('GMAJ.wav')        # guitar, DIFFERENT chord

    n = len(bed)
    sax = pad_to(sax, n)
    sax_on = pad_to(sax_e[:, None], n)[:, 0] >= 0.08 * sax_e.max()
    gtr_test = pad_to(gtr_test, n)
    gtr_on = pad_to(gtr_te[:, None], n)[:, 0] >= 0.08 * gtr_te.max()

    bed_t = unit_sum(modspec(bed)).mean(axis=0)
    sax_t = template(sax, sax_on)
    gtr_t = template(gtr_train, np.ones(len(gtr_train), bool))

    # toggles on the SAME bed
    tog = {
        'tenor toggles': dict(present=bed + sax, on=sax_on),
        'guitar toggles': dict(present=bed + gtr_test, on=gtr_on),
    }
    templ = {'sax template': sax_t, 'guitar template': gtr_t}

    print(f'{"":18}' + ''.join(f'{k:>16}' for k in tog))
    print('-' * 50)
    M = {}
    for tn, tt in templ.items():
        row = f'{tn:18}'
        for gn, g in tog.items():
            m = margin(tt, bed_t, g['present'], bed, g['on'])
            M[(tn, gn)] = m
            row += f'{m:16.3f}'
        print(row)

    diag = (M[('sax template', 'tenor toggles')]
            + M[('guitar template', 'guitar toggles')]) / 2
    off = (M[('sax template', 'guitar toggles')]
           + M[('guitar template', 'tenor toggles')]) / 2
    print('-' * 50)
    print(f'diagonal (right detector) mean {diag:+.3f}   '
          f'off-diagonal (wrong detector) mean {off:+.3f}')
    print('PASS: detectors are instrument-specific.' if diag > 0.1
          and off < 0.5 * diag else
          'FAIL: a detector fires on the wrong instrument -- artifact.')


if __name__ == '__main__':
    main()
