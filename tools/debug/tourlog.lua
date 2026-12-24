-- warp.lua for tools/tour.py: also logs every picture the game loads, and can end the run at a later screen.
--   FILE <path under data/>   a file read whole (2d pictures)      TEX <name under data/3d>   a raw texture
--   --var UNTIL=0x105 [--var STAY=400]: stop STAY frames after that screen came up, with "UNTIL_OK"
-- Needs --var "WARP='<absolute path of warp.lua, forward slashes>'" (emu.py runs a copy of this file elsewhere).
local PC_READ_FILE = 0x0207B454 -- r2 = path
local PC_LOAD_TEX = 0x02065D04  -- r1 = name
local MANAGER = 0x0208ED5C      -- +0xC = the live screen object; its +8 = screen number

dofile(WARP)

local seen = {}
local function log_once(kind, a)
  local t = {}
  for i = 0, 95 do
    local c = a ~= 0 and memory.readbyte(a + i) or 0
    if c < 33 or c > 126 then break end
    t[#t + 1] = string.char(c)
  end
  local line = kind .. " " .. table.concat(t)
  if #t > 0 and not seen[line] then seen[line] = true; L.log(line) end
end
L.on_exec(PC_READ_FILE, function() log_once("FILE", memory.getregister("arm9.r2")) end)
L.on_exec(PC_LOAD_TEX, function() log_once("TEX", memory.getregister("arm9.r1")) end)

if UNTIL then
  local since
  L.on_frame(function(n)
    if since then
      if n - since >= (STAY or 400) then L.log("UNTIL_OK frame " .. n); L.stop() end
      return
    end
    local obj = n > 300 and memory.readdword(MANAGER + 0xC) or 0
    if obj >= 0x02000000 and obj < 0x02400000 and memory.readdword(obj + 8) == UNTIL then since = n end
  end)
end
