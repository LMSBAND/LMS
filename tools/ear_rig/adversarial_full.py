#!/usr/bin/env python3
"""Two adversarial tests, honest:

1. FULL-BASIS cross-instrument. The naive [one-instrument, bed] basis
   let a sax template absorb an added guitar (an artifact of a missing
   basis element). Redo it with sax AND guitar BOTH in the NNLS basis,
   like the real octopus. If adding a guitar now raises the GUITAR coef
   and leaves the sax flat, the cross-fire was a basis artifact. If the
   sax coef STILL rises on a guitar -- real confusion, claim in trouble.

2. SAX OVER WHITE NOISE. A masker it never trained on, flat and
   broadband. Does the sax template find the sax buried in noise, and
   does pure noise (no sax) fail to fire it?

    python3 tools/ear_rig/adversarial_full.py
"""
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
from make_naps import nap_for                              # noqa: E402
from stem_separation import (frame_profiles, frame_energy, unit_sum,      # noqa: E402
                             decompose)

CH = os.path.expanduser('~/Desktop/chords')
SR = 44100


def prof_en(name):
    p = frame_profiles(nap_for(os.path.join(CH, name)).astype(np.float64))
    e = frame_energy(nap_for(os.path.join(CH, name)).astype(np.float64))
    return p, e[:len(p)]


def pad_to(p, n):
    return p[:n] if len(p) >= n else np.vstack([p, np.zeros((n - len(p), p.shape[1]))])


def modspec(prof):
    return np.abs(np.fft.rfft(unit_sum(prof), axis=1))[:, 1:]


def tmpl(prof, on):
    return unit_sum(modspec(prof[on] if on is not None else prof)).mean(axis=0)


def coefs(present_prof, T):
    return decompose(unit_sum(modspec(present_prof)), unit_sum(T))


def make_noise_wav(path, seconds=20, seed=1):
    if os.path.exists(path):
        return
    rng = np.random.default_rng(seed)
    x = (rng.standard_normal(int(seconds * SR)) * 0.05)
    x = np.clip(x, -1, 1)
    pcm = (x * 32767).astype('<i2')
    with wave.open(path, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def main():
    bed, bed_e = prof_en('MIX1SAXmute.wav')
    sax, sax_e = prof_en('MIX1SAXSOLO.wav')
    gtr_tr, _ = prof_en('EMAJ.wav')
    gtr_te, gtr_ee = prof_en('GMAJ.wav')

    n = len(bed)
    sax = pad_to(sax, n); sax_on = pad_to(sax_e[:, None], n)[:, 0] >= 0.08 * sax_e.max()
    gtr_te = pad_to(gtr_te, n); gtr_on = pad_to(gtr_ee[:, None], n)[:, 0] >= 0.08 * gtr_ee.max()

    # two features: the blurry pitch-invariant mod-spec vs the high-res
    # raw 84-channel shape (Bryan's "one harmonic is enough")
    def run_basis(feat, fname):
        def F(p):
            return unit_sum(modspec(p)) if feat == 'mod' else unit_sum(p)
        sax_t = F(sax[sax_on]).mean(axis=0)
        gtr_t = F(gtr_tr).mean(axis=0)
        bed_t = F(bed).mean(axis=0)
        Tb = unit_sum(np.stack([sax_t, gtr_t, bed_t]))
        print(f'--- feature: {fname} ---')
        print(f'{"":16}{"sax coef":>12}{"gtr coef":>12}')
        for label, present, on in (('tenor toggles', bed + sax, sax_on),
                                   ('guitar toggles', bed + gtr_te, gtr_on)):
            cp = decompose(F(present), Tb)
            ca = decompose(F(bed), Tb)
            print(f'{label:16}{cp[on,0].mean()-ca[:,0].mean():12.3f}'
                  f'{cp[on,1].mean()-ca[:,1].mean():12.3f}')

    print('=== 1. FULL-BASIS cross-instrument (sax + guitar + bed) ===')
    run_basis('mod', 'pitch-invariant mod-spec (blurry)')
    run_basis('raw', 'raw 84-channel (high-res)')
    print('want: tenor->sax high & gtr ~0 ; guitar->gtr high & sax ~0\n')

    sax_t = tmpl(sax, sax_on)                    # mod-spec sax for the noise test
    print('=== 2. SAX OVER WHITE NOISE (a masker it never trained on) ===')
    npath = os.path.join(CH, '_whitenoise.wav')
    make_noise_wav(npath, seconds=int(n * 512 / SR) + 1)
    noise, ne = prof_en('_whitenoise.wav')
    noise = pad_to(noise, n)
    Tn = np.stack([sax_t, unit_sum(modspec(noise)).mean(axis=0)])  # sax vs noise
    cp = coefs(bed * 0 + sax + noise, Tn)         # sax buried in noise
    ca = coefs(noise, Tn)                         # pure noise, no sax
    m = cp[sax_on, 0].mean() - ca[:, 0].mean()
    print(f'sax template: buried-in-noise {cp[sax_on,0].mean():.3f}  '
          f'noise-only {ca[:,0].mean():.3f}  margin {m:+.3f}')
    print('want: finds the sax in noise (positive margin), does NOT fire '
          'on pure noise (noise-only ~0).')


if __name__ == '__main__':
    main()
