-- warp.lua plus a log of every raw texture the game loads, with the format and size it passes to its loader:
--   TEX <name under data/3d> fmt <DS texture format> <width>x<height>
-- Needs --var "WARP='<absolute path of warp.lua, forward slashes>'" (emu.py runs a copy of this file elsewhere).
-- Over all scenes: scene_states.py regen tools/debug/scenes.tsv --rom ROM --warp tools/debug/texlog.lua
--   --var WARP=.. --out work/qa/texlog, then grep the logs in work/qa/texlog/_run/. Result: script/textures.tsv.
local PC_LOAD_TEX = 0x02065D04 -- r1 = name, r2 = format, r3 and [sp] = log2 of width and height, minus 3

dofile(WARP)

local seen = {}
L.on_exec(PC_LOAD_TEX, function()
  local a, name = memory.getregister("arm9.r1"), ""
  for i = 0, 31 do
    local c = memory.readbyte(a + i)
    if a == 0 or c == 0 then break end
    name = name .. string.char(c)
  end
  local h = memory.readbyte(memory.getregister("arm9.r13"))
  local line = string.format("TEX %s fmt %d %dx%d", name, memory.getregister("arm9.r2"),
    2 ^ (3 + memory.getregister("arm9.r3") % 16), 2 ^ (3 + h % 16))
  if not seen[line] then seen[line] = true; L.log(line) end
end)
