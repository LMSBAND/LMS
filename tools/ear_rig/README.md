# The ear rig

Real audio through the reference cochlea, so ideas about what the SAI can
hear get **measured against Bryan's hands** instead of asserted against a
sine cartoon. Built 2026-09-10, the day a synthetic-NAP rig spent three
rewrites lying about chord detection and real guitar takes settled it in
an hour.

## Pieces

| file | job |
|------|-----|
| `carfac_ref.py` | vendored google/carfac NumPy reference (Apache-2.0) — the same code `lms_carfac.jsfx` is verified against |
| `sai_ref.py` | the SAI at the plugin's exact constants; frame iterator, first-peak pitch rule, `wmax` probe |
| `make_naps.py` | WAV → cached NAP (`cache/`, gitignored, ~3.5x realtime once) |
| `chord_validate.py` | scores the shipped MAJOR/MINOR rule; exits nonzero if any frame is confidently wrong |

Take library: `~/Desktop/chords/` — E/D/G major+minor, first round in
whatever voicing felt natural (including a deliberate inversion trap),
`*2` retakes in root position. Ground truth is the filename.

## What the chord experiments established

- **The marginal cannot answer major-vs-minor by argmax or extraction.**
  The root's 5th and 6th partials put comb teeth at 4T/5 and 5T/6 — the
  exact addresses of both thirds. Naive extraction measured 3/10.
- **Pitch detection is a different problem and is solved** — first local
  peak ≥ 80% of tallest, parabola on top; 1.4 cents worst case across
  E2–G4 (`tools/sai_verify.py`).
- **The strobe blend is winner-take-all per row.** In the D-major retake
  the played F#3 read *negative* in the averaged image — erased — while
  a phantom B2 appeared in the G-minor barre take. The stabilization
  mechanism itself deletes minority testimony. Any future polyphony work
  must read per-row runner-up periodicities *before* the blend flattens
  them; post-hoc probing of the marginal cannot recover what was never
  written.
- **A barre chord's third is a 5-to-1 minority by construction** (three
  roots, two fifths, one fretted third under the barre). "No third
  visible" on such takes is the ear reading the acoustics correctly.
- **The shipped rule** (`sai_quality` in `lms_sai.jsfx`): evidence ≥
  0.25×root tooth, margin ≥ 0.15, verdict held 174 ms. Zero wrong frames
  of 4759 across ten takes; speaks on 2–28% of frames when the third is
  audible, silent otherwise. Thresholds came from a grid search whose
  constraint was *strictly zero* confidently-wrong frames — re-run the
  search if the take library grows, never hand-tune. Cautionary note:
  the first derivation used a scratch pipeline with different frame
  alignment, and its "zero" (at 0.20) showed 6% wrong frames under the
  canonical pipeline. Thresholds are only valid under the pipeline that
  scored them.

## Channel density

The plugin has a lean mode (whole-ERB pole stepping, 42 channels, half
the audio-thread cost — it took Bryan's session from ~65 RT to ~50).
The rig follows via `LMS_ERB_STEP=1.0` (NAPs are cached per density).
Thresholds are **per ear**: 0.25/0.15 at 83 channels, 0.20/0.20 at 42,
each strictly zero-wrong for its own ear; the 83-pair let a wrong frame
through at 42 before the split. The full ear speaks about twice as
often (449 vs 235 right frames on the library) — 83 ch is the better
listener, 42 ch the cheaper one.

## Adding a take

Record it, name it with MAJ or MIN in the filename, drop it in the
library, run `chord_validate.py` over everything. If the contract line
says BROKEN, the thresholds get re-derived from the full library — the
rule's authority comes from the takes, not the other way round.
