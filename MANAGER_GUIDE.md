# LMS Plugin Manager — User Guide

The control plane for the LMS suite. It scans your project for LMS plugins and
gives you one window to link them, meter them, build rigs out of them, and put
them in a room together.

It is a ReaScript, not a plugin. Nothing routes through it and no audio passes
through it — it reads and writes the project, and everything it does you could
have done by hand.

---

## Getting it running

**Requires** [ReaImGui](https://github.com/cfillion/reaimgui), installed via
ReaPack. Without it the script tells you so and exits.

**Install:** Actions → Show Action List → New Action → Load ReaScript →
`scripts/lms_manager.lua`. Bind it to a key or a toolbar button.

The repo is symlinked into REAPER's Effects folder, so edits to the JSFX are
live. The manager script itself is re-read each time you launch the action —
if you change it, close the window and re-run.

---

## The ideas behind it

**Instances.** The manager works from a scan of every LMS plugin in the
project. Tracks you add while it is open are picked up on the next **Rescan**,
which most actions run for you.

**Follow vs. Steal.** Two ways to share settings between instances of the same
plugin, both plain parameter copies — no gmem, no broadcast:

- **Follow** is a live link. A follower keeps matching its leader until you
  clear it. Set it and forget it.
- **Steal** is one-shot. Take another instance's settings once, then go your
  own way. Nothing is linked afterwards.

**Scenes vs. Chains.** Both save real parameter values; the difference is
scope:

| | Scene | Chain |
|---|---|---|
| Covers | The whole project | One track's FX |
| Includes | Names, faders, folders, colours, every plugin | The FX chain only |
| Saved from | Overview | Overview, right-click a track |
| Applied from | Track Setup | Track Setup, or right-click a track |
| Format | `.lms` (JSON) | `.RfxChain` — REAPER's own |

Chains being REAPER's native format means they also appear in REAPER's FX
browser and work with this script closed.

---

## Overview

The map of the project: every track that has LMS plugins on it, and every
plugin on those tracks.

**Top row**

- **Colorize All Tracks** — colours tracks by what is on them.
- **Organize all FX** — reorders every track's chain into signal order:
  generators → gate → pitch → pedals → amp → EQ/saturation → comp → reverb →
  RTW → sends. Plugins sharing a stage keep the order you gave them; anything
  non-LMS is treated as post-amp tone.
- **Save Scene** — name it in the field first. Recall from Track Setup.
- **Add RTW to all tracks** — puts the channel strip on everything.

**Per plugin**

- **Click the name** to open its window.
- **Right-click the name** to bypass or un-bypass it.
- **Amps get a caret** for swapping — delete-and-insert at the same chain
  position, so the rest of the chain keeps its order.

**Per track**

- **Send FX** copies that track's whole chain onto another track, in one step.
  Nothing is saved to disk; use a chain if you want to keep it.
- **Right-click the track name** for:
  - **Organize FX** — signal order, this track only.
  - **Save FX chain as…** — prompts for a name, defaulting to the track's.
    Captures every plugin with every parameter.
  - **Swap to chain…** — replaces this track's FX with a saved chain.
  - **Add chain…** — appends a saved chain to what is already there.

All three chain actions are undoable.

---

## Broadcast

Follow and Steal, grouped by plugin type. Each group lists its instances with
the track each one is on.

- **Follow:** dropdown per instance — pick a leader, or None.
- **Steal:** dropdown per instance — pick who to copy from, once.
- **Clear All Follows** drops every link in the project.

Only types with more than one instance and with parameters worth copying offer
these. A plugin whose parameters encode *where it is* rather than *how it
sounds* is deliberately excluded — copying a Bluhm Send's slot number would
put two sources in one place in the room.

---

## DrumBanger

Live control for the 16-pad sampler.

- Kit and subdivision selection, pattern grid, and pool management.
- **Route N Active Pads** — gives every pad that has data its own track, fed
  from DrumBanger's per-pad outputs.

Routed pads go into a **DRUMBANGER STEMS folder**, not sixteen loose tracks.
That matters downstream: Room Verb hands a slot to each top-level track, so
without the folder your kick and snare would end up standing in different
places in the room and the kit would eat every slot there is. The folder
parent carries the summed kit, and if the DrumBanger track had a Bluhm Send it
moves onto the folder so the kit is heard from one position.

Run it again after adding pads and it routes only the new ones, adopting the
existing folder.

---

## Harmony Map

The song, as the plugin sees it, plus the controls the plugin's own window
does not give you.

- **Song structure** — parts, patterns, repeats, per-section modifiers,
  reorder. Every edit goes to the plugin through its command bus and comes
  back from the plugin's own mirror, so what you see is what it did.
- **Prev / Hold / Next** — travel the song a section at a time. Hold latches
  REAPER's repeat over the current section; navigating while held drags the
  loop with you.
- **Sync Markers** — writes one region per section onto the timeline,
  coloured by part type.

**On time signatures.** Sections are measured in bars and placed through
REAPER's measure map, so a project that changes meter partway through still
gets its regions, loop points and section boundaries on the right bar lines.
The manager also publishes that map into gmem so the plugin reads its bar
position from it rather than dividing by whatever meter is under the playhead.

If the manager is not running, the plugin falls back to that division — right
whenever one time signature governs the whole project, which is the only case
it could handle before.

---

## Metering

Reads the analyser inside **Mega Increasinator**. It describes whatever leaves
the track it is on, so the master bus is where it says something about the
mix; the tab offers to put it there if it is missing.

- **Loudness** — integrated (the headline, gated), momentary, short-term, with
  a reset for the integrated reading.
- **Spectrum and density** in and out.

Needs playback running — with the transport stopped there is nothing to read.

---

## Track Setup

Building rigs.

- **Plugin checklist** by category. Select what you want, then either **create
  new tracks** (name and count) or **add to an existing track**. Plugins are
  added in signal-chain order, not the order you ticked them.
- **Saved chains** — every chain you have saved, with:
  - **New track** — makes a track named after the chain and applies it.
  - **Add to selected** — appends the chain to the selected track.
  - **Swap selected** — replaces the selected track's FX with it.
- **Recall scene** — drops a whole saved project shape in. Matching is by
  track name: what exists is updated in place, what is missing is created. So
  it fills an empty project, and re-run on a partial one it completes it
  rather than duplicating.

---

## Room Verb

Puts the band in one room. **Black In Bluhm** as a return, fed by a **Bluhm
Send** on each source.

**Enable Room Verb** builds the whole topology:

- a **ROOM VERB** bus with nothing routed into it,
- Black In Bluhm on that bus at 100% wet, in Band mode,
- a Bluhm Send last in each source track's chain, one slot each,
- a silent (-inf) send from each source to the bus.

**Why it is built this way.** The room is a send/return, not a master insert.
On the master, every source reaches it twice — dry through the mix and again
through its own ring — and eight delayed copies against the original combs.
Here the direct sound is your tracks going to the master as always, and the
bus carries nothing but reverb because its dry path has no input.

The silent send is for **ordering**, not audio. REAPER renders tracks ahead on
separate threads by different amounts, and sources drifting apart is what made
early versions drop reflections. A receive makes the bus depend on its
sources, so the graph keeps them together.

**Audio does not travel through REAPER routing.** The sends publish into
shared ring buffers and the room reads them. There is nothing to wire up.

### Who is in the room

Eight slots, and the tab shows exactly who holds them.

- **Folder children are skipped** — the folder parent already carries the
  group, so sending the children too would put the same signal in the room
  several times. The source rail lists them greyed, saying who carries them.
- **Slots are sticky.** A track holding a slot keeps it; new tracks fill gaps.
  Adding a track no longer reshuffles everyone's position.
- **Click × on any track** to keep it out of the room, and **+** to put it
  back. That decision is stored in the project, so it survives a reload and
  neither Enable nor Send New Tracks will override it.

**Buttons:** *Send New Tracks* re-walks the list and seats anyone new,
disturbing nobody already placed. *Strip All Sends* deletes every Bluhm Send
in the project, including ones on folder children that setup skips — follow it
with Enable for a clean start.

### The plan

Drag sources and the mic around the room directly. Everything drawn is read
from the room itself — its geometry, where it has put each source, how loud
each is arriving — rather than from what the manager assumes.

A fresh room defaults to **big and round**: twelve walls at equal width and
depth, which inscribes the polygon in a circle and leaves no parallel surfaces
to flutter between.

### "Limiting X dB"

The room has a true-peak brick wall on its wet path. Past a decibel or two,
that reading is telling you something about routing rather than about reverb.

The room's level normalisation assumes sources are independent of each other.
A drum kit split into stems is the opposite — kick, snare and overheads all
peak on the same downbeat — so they stack up far more than the maths expects.
If it is limiting hard, look at how many correlated sources you are sending
in, not at the reverb settings. Sending the kit through one folder instead of
as separate stems is usually the whole fix.

---

## Where it puts things

| What | Where |
|---|---|
| Scenes | `<REAPER resource>/Data/LMS Scenes/*.lms` |
| Chains | `<REAPER resource>/FXChains/LMS/*.RfxChain` |
| Overlays | `<REAPER resource>/Data/` |
| Track exclusions | In the project file, per track |

---

## When something looks wrong

**A plugin is missing from the manager.** Hit Rescan. If it still does not
appear, the JSFX is not being resolved by name — check it loads in REAPER at
all.

**"The room is not reporting its geometry."** Black In Bluhm has not
recompiled since the include changed. Restart REAPER.

**"X is on slot N and the room cannot hear it."** The send exists but nothing
is arriving — usually a bypassed send, or one on a folder child that setup
skips and therefore never renumbers. Strip All Sends, then Enable.

**"Slot N is claimed by M sends."** Two sends are writing the same ring over
each other. Strip All Sends, then Enable.

**Markers do not line up with what plays.** Press Sync Markers again — they
are written on demand, not continuously, so they reflect the song as it was
when you last asked.

**The window will not open after an edit.** If you have been editing
`lms_manager.lua`, check it compiles. The file sits near Lua's hard limit of
200 local variables in the main chunk, and going over it fails to load with a
message that reads like a syntax error. Group new helpers onto a table
(`local thing = {}`, then `function thing.do_it()`) or wrap a whole subsystem
in `local X = (function() ... end)()`, which spends one slot no matter how big
it grows. `SCENES` and `CHAINS` are both built that way.
