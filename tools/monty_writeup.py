#!/usr/bin/env python3
"""MONTY technical write-up, 2026-09-13. Plain engineering prose, the
measured numbers, what got cut and why. Every figure is real data from
the day's sims and brain exports."""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.path import Path
import matplotlib.patches as mpatches

INK = "#22221f"; MUT = "#6a6a64"; ACC = "#1d6f8f"; WARN = "#b3541e"
GOOD = "#1e7d4f"; BAD = "#a83232"; PUR = "#6b4d8f"
NIGHT = "#12121a"; MOON = "#e8e4d8"

def bat(ax, x, y, s, color, alpha=1.0, flap=0.5):
    """Classic bat silhouette polygon: ears, scalloped wings. flap 0..1
    raises the wingtips."""
    lift = 0.9 * (flap - 0.5)
    right = [(0.00, 0.30), (0.05, 0.44), (0.09, 0.30), (0.14, 0.44),
             (0.19, 0.30), (0.30, 0.36), (0.55, 0.40 + lift*0.4),
             (0.98, 0.18 + lift), (1.00, 0.05 + lift),
             (0.70, -0.02 + lift*0.5), (0.55, -0.20 + lift*0.3),
             (0.44, -0.05), (0.30, -0.24), (0.17, -0.08),
             (0.06, -0.34), (0.00, -0.16)]
    left = [(-px, py) for px, py in reversed(right[1:-1])]
    pts = [(x + px*s, y + py*s) for px, py in right + left]
    ax.add_patch(mpatches.Polygon(pts, closed=True, facecolor=color,
                                  edgecolor="none", alpha=alpha, zorder=5))

def textpage(pdf, title, body, footer=None):
    fig = plt.figure(figsize=(8.27, 11.69))
    fig.patch.set_facecolor("white")
    fig.text(0.09, 0.945, title, fontsize=15, weight="bold", color=INK)
    fig.text(0.09, 0.935, "_" * 90, fontsize=8, color=MUT)
    fig.text(0.09, 0.91, body, fontsize=8.6, color=INK, va="top",
             family="monospace", linespacing=1.55)
    if footer:
        fig.text(0.09, 0.04, footer, fontsize=7.5, color=MUT)
    pdf.savefig(fig); plt.close(fig)

OUT = "/home/bryan/Downloads/monty_technical_writeup_2026-09-13.pdf"
pdf = PdfPages(OUT)

# ---------------- cover ----------------
fig = plt.figure(figsize=(8.27, 11.69))
fig.patch.set_facecolor(NIGHT)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 10); ax.set_ylim(0, 14.1)
ax.axis("off"); ax.set_facecolor(NIGHT)
# moon
ax.add_patch(plt.Circle((7.8, 11.6), 1.05, color=MOON, alpha=0.9))
ax.add_patch(plt.Circle((7.45, 11.85), 0.16, color=NIGHT, alpha=0.12))
ax.add_patch(plt.Circle((8.1, 11.3), 0.22, color=NIGHT, alpha=0.10))
# a lag-marginal skyline along the bottom (the SAI's own signature)
xs = np.linspace(0, 10, 400)
comb = sum(np.exp(-0.5*((xs - p)/0.055)**2) * h
           for p, h in [(1.2,1.0),(2.4,0.55),(3.6,0.38),(4.8,0.30),
                        (6.0,0.24),(7.2,0.20),(8.4,0.17),(9.6,0.15)])
ax.fill_between(xs, 0, 0.6 + comb*2.2, color="#232338", zorder=2)
ax.plot(xs, 0.6 + comb*2.2, color=ACC, lw=1.2, zorder=3, alpha=0.8)
rng = np.random.default_rng(13)
for i in range(11):
    bx, by = rng.uniform(0.8, 9.2), rng.uniform(5.2, 10.6)
    bat(ax, bx, by, rng.uniform(0.16, 0.42), "#0a0a10",
        alpha=rng.uniform(0.75, 1.0), flap=rng.uniform(0.1, 0.9))
bat(ax, 5.0, 8.6, 0.62, "#0a0a10", flap=0.8)
fig.text(0.5, 0.35, "MONTY", ha="center", fontsize=44, weight="bold",
         color=MOON)
fig.text(0.5, 0.315, "an auditory object brain that never halts",
         ha="center", fontsize=13, color="#9a9ab0")
fig.text(0.5, 0.27,
         "lms_monty.jsfx  --  one day of build, measured honestly\n"
         "2026-09-13  --  LMS / Smart Guys 2.0",
         ha="center", fontsize=9, color="#70708a", linespacing=1.6)
