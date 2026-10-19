**LMS Plugins offered at our leisure to you for non-commercial use, under the understanding that it will not be ported as-is to any other DAW. I will update these as I like: if you don't like it, fork it. Always looking for math help.**

### https://lmsband.github.io/LMS

---

# NOTICE: THEY ARE TRYING TO STEAL YOUR COMPUTER
### INSTALL LINUX NOW

Never in my life as a wannabe hacker / computer guy / audio engineer / photographer / editor / robot builder have I ever seen anything like this. Right now, the people that used to sell us computers have decided they would rather keep all the computers to themselves. They want to stop you from owning your data, as we have known for years, but now they are coming for your autonomy, your mother fucking compute. Normal broke-ass kids like me couldn't afford a stick of ram anymore, or crack a plugin, or even own one in many cases. Subscription based, constantly hounded for your iLok, an internet connection, a demand to know who the fuck you are and if you are AUTHORIZED to use this software. Our computers waste countless cycles proving to the bank that we have indeed paid our Slate or Adobe subscriptions and can finish our project today. And now they want to put all the compute in the cloud so they can charge you for every turn of the knob, every SQL query, and access to photos of your loved ones. 

What if I told you the algorithms of all our favorite audio and visual editing software were decades old, that the only thing proprietary about any of it is the UI? A mathematical model is a truth about the world, not a copyrightable product. Our digital products are all Turing machines replicating our favorite physical machines, with math. Until now, this was difficult to access. But by stealing all of our compute and IP and building a 300 billion dollar moron, THEY have given us the key to exiting their whole fucked up world. 

AI sucks. But if you suck at computers, it is better than you, and you can use it to install Linux on your home machines. Don’t bother googling if it's going to be difficult to use your old stuff. You don't need it, and figuring it out with janky work arounds sucks ass. There’s some good Linux native stuff out there, but you can build your own shit. Get VS Code, pick an in-console agent, and tell it to start making you Reaper only JS plugins built around well-known circuitry or workflows. Tell it to make you a Python app that can import and organize your photos, and use machine learning to get rid of the accidental shutters. This stuff is free information for the world, math, gathered by science and packaged up for free use by anyone. Believe in yourself. You do not have to stay a slave to these pieces of shit. They created a monster that can be used against them and you would be stupid not to do it.

I remember a day when we used to own our tools. In some cases, it's still true today. Laguna isn't coming after me every month to hound me for cash… I bought that table saw, fair and square, and now I'm on my own with it and they can't say shit about what I choose to do with it. All audio and visual gear used to be like this, too. It's important for you to know that if you are not old enough to remember. 

I have been working on developing open source, Linux only software to replicate our favorite tools for editing photos and recording music. If anyone is interested in helping to contribute, or needs any help with taking your computer back from THEM, feel free to contact me.

https://github.com/LMSBAND
https://instagram.com/LMSSKABAND

---

## LMS Plugin Suite — Install Guide

Free, open source mixing tools for REAPER. 11 density-aware amp sims, 4 synths (two with a cochlea for a filter), physical room modeler, opto compressor, drum machine, pitch correction, smart gate, pitch detection, and more — all sharing one DSP kernel. Works on Linux, Mac, and Windows.

### What's included

**Amp Sims (11)**
| Plugin | What it does |
|--------|-------------|
| `lms_oj95_v2.jsfx` | OJ 95 — this is one killer amp |
| `lms_bottom_feeder_v2.jsfx` | Bottom Feeder — tweed bass, spring, trem, echo |
| `lms_ol_reliable_v2.jsfx` | Ol Reliable — EL84 Class A, spring, trem, echo |
| `lms_frenchie_v2.jsfx` | The Frenchie — 5W Class A, spring, tremolo |
| `lms_fridge_v2.jsfx` | The Fridge — all-tube bass, Crushinator, spring, trem, echo |
| `lms_area51_v2.jsfx` | Area 50/51 — the tone is out there..., noise gate, spring, trem, echo |
| `lms_trsob_v2.jsfx` | The TRSOB — high-gain rectifier, 3 channels, noise gate, spring, trem, echo |
| `lms_punk_idol_v2.jsfx` | Punk Idol — British crunch, spring, trem, echo |
| `lms_twins_v2.jsfx` | The Twins — dual American clean, spring, trem, echo |
| `lms_nightmare_v2.jsfx` | The Fucking Nightmare — hybrid bass, spring, trem, echo |
| `lms_tomasteknik_v2.jsfx` | TOMASTEKNIK — all-tube bass + OD, spring, trem, echo |

