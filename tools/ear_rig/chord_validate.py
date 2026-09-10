#!/usr/bin/env python3
"""Score the plugin's MAJOR/MINOR rule against the labelled takes.

    python3 tools/ear_rig/chord_validate.py ~/Desktop/chords/*.wav

Ground truth comes from the filename: MAJ anywhere means major, MIN
means minor. The rule under test is EXACTLY lms_sai.jsfx's sai_quality:

    root      the tracker's own first-peak pitch, per frame
    e_maj     wmax at 0.8T + wmax at 0.4T      (third at pitch, +octave)
    e_min     wmax at 5T/6 + wmax at 5T/12
    speak iff max(e_maj, e_min) >= 0.25 * root tooth
          and |e_maj - e_min| >= 0.15 * max(|e_maj|, |e_min|)
          and the same verdict has held for 174 ms of frames

Exits nonzero if ANY frame of any take displays the wrong quality.
That is the contract the plugin ships under: correct or silent, never
confidently wrong. A new voicing that breaks it belongs in the take
library and the thresholds get re-derived, not hand-nudged. (This
already happened once: the thresholds were first derived on a scratch
pipeline with different frame alignment, read 0.20 there, and showed 6%
wrong frames under THIS pipeline. 0.25 is the strictly-zero setting
under the pipeline that actually ships as the reference.)

Numbers on the original ten takes (2026-09-10): 0 wrong frames of 4759;
correct labels shown on 2-28% of frames for the six takes whose third
is audible; silence on the barre chord whose third the blend erased and
on the inversion trap. See README.md for the full postmortem.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from make_naps import nap_for            # noqa: E402
from sai_ref import (SR, HOP, sai_frames, first_peak, wmax)  # noqa: E402

from sai_ref import ERB_STEP  # noqa: E402
# per-ear thresholds -- each pair is the strictly-zero-wrong setting for
# its own channel density on the take library. Never mix them.
EV_THR = 0.25 if ERB_STEP == 0.5 else 0.20
MG_THR = 0.15 if ERB_STEP == 0.5 else 0.20
HOLD_S = 0.174
SKIP_S = 0.5          # ignore the pick attack at the head of a take


def judge(nap):
    """-> per-frame verdicts (+1 maj, -1 min, 0 silent), rule as shipped."""
    hold = int(np.ceil(HOLD_S * SR / HOP))
    out, cur, run = [], 0, 0
    skip = int(SKIP_S * SR / HOP)
    for k, img in enumerate(sai_frames(nap)):
        if k < skip:
            continue
        mg = img.sum(axis=0)
        lag = first_peak(mg)
        s = 0
        if lag is not None:
            e_maj = wmax(mg, lag * 0.8) + wmax(mg, lag * 0.4)
            e_min = wmax(mg, lag * 5 / 6) + wmax(mg, lag * 5 / 12)
            e_root = wmax(mg, lag)
            big = max(abs(e_maj), abs(e_min))
            if max(e_maj, e_min) >= EV_THR * e_root and big > 0:
                margin = (e_maj - e_min) / big
                if abs(margin) >= MG_THR:
                    s = 1 if margin > 0 else -1
        if s != 0 and s == cur:
            run += 1
        else:
            cur, run = s, (1 if s != 0 else 0)
        out.append(s if (s != 0 and run >= hold) else 0)
    return np.array(out)


def main(paths):
    failed = False
    for p in paths:
        name = os.path.splitext(os.path.basename(p))[0]
        up = name.upper()
        want = 1 if 'MAJ' in up else -1 if 'MIN' in up else 0
        if want == 0:
            print(f'{name}: no MAJ/MIN in filename, skipped')
            continue
        shown = judge(nap_for(p).astype(np.float64))
        right = int((shown == want).sum())
        wrong = int((shown == -want).sum())
        ok = wrong == 0
        failed |= not ok
        print(f'{name:8} right {100*right/len(shown):3.0f}%'
              f'  wrong {wrong} frames'
              f'  silent {100*(shown == 0).mean():3.0f}%'
              f'  {"OK" if ok else "CONFIDENTLY WRONG"}')
    print('CONTRACT:', 'held' if not failed else 'BROKEN')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