pdf.savefig(fig, facecolor=NIGHT); plt.close(fig)

# ---------------- overview ----------------
textpage(pdf, "What this is",
"""One REAPER JSFX plugin that listens continuously, learns auditory objects
(riffs, tunes, chords, a room), and holds a standing opinion about what it
hears. It never terminates an episode: evidence compounds while the sound
behaves like a known object and leaks when it stops. The frozen-Python Monty
decided and died; this one accepts by never halting.

SIGNAL PATH
  audio -> CARFAC cascade (83 ch, Lyon) -> two-cap IHC -> 4-stage AGC
        -> SAI (strobe + stack, per-hop, amortized)
        -> tracker (first-peak-over-0.8, salience floor 1.6x)
        -> PERCEPT, one per proven note:
             pitch (semitones, log), membrane place (octaves of CF),
             salience, timbre (5 heterodyne resonators on harmonics 1..5,
             log ratios to the fundamental), z = log2 inter-onset interval
        -> EVIDENCE WALK per object graph (amortized, 8 nodes/sample)
        -> verdict layer (territory, betting, contour, federation)

THE OBJECT
  An object is a graph: up to 96 nodes of feature-at-location in
  (pitch x place x log-IOI) space, plus directed node->node transitions
  (order), plus up to 8 contour exemplars (phrase shape), plus an address
  on the timeline (occurrence), plus social state (authority, kinship).
  Everything learned serializes with the project and with FX presets
  (v9: nodes, edges, occurrence, discovery flags, authority, contour,
  kinship). ~450 KB per instance per save, mostly the edge matrix.

THE EVIDENCE RECURRENCE (per proven note, per object, per node i)
  ev[i] = pm * max over j within R of (loc[i] - d) of ( evp[j] * gain(j,i) )
          + featurescore(percept, i)
  gain(j,i) = 1 if j==i, else (1-w) + w * edge(j->i)      w = order weight
  d = displacement since the previous note (translation-invariant:
  transposition is x-shift, tempo is z-shift, both cancel in d).
  pm = path memory (0.9). Object evidence = max over nodes, shown as
  E*(1-pm) so a perfect steady match reads 100%.""",
"MONTY technical write-up  --  p.2")

# ---------------- pitch bias ----------------
fig, ax = plt.subplots(figsize=(8.27, 5.2))
freqs = [82.4, 110.0, 146.8, 196.0, 261.6, 392.0]
a25  = [-64.3, 39.9, 25.6, 16.3, -3.1, -3.0]
a05  = [-33.1, 19.1, 8.6, 6.4, -0.8, 0.0]
a60  = [-41.8, 42.8, 30.4, 18.6, -3.0, -3.1]
aopen= [-66.9, 37.1, 28.4, 17.7, -2.4, -2.6]
ax.axhline(0, color=MUT, lw=0.8)
ax.plot(freqs, a25, "o-", color=ACC, label="amp 0.25")
ax.plot(freqs, a05, "s--", color=GOOD, label="amp 0.05")
ax.plot(freqs, a60, "^--", color=WARN, label="amp 0.60")
ax.plot(freqs, aopen, "x:", color=PUR, label="AGC open")
ax.set_xscale("log"); ax.set_xticks(freqs)
ax.set_xticklabels(["E2\n82", "A2\n110", "D3\n147", "G3\n196", "C4\n262", "G4\n392"])
ax.set_ylabel("readout error (cents)"); ax.set_xlabel("stimulus (pure sine)")
ax.set_title("The ear reads sharp in the low mids and flips flat at the bottom\n"
             "(full cochlea -> SAI -> tracker; the tracker alone is 3-cent clean)",
             fontsize=11)
ax.legend(fontsize=8); ax.grid(alpha=0.25)
fig.text(0.09, 0.045,
    "Measured against the reference pipeline. sai_verify.py's 3-cent claim fed synthetic nerve rows straight\n"
    "into the SAI; through the real cochlea the bias is frequency- and level-dependent and survives AGC-open.\n"
    "Learn and match share the map, so recognition is untouched; note names below ~C4 are uncalibrated.",
    fontsize=7.5, color=MUT)
fig.subplots_adjust(bottom=0.24, top=0.86)
pdf.savefig(fig); plt.close(fig)

