# BIONUUG — how it is built

Two synths and a measuring instrument, all running the same cochlea.

| File | What it is |
|------|-----------|
| `lms_carfac.jsfx` | Lyon's CARFAC cascade as an analyser, with a live cochleagram. The reference. |
| `lms_biomoog.jsfx` | NUUG 420 with that cascade where the Huovilainen ladder used to be. Mono. |
| `lms_biomoog_poly.jsfx` | Lil Stinker, same swap. Every note into one cochlea. |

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

## Why POLY is one cochlea

Every note goes into **one** cascade. There is no such thing as an ear per
note, and there is no reason for one here either.

The first version gave every voice its own cascade, because that is what a
ladder needs — a ladder's cutoff is a *coefficient*, so each voice must have
its own filter. That assumption rode along after the ladder was gone. It does
not apply: every coefficient in the cascade (`bm_c_r1`, `bm_c_a0`, `bm_c_c0`,
`bm_c_h`, `bm_zb`, `bm_g`) is global already, and the only thing that ever
differed between voices was **where the tap was read**. So one membrane serves
any number of voices, each listening at its own place, and per-voice filter
envelopes, keyboard tracking and velocity survive intact — every one of them
only ever moves a tap.

Two things follow. Polyphony stops costing anything: eight voices cost what
mono costs, because the membrane runs once per sample either way.

And the notes start suppressing each other *for real*. The OHC nonlinearity

    1 / (1 + (v * velocity_scale + v_offset)^2)

is instantaneous and reads the membrane velocity at that place. With a cascade
per voice it only ever saw that voice, so two-tone suppression between notes
did not happen at all — the shared AGC approximated the slow half of the
interaction (2 ms to 128 ms) and the fast half was simply absent. Measured, a
1 kHz probe read at its own tap while a 200 Hz tone sits beside it:

| RESONANCE | one cochlea | one per voice |
|---|---|---|
| 0.30 | −5.7% | 0.0% |
| 0.50 | −12.2% | 0.0% |
| 0.70 | −25.8% | 0.0% |
| 0.95 | −27.1% | 0.0% |

It grows with resonance and with drive, which is to say it shows up when you
push the filter.

### Two consequences worth knowing

**The VCA is in front of the cochlea.** It has to be. One membrane carries
every sounding voice, so a releasing note whose amp envelope is closing would
otherwise keep driving it at full level and stay audible through everybody
else's tap — notes would not die. It is also the more honest drive, since a
real ear's nonlinearity is level-dependent.

**Every tap hears the whole chord.** A low root and a high third stop being
separable; the dark tap and the bright tap are two readings of one wave. That
is the premise, not a limitation — a cochlea does not separate sources either.
That job is downstream, in the brain.

**Taps are summed and divided by `sqrt(n)`.** Measured, not chosen. A plain sum
is n copies of one chord; a plain average makes chords *quieter* than single
notes, because voices add incoherently into the input (~`sqrt(n)`) while the
divisor is n. At one voice the divisor is 1, so single notes are untouched.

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

## Five things the reference model does not do

All five are in `lms_biomoog_poly.jsfx` only, and all five are off at their
defaults. The mono file still runs the plain cascade.

**TAP SPREAD.** The cascade computes 84 channels and the tap reads one
interpolated point of it. A place on the basilar membrane is not a point — an
inner hair cell sits on a patch and the fibre bundled with it integrates
across that patch. Spread widens the read with triangular weights, normalised
by the weight sum. It is not a filter width: the cascade is untouched and what
changes is how much of the cochlea gets listened to, which is why it thickens
rather than dulls.

**EFFERENT LAG.** CARFAC measures the AGC and moves the poles in the same
sample. A real olivocochlear reflex goes to the superior olive and back down,
which takes tens of milliseconds. At zero lag the ear has already turned itself
down by the time a transient is out; at 20–40 ms the attack gets through at
full resonance and the gain arrives behind it. Stored per channel per AGC
period, so 60 ms costs `srate/8 * 0.06` slots.

**LOUDNESS.** The AGC keeps four smoothed, spatially blurred copies of the
nerve output at 2, 8, 32 and 128 ms — a four-band loudness meter shaped like a
cochlea, computed every sample and previously read by nothing but the damping.
Read at the voice's own tap it is "how loud is it where I am sitting", and it
routes to cutoff and to amp. It is one sample old by construction, because the
destination is the cutoff that decides where to read it from.

**PATHOLOGY.** `OHC HEALTH` was a monotone high-CF tilt, which is presbycusis
and is also just a shelving filter with extra steps. Width above 0 turns it
into a dead region: a band of hair cells gone with working cochlea either side.
It does not sound like an EQ notch, because the traveling wave still carries
past the hole and what you hear at the dead CF is the skirt of the live
channels around it — off-frequency listening, as a knob.

**TWO EARS.** A second cascade with its own state and its own per-channel
health, fed the same chord an ITD later. It shares the pole map, the hair cell
and the AGC — and sharing the last two is the point, not a saving: `bm_sum`
takes both membranes, so the loudness the AGC acts on is binaural and a loud
left ear damps the right one. That is the crossed olivocochlear bundle, it is
measurable in people, and it is the one thing that cannot be had by running the
plugin twice. MISMATCH is per channel rather than a global offset, because two
cochleae differ hair cell by hair cell.

## Not there yet

- The same five in `lms_biomoog.jsfx`. Its cochlea is an older flat copy —
  one global cascade, no `ohc_health`, no NERVE — so porting them means
  bringing its layout up to the poly's first.
- HP and BP taps. BP is `gtap[n] - gtap[n+k]`, with `k` a bandwidth in ERBs —
  a knob no synth has.
- Lil Stinker's Multidrive in front of the mono version, to feed it hot.
- The stabilised auditory image. It is the actual output stage of CARFAC and
  the only one still missing: periodicity across the NAP, which is where pitch
  stops being a filter's opinion.

### Ruled out

- **Computing only stages `0..tap` instead of all 83.** Channels below the tap
  cannot affect the output at any instant, but truncating them means they stop
  being *driven* and ring down to nothing, so a downward filter sweep arrives
  at cold resonators and takes several ms to fill. Sizing the margin to cover a
  fast envelope sweep keeps nearly the whole cascade alive anyway, and a bass
  patch at 400 Hz already needs 79% of it. The saving only appears on static
  bright patches, which is where it is least wanted.
- **Lil Stinker's transistor thermal drift and per-stage mismatch.** Still in
  the file, but dead: `v_le` sums `vb[5..8]`, the old ladder stage slots, and
  nothing writes those any more, so `v_ts` is permanently 0 and the cutoff term
  `(1 + v_ts*0.015)` is exactly 1.0. Worth deleting or reviving deliberately —
  it is about 1% of CPU, so this is a tidiness question, not a speed one.