**Instruments**
| Plugin | What it does |
|--------|-------------|
| `lms_drumbanger.jsfx` | Sample-based drum machine + sequencer |
| `lms_nuug420.jsfx` | NUUG 420 — analog mono synth (ladder filter, unison, chorus, delay) |
| `lms_lil_stinker.jsfx` | Lil Stinker — analog mono/poly synth (ladder filter, Multidrive, 74 presets) |
| `lms_biomoog.jsfx` | BIONUUG — NUUG 420 with Lyon's CARFAC cochlea in place of the ladder (mono) |
| `lms_biomoog_poly.jsfx` | BIONUUG POLY — Lil Stinker with one cochlea for every note, plus tap spread, efferent lag, AGC-loudness routing, dead regions and a second ear |
| `lms_drum_trigger.jsfx` | Audio-to-DrumBanger transient detector |

**Channel Tools**
| Plugin | What it does |
|--------|-------------|
| `lms_rtw.jsfx` | RTW (Reinvents The Wheel) — channel strip (EQ + compression + gate) |
| `lms_traumatizer.jsfx` | KITTY KATS Big Krush — compressor/crusher |
| `lms_silver69.jsfx` | Silver Sixty Nine — density-aware opto compressor |
| `lms_smart_gate.jsfx` | Smart Gate — density-aware noise gate (single + drum mode, cross-mic phase correction) |
| `lms_tube_sat.jsfx` | Tube Saturator — warm/hot/tape/fuzz modes |
| `lms_mega_increasinator.jsfx` | Mega Increasinator — predictive mastering limiter |
| `lms_pitch_detector.jsfx` | Pitch Detector — monophonic YIN pitch tracker (MIDI output) |

**Effects**
| Plugin | What it does |
|--------|-------------|
| `lms_henge.jsfx` | Henge — tape delay with wow/flutter |
| `lms_henge_on_crack.jsfx` | Henge On Crack — tape saturation and coloring |
| `lms_the_space.jsfx` | The Space — physical room modeler (geometry-based acoustics) |
| `lms_faker.jsfx` | The Faker — real-time pitch correction (YIN, vibrato preserve, scale snap) |

**Analysis**
| Plugin | What it does |
|--------|-------------|
| `lms_carfac.jsfx` | CARFAC — Lyon's cochlear cascade as a measuring instrument, with a live cochleagram |
| `lms_sai.jsfx` | CARFAC SAI — the same cochlea, plotted against lag instead of time. A pitched sound stands still as a ridge at 1/f0; noise does not. Audio passes through untouched |

How the cochlear filter works, and why the poly version shares one hair cell: **[BIONUUG.md](BIONUUG.md)**.

**Core**
| Plugin | What it does |
|--------|-------------|
| `lms_core.jsfx-inc` | Shared DSP kernel — **required by all of the above** |

All plugins share state through a common memory bus (gmem). The amp's density tracker broadcasts harmonic content. The compressor reads it. The room reads it. One PR to lms_core makes every plugin in the suite better.

---

### Windows Install (manual)

1. Download or clone this repo
2. Open your REAPER **Effects** folder in Explorer. To find it for certain:
   REAPER → Options → **Show REAPER resource path in explorer/finder**, then
   open `Effects\` inside it.
   *(A normal install is `C:\Users\YourName\AppData\Roaming\REAPER\Effects\`.
   A **portable** install has no `%APPDATA%` folder at all — the resource path
   is wherever `reaper.exe` lives.)*
3. Copy these files into that folder:
   - `lms_core.jsfx-inc` ← **required, do this first**
   - All `lms_*.jsfx` files
4. Copy the `pool/` folder into the **`Data\`** folder of that same resource path
   — not into `Effects\`. DRUMBANGER reads its samples from `Data\pool\`, and
   `shakebot_logo.png` goes there too. Without `Data\pool\` the plugin loads and
   runs but every pad is empty, so it makes no sound.
5. **Restart REAPER.** It scans the Effects folder on launch — new JSFX will not
   appear, and cannot be inserted, until it has.
6. Add any LMS plugin to a track via the FX browser

For DRUMBANGER's sample browser: Actions → Run ReaScript → pick `scripts/drumbanger_service.lua`, check **"Run in background"**

---

### Linux / Mac Install (automatic)

```bash
git clone https://github.com/LMSBAND/LMS.git
cd LMS
chmod +x install.sh
./install.sh
```

Then **restart REAPER** — it scans the Effects folder on launch, and new JSFX
will not show up in the FX browser until it has.

---

### Session Templates (lms_save / lms_load / lms_steal)

Three ReaScripts for saving and transferring your full mixer state between projects:

- **lms_save** — snapshot all track names, faders, and full FX chains to a `.lms` file
- **lms_load** — restore a `.lms` into the current project (matches tracks by name)
- **lms_steal** — pull the mix from any other session into your current project

Install: copy the `scripts/lms_*.lua` files to your REAPER Scripts folder, then find them in Actions → Show Action List → search "LMS".