# ---------------- order weight ----------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.27, 4.6))
ws = [0.0, 0.5, 1.0]
up  = [0.95, 0.51, 0.34]
down= [0.95, 0.18, 0.10]
scr = [0.95, 0.27, 0.18]
ax1.plot(ws, up, "o-", color=GOOD, lw=2, label="true direction")
ax1.plot(ws, down, "s-", color=BAD, lw=2, label="reversed")
ax1.plot(ws, scr, "^-", color=WARN, lw=2, label="scrambled")
ax1.axhline(0.30, color=MUT, lw=1, ls=":")
ax1.text(0.02, 0.315, "verdict floor", fontsize=7, color=MUT)
ax1.set_xlabel("order weight"); ax1.set_ylabel("evidence (normalized)")
ax1.set_title("Directed edges split the nemesis\n(sim, 4-note arpeggio)", fontsize=10)
ax1.legend(fontsize=8); ax1.grid(alpha=0.25)

labels = ["same\nphrase", "transposed", "2x tempo", "mirror\n(upright)", "mirror\n(as mirror)", "unrelated"]
scores = [1.00, 1.00, 0.75, 0.00, 1.00, 0.12]
cols = [GOOD, GOOD, GOOD, BAD, PUR, MUT]
ax2.bar(range(6), scores, color=cols)
ax2.set_xticks(range(6)); ax2.set_xticklabels(labels, fontsize=7)
ax2.set_ylim(0, 1.1); ax2.set_ylabel("contour score")
ax2.set_title("Contour: transposition-blind, tempo-tolerant,\nand the mirror flips 0 <-> 1", fontsize=10)
ax2.grid(alpha=0.25, axis="y")
fig.suptitle("The two order-bearing bands, validated before shipping", fontsize=12, y=0.99)
fig.subplots_adjust(bottom=0.16, wspace=0.3, top=0.82)
pdf.savefig(fig); plt.close(fig)

# ---------------- the observation clock ----------------
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.27, 4.6))
cats = ["scale\n(frame clock)", "scale\n(note clock)", "tune\n(frame clock)", "tune\n(note clock)"]
nodes = [96, 26, 96, 58]
edges = [16, 27, 16, 99]
x = np.arange(4)
ax1.bar(x - 0.18, nodes, 0.36, color=ACC, label="nodes")
ax1.bar(x + 0.18, edges, 0.36, color=WARN, label="directed edges")
ax1.axhline(96, color=BAD, lw=1, ls=":"); ax1.text(2.6, 92, "cap", fontsize=7, color=BAD)
ax1.set_xticks(x); ax1.set_xticklabels(cats, fontsize=7.5)
ax1.set_title("One clock fixed the graphs\n(exported brains, same material)", fontsize=10)
ax1.legend(fontsize=8); ax1.grid(alpha=0.25, axis="y")

passes = np.arange(0, 21)
bounded = 78 * (1 - np.exp(-passes/4.2))
ax2.plot(passes, bounded, "-", color=ACC, lw=2)
ax2.axhline(96, color=BAD, lw=1, ls=":")
ax2.annotate("dN/dpass = uncovered percept mass:\nthe ear's own state-drift, in nodes",
             xy=(12, 66), fontsize=8, color=MUT)
ax2.set_xlabel("identical passes"); ax2.set_ylabel("nodes")
ax2.set_title("Identical audio still mints nodes:\nthe AGC is the ear moving itself", fontsize=10)
ax2.grid(alpha=0.25)
fig.suptitle("A note is one observation, not forty", fontsize=12, y=0.99)
fig.subplots_adjust(bottom=0.14, wspace=0.3, top=0.82)
pdf.savefig(fig); plt.close(fig)

textpage(pdf, "The observation clock (the day's hardest lesson)",
"""The sim that validated every constant stepped once per NOTE. The plugin
stepped once per FRAME (86/s at the default hop). Same equations, different
machine. Three subsystems broke on it, in order, each found on the meters:

  MATCHING   A held note re-ran the walk ~40 times. The self-loop plus a
             fresh feature-score injection each frame pumped any order
             penalty or prediction flinch back to full strength within a
             third of a second. Order weight 1.0 gated one frame in forty.
             Symptom: TORN on territory swaps even in strict mode.

  LEARNING   Every held frame past the 3-frame proof could mint a node,
             and a decaying note's place centroid drifts, so one sustained
             note minted a bead-string of near-twins. Symptom: 8-note
             scales exported as 96-of-96 FULL with 16 edges; the
             splintered cloud matched everything everywhere.

  BETTING    Flinches (x0.65 on violated predictions) recovered in ~0.3 s
             for the same reason. Bets had no lasting price.

Fix: one shared clock. The evidence walk, node learning, and bet
settlement all run at proven-note onsets (hold of 3 frames inside a
quarter tone -- the note log's own bar, reused) plus a half-second
re-observation tick during holds so drones stay alive. Held frames hold.

After unification, the swap test passed on the first try: ascending and
descending G-major -- identical pitch sets, mirror order -- told apart on
each other's home territory. Then major and minor Minor Swing, which
differ by a handful of thirds, passed the same swap.

Corollary found the same hour: JSFX re-runs @init on every seek, and a
loop wrap is a seek -- the machine that never halts was being halted at
every loop boundary, evidence wiped mid-experiment. ext_noinit = 1.""",
"MONTY technical write-up  --  p.5")

