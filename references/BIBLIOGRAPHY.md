# Bibliography

Every source the suite draws on, one entry per key. Code cites a key with a
`@cite` line at the point of use:

    // @cite huovilainen-2004 -- nonlinear ladder, per-stage tanh

`tools/cite_audit.py` collects those, fails on a key that is not in this file,
and regenerates `CITATIONS.md`. So a citation lives next to the code that
depends on it and cannot quietly drift away from it.

**Status column:** `confirmed` means the code demonstrably implements what the
source describes — the coefficients or the structure match. `unverified` means
the technique is clearly present but I have not established which paper the
implementation actually came from. Bryan wrote this DSP; the unverified rows
need his memory, not my guess, and should be corrected or dropped rather than
left to look authoritative. `rationale` is a third thing: the source is not
implemented by the code at all, it is the reason the code has the shape it
has. A rationale row must never be read as an implementation claim.

---

## Filters

**`stilson-smith-1996`** — `unverified`
Tim Stilson and Julius O. Smith, *Analyzing the Moog VCF with Considerations
for Digital Implementation*, CCRMA, Stanford University, 1996.
<https://ccrma.stanford.edu/~stilti/papers/moogvcf.pdf>
Used by: the ladder cutoff-compensation polynomials in `lms_lil_stinker.jsfx`
and `lms_nuug420.jsfx` (`kfcr`, `kacr` — the 1.8730 / 0.4955 / 0.6490 and
-3.9364 / 1.8409 fits).

**`huovilainen-2004`** — `confirmed`
Antti Huovilainen, *Non-linear digital implementation of the Moog ladder
filter*, Proc. DAFx-04, Naples, 2004.
Used by: the 4-stage ladder with a `tanh` saturator inside every stage and in
the feedback path, 2x oversampled — `lms_nuug420.jsfx`, `lms_lil_stinker.jsfx`.
Named in those files already.

**`rbj-cookbook`** — `unverified`
Robert Bristow-Johnson, *Cookbook formulae for audio EQ biquad filter
coefficients*.
<https://www.w3.org/TR/audio-eq-cookbook/>
Used by: `lms_bq_set_*` in `lms_core.jsfx-inc` — lowpass, highpass, bandpass,
peaking, and both shelves.

## Oscillators

**`valimaki-huovilainen-2007`** — `unverified`
Vesa Välimäki and Antti Huovilainen, *Antialiasing Oscillators in Subtractive
Synthesis*, IEEE Signal Processing Magazine 24(2), 2007.
Used by: the `polyblep()` correction on saw and square in `lms_nuug420.jsfx`
and `lms_lil_stinker.jsfx`. PolyBLEP is named in both; which paper it was taken
from is not recorded.

## Cochlear modelling

**`lyon-2017`** — `confirmed`
Richard F. Lyon, *Human and Machine Hearing: Extracting Meaning from Sound*,
Cambridge University Press, 2017.
<https://dicklyon.com/hmh/>
Used by: the CARFAC cascade — the cascade of asymmetric resonators, the
two-cap inner hair cell, and the four-stage AGC whose gain is smoothed along
the cochlea as well as in time. `lms_carfac.jsfx` is the port; `lms_biomoog.jsfx`
and `lms_biomoog_poly.jsfx` run the same cascade as their filter.

**`google-carfac`** — `confirmed`
Richard F. Lyon et al., *CARFAC* reference implementation, `google/carfac`.
<https://github.com/google/carfac> — Apache-2.0.
Pinned at commit `4cdb95eefd2161bc0c64566d2ee3f05637a00d51`, files
`python/src/carfac/np/carfac.py` and `cpp/sai.cc`.
Used by: `lms_carfac.jsfx` is a direct EEL2 port of `design_filters`,
`car_step`, `design_ihc`, `ihc_step` and the AGC from that reference, verified
per-sample against it — design coefficients bit-identical at float64 and the
whole ear agreeing to 5.9e-08 per sample on real drums. The cochlea section of
`lms_biomoog.jsfx` and `lms_biomoog_poly.jsfx` is copied from that port.
`lms_sai.jsfx` adds `SAIBase::StabilizeSegment`, which is in the C++ tree and
NOT in the Python one — there is no `python/.../sai.py` to port, and the
earlier line here that named one was wrong. The port is checked against a
NumPy transcription of `cpp/sai.cc` and agrees to 0.0e+00, bit for bit, on a
twelve-frame run; the parameter defaults are `cpp/pitchogram_pipeline.h`'s.
Apache-2.0 code inside a GPL-3.0 work; the notices are on the files.

