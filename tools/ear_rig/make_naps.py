#!/usr/bin/env python3
"""WAV -> ground-truth NAP, cached.

    python3 tools/ear_rig/make_naps.py ~/Desktop/chords/*.wav

Runs each file (summed to mono) through the reference CARFAC and caches
the neural activity pattern as float32 [channels, samples] in
tools/ear_rig/cache/. About 3.5x slower than real time; the cache is why
you only pay it once per take. Cache files are gitignored -- the WAVs
and this script are the reproducible objects, not the intermediates.
"""
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..'))
import carfac_ref as C            # noqa: E402
from lms_measure import wav_read  # noqa: E402

CACHE = os.path.join(HERE, 'cache')


def nap_for(path):
    """-> cached NAP [ch, time] float32 for a WAV path."""
    os.makedirs(CACHE, exist_ok=True)
    tag = os.path.splitext(os.path.basename(path))[0]
    from sai_ref import ERB_STEP
    if ERB_STEP != 0.5:
        tag += f'_erb{ERB_STEP}'
    out = os.path.join(CACHE, f'nap_{tag}.npy')
    if os.path.exists(out) and os.path.getmtime(out) > os.path.getmtime(path):
        return np.load(out)
    x, sr = wav_read(path)
    mono = x.mean(axis=1) if x.ndim == 2 else x
    from sai_ref import ERB_STEP
    carp = C.CarParams()
    carp.erb_per_step = ERB_STEP
    cfp = C.design_carfac(fs=sr, car_params=carp)
    C.carfac_init(cfp)
    t0 = time.time()
    naps, _, _, _, _ = C.run_segment(cfp, mono[:, None], open_loop=False)
    nap = naps[:, :, 0].T.astype(np.float32)
    np.save(out, nap)
    print(f'{tag}: {nap.shape} in {time.time() - t0:.0f}s')
    return nap


if __name__ == '__main__':
    for p in sys.argv[1:]:
        nap_for(p)