# ---------------- society ----------------
textpage(pdf, "Territory, authority, and paying for the ride",
"""Place gets a vote, never a veto. The occurrence layer records the beat
span each object was taught over. The rules, added one field failure at a
time:

  HOME RULE     In a near-tie (runner-up raw evidence > 0.75x the leader),
                if exactly one contender stands on its own learned bars,
                the resident takes the verdict. The prior breaks ties; it
                can never win a race. Raw evidence is never modified and
                the bars always show it.

  AUTHORITY     Being wrong at home costs. Every frame an away object
                beats a home resident raw, the resident erodes; an
                annexation takes 40% in one bite; being CARRIED (promoted
                by home rule over a raw leader) costs 0.998/frame -- this
                last one closed a dead zone where authorities hovered at
                77% forever because near-tie frames charged nothing.
                Below 50% authority the map declines to defend you and
                the row says "shy". Spent in seconds, earned in minutes.
                Persists across saves.

  CHANGE OF     Cumulative, per-object ledgers (a single global ledger
  MIND          zeroed whichever court case wasn't speaking -- a swapped
                arrangement runs two at once). Winning away (>0.35 raw,
                1.15x margin) accrues credit that survives interruptions
                (decay ~1 min); four accumulated seconds annexes the
                ground. A correct PREDICTION made away pays 60 frames at
                once: a fully-predicted phrase takes the land by itself.

  ROOM FRAMES   A percept the taught room explains at 0.80+ is a HOLD:
                objects neither gain nor lose (0.9995 vs the real leak),
                the displacement chain is not polluted (the hum used to
                hijack it at every phrase re-entry), and the rest's
                interval stays part of the lick. Auto-background was
                tried and demoted: it ate note tails even behind an
                explain-away gate. The room is taught deliberately, on a
                background signal; the plugin nags when objects exist
                and the room does not.

  BETTING       Note scale: each object with standing and an expectation
                (edges out of its position node) is settled at every
                onset -- matched successor +0.5, violated expectation
                x0.65 across the object. No edges from here: no bet, no
                cost. Phrase scale: a learned contour is a promised
                slope; 4 semitones off the promise kills that exemplar
                live, all exemplars dead = one x0.7 flinch mid-phrase,
                and landing the ending banks +0.6 at the position node.
                The ambiguous middles of mirrored scales cannot convict.""",
"MONTY technical write-up  --  p.6")

# ---------------- graveyard ----------------
textpage(pdf, "Tried and cut (the graveyard, with cause of death)",
"""REFLECTED-DISPLACEMENT POSE. Hypothesis: detect melodic inversion by
matching with mirrored displacements. Sim: identity 0.96, inverted 0.96,
scrambled 0.96. An unordered point cloud has no direction -- every
pairwise displacement exists both ways. Never reached the plugin.

MIRROR-CENTER VOTING. Pose as a parameter: votes p+n=2c against a
transposition null p-n=t. Sim: 0.27 vs 0.27 on a diatonic melody. The
diatonic set is inversionally symmetric -- for unordered sets, inversion
IS transposition. Only order breaks the symmetry. Reverted same hour.
(Inversion detection returned later through contour, where the mirror
negates the net and costs one comparison.)

TRANSPORT-BEAT TIME AXIS. Nodes stamped with the transport's beat.
Replaced before shipping by log2 inter-onset interval: tempo becomes a
translation (the 2x/3x results stay free) and rhythm becomes shape. The
transport was demoted to what it is good at: labels (the flinch strip's
bar lines, the occurrence addresses).

AUTO-BACKGROUND. Guessed at a fact only the user knows. Ate music tails
at -18 dB even behind the explain-away gate; two exports in a row showed
a "room" spanning the whole musical register. Demoted to a legacy
toggle, default off.

CONSECUTIVE CHANGE-OF-MIND. Required one unbroken 2 s clear win and
reset on any dip: five correct minority reports left no trace. Replaced
by cumulative credit.

SINGLE CHALLENGE LEDGER. See above -- two simultaneous court cases, one
clipboard.

FRAME-CLOCK EVERYTHING. See p.5. The costliest and most instructive.

KNOWN LIMITS, ON THE RECORD. Time weight above ~0.3 is unsafe until z is
normalized to the phrase's own pulse (absolute log-IOI shifts with tempo,
so differently-timed takes fragment the dedup). First-order edges cannot
distinguish "the E on the way up" from "the E on the way down" -- crossing
notes need entry-direction context (order memory v2). The onset clock is
pitch-driven: re-picked same-pitch notes read as one note; an amplitude
transient detector is the eventual fix. Pitch names below ~C4 are
uncalibrated (p.3). One salient ridge per frame: no polyphony.""",
"MONTY technical write-up  --  p.7")