**`patterson-1995`** — `rationale`
Roy D. Patterson, Mike H. Allerhand and Christian Giguère, *Time-domain
modeling of peripheral auditory processing: A modular architecture and a
software platform*, JASA 98(4), 1890–1894, 1995.
The origin of strobed temporal integration and of the term "stabilized
auditory image". Not implemented here — `lms_sai.jsfx` implements Lyon's
version of the idea, which picks its strobes by a tapered peak search inside
overlapping windows rather than by Patterson's adaptive threshold. Cited so
that the name in that file's comments points somewhere.

**`lewicki-2002`** — `rationale`
Michael S. Lewicki, *Efficient coding of natural sounds*, Nature Neuroscience
5(4), 356–363, 2002.
Why BIOMOOG POLY is one cochlea and not one per note. Lewicki learns an
efficient sparse code for natural sound with no biology in the loop, and what
falls out resembles auditory nerve filters — the same time–frequency tradeoff,
the same asymmetry. The cochlea's shape is what minimising the cost of
representing that signal statistics produces, which is the argument that a
receiver matched to the arriving wave does structurally what would otherwise
have to be computed.

**`smith-lewicki-2006`** — `rationale`
Evan C. Smith and Michael S. Lewicki, *Efficient auditory coding*, Nature 439,
978–982, 2006.
The follow-up, and the sharper statement of the same result: codes optimised
for natural sounds match measured cochlear filter properties. Cited beside
`lewicki-2002` at the same site.

## Reverb

**`schroeder-1962`** — `unverified`
M. R. Schroeder, *Natural Sounding Artificial Reverberation*, JAES 10(3), 1962.
Used by: the allpass diffusion chains in `lms_core.jsfx-inc` — spring reverb
and the diffusion stages. Schroeder is named at those sites.

**`jot-chaigne-1991`** — `unverified`
Jean-Marc Jot and Antoine Chaigne, *Digital Delay Networks for Designing
Artificial Reverberators*, AES 90th Convention, 1991.
Used by: `lms_hall` in `lms_core.jsfx-inc` — 4 delay lines with Householder
unitary mixing; and the 8-line FDN in `lms_reverb.jsfx`.

## Pitch detection

**`decheveigne-kawahara-2002`** — `confirmed`
Alain de Cheveigné and Hideki Kawahara, *YIN, a fundamental frequency estimator
for speech and music*, JASA 111(4), 2002.
Used by: the YIN tracker in `lms_pitch_detector.jsfx` and `lms_faker.jsfx` —
difference function, cumulative mean normalisation, absolute threshold,
parabolic interpolation. Named in both.

## Antialiasing

**`parker-zavalishin-lebivic-2016`** — `unverified`
Julian Parker, Vadim Zavalishin and Efflam Le Bivic, *Reducing the Aliasing of
Nonlinear Waveshaping Using Continuous-Time Convolution*, Proc. DAFx-16, 2016.
Used by: `lms_adaa_eval` in `lms_core.jsfx-inc`. ADAA is named there.

---

## Samples

**`tr808-fischer`** — `confirmed`
Edward Loveall, TR-808 sample set, `tidalcycles/sounds-tr808-fischer`.
<https://github.com/tidalcycles/sounds-tr808-fischer> — CC0 1.0, licence file
present in the repository.

**`tmkd-vortex`** — `confirmed`
The Metal Kick Drum, *TMKD-VORTEX Free Pack*.
<https://themetalkickdrum.com/>
Licence: sharing permitted and encouraged, credit required, resale in another
format prohibited. Not currently redistributed with the suite.
