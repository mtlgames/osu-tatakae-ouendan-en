-- Debug warp: from a cold boot, wait for the title screen, then make the game switch to any of its screens itself.
--   emu.py ROM --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='intro_s05'" --frames 1200 --sheet
--   scene names: tools/debug/scenes.tsv; what the numbers mean: docs/re/screens.md
--   options, each --var NAME=1: GOD (life bar stays full), FAIL (life bar stays empty: game over)
--   HIT=0..3: every note counts as 300, 100, 50, miss without touching; SPIN=1: the pen keeps circling (spinners)
--   LIFE=n: life bar pinned to n % (low: the sad scenes of a song); NAMECHAR=0x57: the made-up players' names are ten W
--   DIFF=0..3 (easy, normal, hard, extra) and STAGE=0..14 override a scene's difficulty and stage
-- Shot viewer: any movie shots by name, in the game's own player, one after another in one boot:
--   --var "VIEW='s01/OP_01 s05/IN_01x'" [--var HOLD=60] [--var EVERY=30]
--   logs "SHOWN <shot> frame <n>", writes v_<shot>_<frame of the shot>.png (EVERY frames apart, up to HOLD; HOLD=0 plays
--   the whole shot; one shot's own: 's01/OP_01:200') and stops after the last one with "VIEW_DONE <count>".
-- STILLS=30: also a picture every 30 frames from the warp on, s_<frame>.png.
-- scene_states.py passes SCENE_FLAG/SCENE_VAL: a RAM byte, or below 0x1000 an offset into the live screen object
--   (0x8 = low byte of the screen id). SCENE_OK also needs the right screen id and the files in `want` opened.
-- Lua 5.1 (DeSmuME). Addresses are the original ROM's ARM9: a build that moves code must keep these or update them.

local PC_LOOP = 0x02026DA4      -- main loop, r0 = what the current screen's update returned, r5 = screen manager
local PC_OPEN_SHOT = 0x0202CC84 -- r1 = name of the .omv to open
local PC_OPEN_FILE = 0x0207B424 -- r1 = path of any file; the hooks inside the .oml opener (0x020461D8) never fire
local PC_READ_FILE = 0x0207B454 -- r2 = path of a file to read whole
local PATH_BUFFER = 0x0209598C  -- where the picture loader builds that path
local FROM_LIST =0x02046208    -- its return address there
local PC_MAP_PICK = 0x0203BEC0  -- stage map: r0 = 1 opens the card of the stage in the game state
local P_GAME, P_SAVE, P_LINK = 0x0208F58C, 0x02090160, 0x0209667C
local GOTO = 0xE0010000
local LOGO, TITLE, MENU, MAP, LOBBY = 0x1, 0x3, 0x4, 0x7, 0x83

local rb, rd, wb, ww, wd = memory.readbyte, memory.readdword, memory.writebyte, memory.writeword, memory.writedword
local function reg(r) return memory.getregister("arm9." .. r) end
local function cstr(a)
  local t = {}
  for i = 0, 31 do
    local c = rb(a + i)
    if c == 0 then break end
    t[#t + 1] = string.char(c)
  end
  return table.concat(t)
end

-- Scenes -----------------------------------------------------------------------------------------------------------
-- id: screen number. diff, stage (0-14), mode (0 alone, 1 co-op, 2 versus): the game state. clears: stages cleared at
-- diff. score: total score (sets the rank title). done: save bytes 4 = times the story was finished. link: pretend
-- three other players are connected. want: files the screen must open. life: life bar pinned to n %. hits: result
-- counts {300, 100, 50, miss}. pick: open the map's stage card. taps: {frame after arrival, route step, frames held}.
-- from: "title" or "logo" for the few screens the game enters from there (see `path` for the rest). live: the number the
-- screen reports, when not its id. after: the number of a later screen that ends the scene. settle: frames to let it
-- draw once reached (default 200).
local SCENES = {
  title = { id = TITLE, from = "title", settle = 60, want = { "misc/title" } },
  menu = { id = 0x4 },
  options = { id = 0x5 },
  difficulty = { id = 0x6 },
  difficulty_all = { id = 0x6, all = true, done = 3 },
  config = { id = 0xA },
  records = { id = 0xB },
  records_all = { id = 0xB, all = true, taps = { { 200, "t128,40", 6 } } },
  rank = { id = 0xC },
  rank_max = { id = 0xC, score = 60000000 },
  attract = { id = 0x8, from = "title" },
  erase = { id = 0x9, from = "logo" },
  erase_yes = { id = 0x9, from = "logo", taps = { { 200, "t76,130", 6 } } },
  tutorial = { id = 0x101, from = "title", live = 0x100, diff = 4, want = { "s00/ST_01" } },
  pause = { id = 0x100, want = { "s01/IN_01n" }, life = 100, taps = { { 330, "start", 6 } } },
  -- the DS closed during the tutorial and opened again: the telling-off of 2d/bg/sleep (elsewhere the game just goes on).
  -- Each press of "lid" turns it over
  sleep = { id = 0x101, from = "title", live = 0x100, after = 0x8, diff = 4, want = { "s00/ST_01" }, taps = { { 330, "lid", 5 }, { 450, "lid", 5 }, { 456, "-", 60 } } },
  ending = { id = 0x200, stage = 14, want = { "misc/end" } },
  staffroll = { id = 0x201, stage = 14, want = { "misc/endroll0" } },
  staffroll_all = { id = 0x201, stage = 14, all = true, want = { "misc/endroll1" } },
  ram_error = { id = 0xC3 },
  -- wireless
  link_menu = { id = 0x80 },
  link_role = { id = 0x81 },
  link_mode = { id = 0x81, taps = { { 200, "t73,122", 6 } } }, -- host button: co-op or versus
  link_none = { id = 0x8B },
  link_lost = { id = 0x8A },
  link_host_coop = { id = 0x83, mode = 1 },
  link_host_vs = { id = 0x83, mode = 2 },
  link_level_coop = { id = 0x6, mode = 1, link = true },
  link_level_vs = { id = 0x6, mode = 2, link = true },
  link_songs_coop = { id = 0x7, mode = 1, link = true },
  link_songs_vs = { id = 0x7, mode = 2, link = true },
  link_pick = { id = 0x7, mode = 2, link = true, taps = { { 200, "t120,30", 8 } } }, -- a song plate touched
  link_wait = { id = 0x85, mode = 2, link = true }, -- a guest takes the mode from the host's broadcast: always versus here
  link_join_coop = { id = 0x86, mode = 1, link = true },
  link_join_vs = { id = 0x86, mode = 2, link = true },
  link_result_coop = { id = 0x89, mode = 1, link = true },
  link_result_vs = { id = 0x89, mode = 2, link = true },
  link_play_coop = { id = 0x100, mode = 1, link = true, want = { "s01/IN_01n" } },
  link_play_vs = { id = 0x100, mode = 2, link = true, want = { "m03/*" } },
  link_start = { id = 0x84, mode = 2, link = true, after = 0x87 },
  -- Download Play, as the receiving DS sees it
  dl_wait = { id = 0xC0 },
  dl_tutorial = { id = 0xC4, link = true, want = { "s00/ST_01" } },
}
for s = 1, 15 do
  local n = string.format("s%02d", s)
  local list = s == 15 and n .. "_n" or n
  SCENES["card_" .. n] = { id = 0x7, stage = s - 1, clears = 15, pick = true, want = { "preview/" .. n } }
  SCENES["intro_" .. n] = { id = 0x102, stage = s - 1, want = { "intro/" .. list } }
  SCENES["play_" .. n] = { id = 0x100, stage = s - 1, life = 100, want = { n .. "/*" } }
  SCENES["clear_" .. n] = { id = 0x103, stage = s - 1, want = { "clr/" .. n .. "_n" } }
  SCENES["over_" .. n] = { id = 0x104, stage = s - 1, want = { "govr/" .. list } }
end
-- the player's way into a stage: card, then the OK button, then its intro
SCENES.start_s01 = { id = 0x7, stage = 0, pick = true, after = 0x102, want = { "intro/s01" }, taps = { { 260, "t230,184", 6 } } }
SCENES.over_continue = { id = 0x104, want = { "govr/s01" }, taps = { { 120, "t246,184", 6 }, { 240, "t246,184", 6 } } }
SCENES.over_giveup = { id = 0x104, after = 0x7, want = { "govr/s01" },
                       taps = { { 120, "t246,184", 6 }, { 240, "t246,184", 6 }, { 420, "t192,150", 6 } } }
SCENES.lose = { id = 0x100, life = 0, after = 0x104, want = { "govr/s01" } } -- a real loss, from play to game over
for i, hits in ipairs({ { 100, 0, 0, 0 }, { 100, 5, 0, 1 }, { 100, 25, 0, 5 }, { 100, 45, 0, 9 }, { 9, 0, 0, 90 } }) do
  SCENES["result_" .. ("sabcd"):sub(i, i)] = { id = 0x105, hits = hits, settle = 400 }
end
local RANK_AT = { 400000, 1200000, 2500000, 5000000, 8000000, 12000000, 17000000, 25000000, 35000000, 45000000, 60000000 }
for i, score in ipairs(RANK_AT) do
  SCENES[string.format("rankup_%02d", i)] = { id = 0x106, score = score, settle = 300, want = { string.format("rnk/LV_%02d", i) } }
end
SCENES.map_extra = { id = 0x7, diff = 3 } -- the cheerleaders' messages
-- stage 15 has a map of its own, the globe, behind the red arrow: calling for help (then its card and OK), and done
SCENES.map_space = { id = 0x7, clears = 14, after = 0x102, want = { "intro/s15*" },
                     taps = { { 200, "t50,95", 6 }, { 560, "t128,96", 6 }, { 760, "t230,184", 6 } } }
SCENES.map_space_done = { id = 0x7, clears = 15, taps = { { 200, "t50,95", 6 }, { 560, "t128,96", 6 } } }
for i, clears in ipairs({ 0, 1, 4, 8, 11, 12, 14 }) do
  SCENES["map_" .. (i - 1)] = { id = 0x7, clears = clears }
  SCENES["block_" .. (i - 1)] = { id = 0x107, clears = clears, want = { string.format("block/%d_n", i - 1) } }
end
-- versus previews with every song open: the four plates on the screen, 5 and 6 after scrolling down
for i = 1, 6 do
  local taps = { { 300, "t120," .. (62 + 36 * ((i - 1) % 4)), 8 } }
  if i > 4 then table.insert(taps, 1, { 200, "t235,160", 60 }) end
  SCENES["link_pick_" .. i] = { id = 0x7, mode = 2, link = true, all = true, taps = taps }
end

-- Game state and save ------------------------------------------------------------------------------------------------
local function set_state(s)
  local g, save = rd(P_GAME), rd(P_SAVE)
  local diff = DIFF or s.diff or 1
  wd(g, diff)
  wd(g + 4, STAGE or s.stage or 0)
  wd(g + 0xA4, s.mode or 0)
  if s.done then wd(save + 4, s.done) end
  local function record(stage, d, rank, score)
    wd(save + 0x10 + stage * 0x28 + d * 8, rank)
    wd(save + 0x14 + stage * 0x28 + d * 8, score)
  end
  for i = 0, (s.clears or 0) - 1 do record(i, diff, i % 5, 100000) end
  if s.score then record(0, 0, 0, s.score) end
  if s.all then for i = 0, 14 do for d = 0, 3 do record(i, d, (i + d) % 5, 1234567 + 11111 * i) end end end
  if s.hits then
    for i, n in ipairs(s.hits) do ww(g + 0xA8 + 0x18 + 2 * i, n) end
    wd(g + 0xA8 + 0x2C, 9876543)
  end
end
local function set_life(percent)
  local g = rd(P_GAME)
  local max = rd(g + 0x110)
  local v = math.max(0x1000, math.floor(max * percent / 100))
  for _, p in ipairs({ g + 0xA8, g + 0x128, g + 0x15C }) do wd(p + 4, v); wd(p + 8, v) end
end
-- The wireless library is really on (the host lobby started it); only the players are made up.
local function fake_link()
  local g, wm = rd(P_GAME), rd(P_LINK)
  wd(wm + 0x7C, 4)
  ww(wm + 0xC0, 0xF)
  for i = 0, 3 do
    wb(g + 0x124 + i, i)
    local p = g + 0x194 + i * 0x18
    wb(p, 1)
    for k = 0, 9 do ww(p + 4 + 2 * k, NAMECHAR or 0x41 + i) end
  end
end

-- Main loop hook -----------------------------------------------------------------------------------------------------
local scene
if SCENE and SCENE ~= "" then scene = SCENES[SCENE] or error("warp.lua: no scene " .. tostring(SCENE)) end
local n0 = 0              -- frame
local cur, id = 0, -1     -- live screen object and its number
local seen_at = 0         -- frame the live object was first seen
local phase = scene and "walk" or "none"
local opened = {}         -- files opened since the warp
local target              -- number of the screen that proves the scene
local arrived, picked     -- frame the scene's screen came up; the map card was opened
local view, vi, vname, vlen, vopen = nil, 0, nil, 0, 0
local holds = {}          -- a shot's own HOLD: VIEW='s01/OP_01:200'
local view_at = 0         -- frame the current shot was asked for
-- This shot names a picture file the cartridge lacks and crashes the game unless the other one is loaded first, as the
-- versus list does.
local AFTER = { ["m04/KNA_05_GDa"] = "m04/KNA_05_BDb" }

local function go(num) memory.setregister("arm9.r0", GOTO + num) end
if VIEW then
  view = {}
  for w in VIEW:gmatch("%S+") do
    local name, hold = w:match("^(.-):(%d+)$")
    view[#view + 1] = name or w
    holds[#view] = tonumber(hold)
  end
  scene, phase = { id = 0x102 }, "walk"
end

-- The screens to pass through first. Each leaves the display (which screen is on top) the way the next one expects:
-- the story and play screens come from the stage map, the menus from the main menu, wireless from the host lobby.
local path, step = {}, 1
local WAIT = { [LOGO] = 60, [LOBBY] = 90 }
if scene then
  local story = scene.id >= 0x100 or scene.id == 0x84
  if scene.from == "logo" then path = { LOGO }
  elseif scene.from == "title" then path = { TITLE }
  elseif scene.link then path = story and { TITLE, LOBBY, MAP } or { TITLE, LOBBY }
  else path = { TITLE, story and MAP or MENU } end
end

local function next_shot()
  vi = vi + 1
  vname = view[vi]
  vopen, vlen = 0, 0
  if not vname then
    L.log("VIEW_DONE " .. #view)
    phase = "end"
    L.stop()
    return
  end
  set_state(scene)
  go(0x102)
  phase, view_at = "view_load", n0
end

L.on_exec(PC_LOOP, function()
  local mgr = reg("r5")
  local obj = rd(mgr + 0xC)
  local num = obj ~= 0 and rd(obj + 8) or -1
  local ret = reg("r0")
  if obj ~= cur or num ~= id then
    cur, id, seen_at = obj, num, n0
    L.log(string.format("screen %x frame %d", id, n0))
  end
  if phase == "walk" and id == path[step] and n0 - seen_at >= (WAIT[id] or 30) then
    if scene.link and id ~= TITLE then fake_link() end
    set_state(scene)
    step = step + 1
    if path[step] then
      go(path[step])
    elseif view then
      next_shot()
    elseif scene.id == id then
      phase, target = "there", id
    else
      phase = "load"
      go(scene.id)
    end
  elseif phase == "load" and id == (scene.live or scene.id) then
    target = scene.after or id
    phase = "there"
    L.log("WARP " .. (SCENE or "-") .. " frame " .. n0)
  elseif phase == "view_load" and id == 0x102 and vopen > 0 then
    phase, seen_at = "view", n0 -- the new screen object can sit at the old one's address, so set the time here
    local list = rd(obj + 0x5C) -- pointers to the list's shots; +4 of a shot = its length
    if AFTER[vname] then
      local first = rd(list)
      wd(list, rd(list + 4))
      wd(list + 4, first)
    end
    vlen = rd(rd(list) + 4)
    local line = rd(obj + 0x44) -- the host list's timeline, 16 bytes a shot, start frame first
    wd(line + 16, 0x7FFFFF00)   -- its second shot would come up at frame 1710, over the one to view
    wd(line + 32, 0x7FFFFFF0)
  elseif phase == "view" then
    local t = n0 - seen_at
    local hold = holds[vi] or HOLD or 60
    local last = hold == 0 and vlen or math.min(vlen, hold)
    if t > 0 and (t % (EVERY or 30) == 0 and t <= last or t == last) then
      L.shot(string.format("v_%s_%04d.png", vname:gsub("/", "-"), t))
    end
    if t >= last then
      L.log(string.format("SHOWN %s length %d frame %d", vname, vlen, n0))
      next_shot()
      return
    end
    if ret ~= 0 then memory.setregister("arm9.r0", 0) end -- the host list ended first: keep the shot up
  end
end)

L.on_exec(PC_OPEN_FILE, function()
  if reg("r14") ~= FROM_LIST then return end
  local list = cstr(reg("r1")):match("^data/mov/(.+)%.oml$")
  if list then opened[list] = true; L.log("LIST " .. list) end
end)
L.on_exec(PC_OPEN_SHOT, function()
  local a = reg("r1")
  if phase == "view_load" then
    -- the host list (stage 1's intro) opens two shots: the first becomes the one to view, the second stays
    vopen = vopen + 1
    local name = vopen == 1 and vname
    if AFTER[vname] then name = vopen == 1 and AFTER[vname] or vname end
    if name then
      for i = 1, 31 do wb(a + i - 1, name:byte(i) or 0) end
    end
  end
  local shot = cstr(a)
  opened[shot] = true
  L.log("SHOT " .. shot)
end)
-- HIT=0..3: every beat, slide and spinner ends as 300, 100, 50 or a miss, whatever is touched. The three places where the
-- game hands a result to the scoring (0x0202F340).
if HIT then
  L.on_exec(0x0202E004, function() ww(reg("r5") + 0x46, HIT) end)
  L.on_exec(0x0203033C, function() memory.setregister("arm9.r7", HIT) end)
  L.on_exec(0x020399C8, function() memory.setregister("arm9.r6", HIT) end)
end
-- SWAP='bg/opt_bg1.NSCR=bg/guide.NSCR bg/opt_bg1.NCGR=bg/guide.NCGR ..' loads other picture files in place of a screen's
-- own: for backdrops that only a second console can bring up.
if SWAP then
  local swaps = {}
  for from, to in SWAP:gmatch("(%S-)=(%S+)") do swaps["data/2d/" .. from] = "data/2d/" .. to end
  L.on_exec(PC_READ_FILE, function()
    local a, t = reg("r2"), {}
    for i = 0, 95 do
      local c = rb(a + i)
      if c == 0 then break end
      t[#t + 1] = string.char(c)
    end
    local to = swaps[(table.concat(t):gsub("_$", ""))]
    if to and a == PATH_BUFFER then
      if t[#t] == "_" then to = to .. "_" end
      for i = 1, #to + 1 do wb(a + i - 1, to:byte(i) or 0) end
      L.log("SWAP " .. to)
    end
  end)
end
L.on_exec(PC_MAP_PICK, function()
  if scene and scene.pick and phase == "there" and not picked and n0 - seen_at >= 90 then
    picked = true
    wd(rd(P_GAME) + 4, scene.stage)
    memory.setregister("arm9.r0", 1)
  end
end)

-- Every frame --------------------------------------------------------------------------------------------------------
local function reached()
  if phase ~= "there" or id ~= target then return false end
  for _, f in ipairs(scene.want or {}) do
    local hit = opened[f]
    if f:sub(-1) == "*" then
      for name in pairs(opened) do hit = hit or name:sub(1, #f - 1) == f:sub(1, -2) end
    end
    if not hit then return false end
  end
  if scene.taps and n0 - arrived <= scene.taps[#scene.taps][1] + 30 then return false end
  if not SCENE_FLAG then return true end
  return rb(SCENE_FLAG < 0x1000 and cur + SCENE_FLAG or SCENE_FLAG) == SCENE_VAL
end

if scene and scene.from ~= "logo" then L.press("-", 40); L.press("a", 6) end -- skips the logos
local last, ok_at
L.on_frame(function(n)
  n0 = n
  if STILLS and n % STILLS == 0 and (phase == "load" or phase == "there") then L.shot(string.format("s_%05d.png", n)) end
  if scene and scene.link and (phase == "walk" and step > 2 or phase == "load" or phase == "there") then fake_link() end
  if scene and phase == "there" then
    if id == 0x100 and (scene.life or GOD or FAIL or LIFE) then set_life(FAIL and 0 or LIFE or scene.life or 100) end
    if not arrived then
      arrived = n
      local t = 0
      for _, tap in ipairs(scene.taps or {}) do
        L.press("-", tap[1] - t)
        L.press(tap[2], tap[3])
        t = tap[1] + tap[3]
      end
      for i = 1, SPIN and 14000 or 0 do -- a circle in 10 steps of 1 frame
        L.press(string.format("t%d,%d", 128 + 55 * math.cos(i * 0.628), 100 + 55 * math.sin(i * 0.628)), 1)
      end
    end
  elseif GOD and id == 0x100 then
    set_life(100)
  end
  if phase == "view_load" and n - view_at > 600 then -- a name with no file hangs the game's loader
    L.log("VIEW_FAIL " .. vname .. ": no such shot?")
    phase = "end"
    L.stop()
  end
  if SCENE_FLAG and scene then
    local ok = reached()
    if ok ~= last then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. SCENE .. " frame " .. n)
      last, ok_at = ok, n
    end
    -- reached: let it draw, then end the run (the frames in scenes.tsv are only the limit)
    if ok and n - ok_at >= (SETTLE or scene.settle or 200) then L.stop() end
  elseif SCENE_FLAG then -- a save case: only the flag
    local ok = rb(SCENE_FLAG < 0x1000 and cur + SCENE_FLAG or SCENE_FLAG) == SCENE_VAL
    if ok ~= last then L.log((ok and "SCENE_OK - frame " or "SCENE_FAIL - frame ") .. n); last = ok end
  end
end)
