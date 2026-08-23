# BIOMOOG — how it is built

Two synths and a measuring instrument, all running the same cochlea.

| File | What it is |
|------|-----------|
| `lms_carfac.jsfx` | Lyon's CARFAC cascade as an analyser, with a live cochleagram. The reference. |
| `lms_biomoog.jsfx` | NUUG 420 with that cascade where the Huovilainen ladder used to be. Mono. |
| `lms_biomoog_poly.jsfx` | Lil Stinker, same swap, one cascade per voice into one shared hair cell and AGC. |

## The idea

A Moog ladder is four one-pole sections in series with global feedback that
reduces damping toward oscillation. The CARFAC cascade is ~83 two-pole
sections in series whose damping is set by `zeta`. Same topology, more of it,
and derived from an ear rather than from a transistor. Bob Moog got there by
listening; Dick Lyon got there by measuring the thing that does the listening.

So the swap is not a gimmick — it is the same filter idea taken to its
biological limit, and it buys four things a ladder cannot give you.

**1. Cutoff is free and cannot go unstable.** In a ladder, cutoff is a
coefficient: modulate it fast at high resonance and it zippers or blows up.
Here the whole cascade always runs and cutoff is *which tap you read*.
`gtap[40]` and `gtap[55]` are the same filter listened to at two different
places on the membrane. Envelope, LFO, keyboard tracking, audio-rate FM of the
cutoff — zero cost, unconditionally stable, always.

**2. The slope is asymmetric,** because a cochlea's is: steep above the
cutoff, gentle below. That asymmetry is the cochlear signature and it is why
this does not sound like a 24 dB/oct anything.

**3. Resonance has a landmark on it.** Damping runs from `max_zeta` 0.35 down
to `min_zeta` 0.10, and 0.10 is where a living cochlea stops. Below that
there is still headroom before the pole reaches the unit circle. So 0–71% on
the knob is the range an ear actually uses and 71–100% is past biology, into
self-oscillation. The knob is marked.

**4. The filter hears how loud it is.** The BIO knob opens the two-cap hair
cell and the four-stage AGC. The AGC *scales* the undamping rather than
replacing it, so resonance stays the player's knob and the biology rides on
top. At BIO 0 both slopes are zero and the cascade is a static filter — which
is what makes this one knob instead of a second plugin.

## What the swap actually is

Four lines of `@sample`:

    filt_reso != bm_last_res ? ( bm_set_res(filt_reso); );
    bm_step(mix_out);
    filt_out = bm_tap(bm_tap_of(mod_cutoff)) * bm_trim;

Everything else in both synths — PolyBLEP oscillators, unison, envelopes, LFO,
glide, Multidrive, presets, effects, GUI — is the parent synth, untouched.

## Why POLY shares one hair cell

Every voice gets its **own** cascade, so every note keeps its own filter
envelope and the synth still plays like a synth. But all eight cascades sum
into **one** hair cell and **one** AGC, and that AGC's damping feeds back to
every voice.

That matters because the AGC smooths its gain control *along* the cochlea as
well as in time (`bm_spatial_smooth`). Loud channels turn their neighbours
down. So in a chord the notes damp each other — a low root takes resonance
away from the third above it, the way it does in your head. Give each voice
its own AGC and that vanishes completely: the notes would be in separate ears.

## Provenance, and the rule about editing

`lms_carfac.jsfx` is an EEL2 port of `design_filters`, `car_step`,
`design_ihc`, `ihc_step` and the AGC from the vendored `google/carfac`
reference, pinned at commit `4cdb95ee`. It is verified per-sample against that
reference: design coefficients bit-identical at float64, and the whole ear
agreeing to 5.9e-08 per sample on real drums.

**The cascade code in the two synths is COPIED from it, deliberately.** The
analyser is a measured, committed sensor and it does not get edited so a synth
can borrow from it. A sensor that has been "improved" to fit our expectations
agrees with itself perfectly and cannot be caught, which is the exact failure
mode the verification exists to detect. If the two ever need to diverge, the
synth copy moves and the sensor does not.

## Licensing

The suite is GPL-3.0. The CARFAC portions are Apache-2.0, © Richard F. Lyon —
which is the compatible direction (Apache-2.0 may be included in a GPL-3.0
work, not the reverse). The notices are on the files; see
`references/BIBLIOGRAPHY.md` under `lyon-2017` and `google-carfac`.

## Gotcha

EEL2 has no scientific-notation literals. `1e-12` is a syntax error; use
`BM_TINY`. Every `1e-...` in the analyser happens to sit inside a comment,
which is why this never came up before the synth port.

## Not there yet

- HP and BP taps. BP is `gtap[n] - gtap[n+k]`, with `k` a bandwidth in ERBs —
  a knob no synth has.
- Computing only stages `0..tap` instead of all 83.
- Lil Stinker's Multidrive in front of the mono version, to feed it hot.