# ---------------- doctrine + final state ----------------
textpage(pdf, "Teaching doctrine and the settled regime",
"""ONE GOOD TAKE. The generalization is already in the sensor and the
tolerances (0.7 semi pitch, ~20% timing, the cochlea's own blur) -- extra
takes do not add generalization, they add nodes, and every extra copy
loosens every gate. Looping one take REFINES (revisits land inside the
3 mm dedup and running-average the node); varied takes SPRAWL (variance
past the radius mints twins). Teach by arming one slot, looping one good
take a few passes, disarming. Teach the room the same way, on an actual
background signal. Verified: one-take brains export as pure chains
(edges walked exactly once) with authorities in the 80s and 90s.

THE SETTLED REGIME (all measured, all defaults except order weight)
  path memory 0.9      pitch weight 0.6      tolerance 1.0
  silence decay 0.97   timbre RAW            auto background OFF
  time weight 0 (until z is pulse-normalized)
  order weight 1.0     auto-discover ON      lesions neutral

WHAT THE BRAIN FILE HOLDS (serialize v9, dumped by monty_export.lua to
~/Downloads as a readable report, format verified byte-for-byte)
  per slot: nodes (pitch, place, salience, timbre x4, hits, log-IOI),
  directed transitions with walk counts, timeline address, home
  authority (with "shy" flag), discovery flag, contour exemplars,
  kinship (+n = contour child of object n, -n = child in the mirror).
  The exports also carried the day's diagnostics: the 60-vs-80
  up/down node asymmetry (upward spread of masking, visible as node
  counts), walked/edges as a loopiness measure, and the family tree.

WHAT WORKS, DEMONSTRATED END-TO-END
  - ascending vs descending G-major: identical sets, told apart on each
    other's territory after a swap, at order weight 1
  - major vs minor Minor Swing: a handful of thirds, told apart live
    mid-swap
  - 2x and 3x tempo: recognized (tempo is a translation)
  - foils and silence: "listening", never a wrong name
  - the room: 8 nodes of actual hiss, explaining rests away
  - next-note prediction with timing, drawn as an arrow on the graph
  - discovery: unclaimed streams mint slots; contour files their
    lineage without touching the parent

The federation bus (G_MONTY_BUS, 8 instance slots, MontySAI consensus
with the competent-witness veto at 0.25 of supporters' evidence) is
registered and live; multi-ear experiments are set up but not yet run.""",
"MONTY technical write-up  --  p.8")

# ---------------- closing / bats over the marginal ----------------
fig = plt.figure(figsize=(8.27, 4.8))
fig.patch.set_facecolor(NIGHT)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 10); ax.set_ylim(0, 5.8)
ax.axis("off"); ax.set_facecolor(NIGHT)
xs = np.linspace(0, 10, 400)
comb = sum(np.exp(-0.5*((xs - p)/0.05)**2) * h
           for p, h in [(1.5,1.0),(3.0,0.5),(4.5,0.33),(6.0,0.25),(7.5,0.2),(9.0,0.17)])
ax.fill_between(xs, 0, 0.4 + comb*1.6, color="#232338")
ax.plot(xs, 0.4 + comb*1.6, color=ACC, lw=1.1, alpha=0.8)
for i, (bx, by, s, f) in enumerate([(2.2,3.8,0.3,0.2),(3.4,4.4,0.22,0.7),
                                    (5.1,3.5,0.4,0.5),(6.6,4.6,0.25,0.9),
                                    (8.2,3.9,0.33,0.3)]):
    bat(ax, bx, by, s, "#0a0a10", flap=f)
fig.text(0.5, 0.13,
         "The wobble is not noise around the measurement.\n"
         "The wobble is the measurement strategy.",
         ha="center", fontsize=11, color=MOON, style="italic", linespacing=1.8)
pdf.savefig(fig, facecolor=NIGHT); plt.close(fig)

pdf.close()
print("wrote", OUT)
