-- monty_export.lua -- dump MONTY's brain to ~/Downloads
--
-- Finds every lms_monty.jsfx instance in the project (tracks + master),
-- pulls its serialized graphs straight out of the track chunk (the
-- <JS_SER block: base64 of 32-bit floats, verified against a saved
-- project byte for byte), and writes a readable report:
-- ~/Downloads/monty_brain_YYYYMMDD_HHMMSS.md
--
-- The graphs are the brain; live evidence is the moment and is not
-- serialized, so it is not here. Config comes from the sliders via
-- TrackFX_GetParam, so the report states the regime the brain was
-- read under (tolerances, lesions, timbre source) next to the brain
-- itself -- a graph without its regime is half a fact.
--
-- Reading the chunk asks the FX to serialize LIVE, so the report is of
-- the brain as it stands this second -- no project save needed.

local NOBJ_V1, NOBJ_V2 = 8, 9
local NMAX = 96
local BG = 9                       -- 1-based slot index of the room

-- ---- helpers ---------------------------------------------------------------

local B64 = {}
do
  local chars = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
  for i = 1, 64 do B64[chars:sub(i, i)] = i - 1 end
end

local function b64decode(s)
  s = s:gsub("[^%w%+%/%=]", "")
  local out, n, bits = {}, 0, 0
  for c in s:gmatch(".") do
    if c ~= "=" then
      local v = B64[c]
      if v then
        n = n * 64 + v
        bits = bits + 6
        if bits >= 8 then
          bits = bits - 8
          out[#out + 1] = string.char(math.floor(n / 2 ^ bits) % 256)
          n = n % 2 ^ bits   -- keep the accumulator small: without this
                             -- it passes 2^53 after ~9 chars and every
                             -- byte after the first few is noise
        end
      end
    end
  end
  return table.concat(out)
end

local NOTES = { "C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B" }

local function note_name(m)
  local n = math.floor(m + 0.5)
  local cents = math.floor((m - n) * 100 + 0.5)
  local name = NOTES[(n % 12) + 1] .. tostring(math.floor(n / 12) - 1)
  if cents ~= 0 then
    name = name .. string.format(" %+dc", cents)
  end
  return name
end

local function hz(place_oct) return 2 ^ place_oct end

-- ---- find MONTY and its serialized block -----------------------------------

local function chunk_brains(chunk)
  -- every lms_monty JS block in this chunk, in order, with its base64
  local brains = {}
  local pos = 1
  while true do
    local a = chunk:find('<JS "?[^"\n]*lms_monty', pos)
    if not a then break end
    local b = chunk:find("<JS_SER\n", a)
    if not b then break end
    local c = chunk:find("\n%s*>", b)
    local blob = chunk:sub(b + 8, c)
    brains[#brains + 1] = b64decode(blob)
    pos = c
  end
  return brains
end

local function parse_brain(raw)
  local floats, p = {}, 1
  while p + 3 <= #raw do
    floats[#floats + 1] = string.unpack("<f", raw, p)
    p = p + 4
  end
  local ver = math.floor(floats[1] + 0.5)
  local nobj = ver == 1 and NOBJ_V1 or NOBJ_V2
  local stride = ver >= 3 and 9 or 8      -- v3 added z (log2 IOI seconds)
  -- v4 appends the occurrence memory after the node block: 3 per slot
  if ver < 1 or ver > 15 then return nil, ver end
  local brain = { ver = ver, slots = {} }
  local base = 1 + nobj
  for ob = 1, nobj do
    local count = math.floor(floats[1 + ob] + 0.5)
    count = math.max(0, math.min(count, NMAX))
    local nodes = {}
    for i = 1, count do
      local o = base + ((ob - 1) * NMAX + (i - 1)) * stride
      nodes[i] = {
        m     = floats[o + 1],
        place = floats[o + 2],
        sal   = floats[o + 3],
        tim   = { floats[o + 4], floats[o + 5], floats[o + 6], floats[o + 7] },
        hits  = floats[o + 8],
        z     = stride == 9 and floats[o + 9] or nil,
      }
    end
    brain.slots[ob] = nodes
  end
  if ver >= 4 then
    local ob0 = base + nobj * NMAX * stride
    brain.occ = {}
    for ob = 1, nobj do
      local o = ob0 + (ob - 1) * 3
      brain.occ[ob] = { n = floats[o + 1], lo = floats[o + 2], hi = floats[o + 3] }
    end
    if ver >= 5 then
      brain.disc = {}
      for ob = 1, nobj do
        brain.disc[ob] = (floats[ob0 + nobj * 3 + ob] or 0) > 0
      end
    end
    if ver >= 6 then
      -- order memory: count each slot's directed transitions
      local e0 = ob0 + nobj * 3 + nobj
      brain.edges = {}
      for ob = 1, nobj do
        local cnt, walked = 0, 0
        local base = e0 + (ob - 1) * NMAX * NMAX
        for k = 1, NMAX * NMAX do
          local v = floats[base + k] or 0
          if v > 0 then cnt = cnt + 1; walked = walked + v end
        end
        brain.edges[ob] = { n = cnt, walked = walked }
      end
      if ver >= 7 then
        brain.auth = {}
        local a0 = e0 + nobj * NMAX * NMAX
        for ob = 1, nobj do brain.auth[ob] = floats[a0 + ob] or 1 end
        if ver >= 9 then
          local k0 = a0 + nobj + nobj + nobj * 8 * 5   -- past auth, cexn, cex
          brain.kin = {}
          for ob = 1, nobj do brain.kin[ob] = floats[k0 + ob] or 0 end
          if ver >= 10 then
            local b0 = k0 + nobj
            brain.bars = {}
            for ob = 1, nobj do brain.bars[ob] = 0 end
            for bar = 0, 1023 do
              local bm, bo = 0, -1
              for ob = 1, nobj do
                local v = floats[b0 + bar * nobj + ob] or 0
                if v > bm then bm = v; bo = ob end
              end
              if bm >= 30 then brain.bars[bo] = brain.bars[bo] + 1 end
            end
          end
        end
      end
    end
  end
  return brain
end

local function ioi_str(z)
  -- z is log2 of the inter-onset interval RELATIVE TO THE RUNNING
  -- PULSE (not seconds -- pulse-normalized so tempo cancels); -100 =
  -- timeless. 1.0x is on the beat, >1 is a long note, <1 is a fast one.
  if not z or z < -50 then return "   -  " end
  return string.format("%4.2fx", 2 ^ z)
end

-- MONTY 2 removed sliders 16-20 (lesions), so REAPER compacted the
-- parameter list: sliders 21+ shifted DOWN 5 positions. The value is
-- {slider name, its current param index}.
local SLIDER_NAMES = {
  [11] = { "path memory", 10 }, [12] = { "pitch weight", 11 },
  [13] = { "tolerance", 12 },   [14] = { "silence decay", 13 },
  [21] = { "timbre source (0 raw / 1 ear)", 15 },
  [22] = { "auto background", 16 },
  [23] = { "time weight (log-IOI axis)", 17 },
  [24] = { "auto-discover", 18 }, [25] = { "order weight", 19 },
  [26] = { "attend to slot", 20 },
}

-- ---- report ----------------------------------------------------------------

local function slot_section(out, ob, nodes, ver, disc)
  local label = (ver >= 2 and ob == BG) and "BG (the room)" or ("OBJECT " .. ob)
  if disc then label = label .. " (self-discovered)" end
  if #nodes == 0 then return end
  local mmin, mmax, pmin, pmax = math.huge, -math.huge, math.huge, -math.huge
  local sal, hits = 0, 0
  for _, nd in ipairs(nodes) do
    mmin = math.min(mmin, nd.m); mmax = math.max(mmax, nd.m)
    pmin = math.min(pmin, nd.place); pmax = math.max(pmax, nd.place)
    sal = sal + nd.sal; hits = hits + nd.hits
  end
  out[#out + 1] = string.format(
    "\n## %s -- %d nodes%s\n", label, #nodes,
    #nodes >= NMAX and "  (FULL: at cap; new held notes evict the least-visited node)" or "")
  out[#out + 1] = string.format(
    "pitch %s .. %s | place %.0f .. %.0f Hz | mean salience %.2f | %d percepts absorbed\n",
    note_name(mmin), note_name(mmax), hz(pmin), hz(pmax), sal / #nodes, math.floor(hits + 0.5))

  local by_hits = {}
  for i, nd in ipairs(nodes) do by_hits[i] = nd end
  table.sort(by_hits, function(a, b) return a.hits > b.hits end)
  out[#out + 1] = "most-visited nodes:\n"
  for i = 1, math.min(5, #by_hits) do
    local nd = by_hits[i]
    out[#out + 1] = string.format(
      "  %-10s place %6.0f Hz  sal %5.2f  ioi %s  timbre % .2f % .2f % .2f % .2f  hits %d\n",
      note_name(nd.m), hz(nd.place), nd.sal, ioi_str(nd.z),
      nd.tim[1], nd.tim[2], nd.tim[3], nd.tim[4], math.floor(nd.hits + 0.5))
  end

  out[#out + 1] = "\nall nodes (pitch_semis, place_oct, salience, t2, t3, t4, t5, hits, z_log2_ioi):\n```\n"
  for _, nd in ipairs(nodes) do
    out[#out + 1] = string.format("%.3f, %.3f, %.3f, %.3f, %.3f, %.3f, %.3f, %d, %s\n",
      nd.m, nd.place, nd.sal, nd.tim[1], nd.tim[2], nd.tim[3], nd.tim[4],
      math.floor(nd.hits + 0.5), nd.z and string.format("%.3f", nd.z) or "-")
  end
  out[#out + 1] = "```\n"
end

local function export()
  local out = {}
  local _, projfn = reaper.EnumProjects(-1, "")
  out[#out + 1] = "# MONTY brain state\n"
  out[#out + 1] = os.date("exported %Y-%m-%d %H:%M:%S") ..
                  "  |  project: " .. (projfn ~= "" and projfn or "(unsaved)") .. "\n"

  local found = 0
  local ntr = reaper.CountTracks(0)
  for t = -1, ntr - 1 do
    local tr = t == -1 and reaper.GetMasterTrack(0) or reaper.GetTrack(0, t)
    local nfx = reaper.TrackFX_GetCount(tr)
    local has_monty = false
    for fx = 0, nfx - 1 do
      local _, fxname = reaper.TrackFX_GetFXName(tr, fx, "")
      if fxname:lower():find("monty") then has_monty = true end
    end
    if has_monty then
      local _, chunk = reaper.GetTrackStateChunk(tr, "", false)
      local brains = chunk_brains(chunk)
      local bi = 0
      for fx = 0, nfx - 1 do
        local _, fxname = reaper.TrackFX_GetFXName(tr, fx, "")
        if fxname:lower():find("monty") then
          bi = bi + 1
          found = found + 1
          local _, trname = reaper.GetTrackName(tr)
          if t == -1 then trname = "MASTER" end
          out[#out + 1] = string.format("\n---\n\n# instance %d -- track: %s\n", found, trname)

          out[#out + 1] = "\nregime (the brain means nothing without it):\n```\n"
          for si = 11, 26 do
            local sn = SLIDER_NAMES[si]
            if sn then
              local v = reaper.TrackFX_GetParam(tr, fx, sn[2])
              out[#out + 1] = string.format("%-40s %g\n", sn[1], v)
            end
          end
          out[#out + 1] = "```\n"

          local raw = brains[bi]
          if raw then
            local brain, badver = parse_brain(raw)
            if brain then
              out[#out + 1] = string.format("serialize v%d\n", brain.ver)
              local any = false
              for ob, nodes in ipairs(brain.slots) do
                if #nodes > 0 then any = true end
                slot_section(out, ob, nodes, brain.ver, brain.disc and brain.disc[ob])
                local oc = brain.occ and brain.occ[ob]
                if oc and oc.n > 0 and #nodes > 0 then
                  out[#out + 1] = string.format(
                    "learned on the timeline at beats %.1f .. %.1f\n", oc.lo, oc.hi)
                end
                local eg = brain.edges and brain.edges[ob]
                if eg and eg.n > 0 then
                  out[#out + 1] = string.format(
                    "order memory: %d directed transitions, walked %d times\n",
                    eg.n, math.floor(eg.walked + 0.5))
                end
                local br = brain.bars and brain.bars[ob]
                if br and br > 0 then
                  out[#out + 1] = string.format(
                    "territory: owns %d bar%s of the arrangement\n",
                    br, br == 1 and "" or "s")
                end
                local kn = brain.kin and brain.kin[ob]
                if kn and kn ~= 0 then
                  out[#out + 1] = string.format(
                    "kin: contour child of OBJECT %d%s\n",
                    math.floor(math.abs(kn) + 0.5),
                    kn < 0 and " (in the mirror)" or "")
                end
                local au = brain.auth and brain.auth[ob]
                if au and au < 0.99 and #nodes > 0 then
                  out[#out + 1] = string.format(
                    "home authority: %d%%%s\n", math.floor(au * 100 + 0.5),
                    au < 0.5 and "  (shy: home rule declines it)" or "")
                end
              end
              if not any then out[#out + 1] = "\n(no graphs taught yet)\n" end
            else
              out[#out + 1] = string.format("\n(unknown serialize version %s -- exporter older than plugin?)\n",
                                            tostring(badver))
            end
          else
            out[#out + 1] = "\n(no serialized state found in chunk)\n"
          end
        end
      end
    end
  end

  if found == 0 then
    reaper.MB("No lms_monty instance found in this project.", "MONTY export", 0)
    return
  end

  local path = (os.getenv("HOME") or "") .. "/Downloads/" ..
               os.date("monty_brain_%Y%m%d_%H%M%S.md")
  local f = io.open(path, "w")
  if not f then
    reaper.MB("Could not write " .. path, "MONTY export", 0)
    return
  end
  f:write(table.concat(out))
  f:close()
  reaper.MB("Brain written:\n" .. path, "MONTY export", 0)
end

export()
