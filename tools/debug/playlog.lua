-- Human QA hook (humanqa.py --hook): logs the pictures the game loads while the user plays, no warp or cheats.
--   FILE <path>   a file read whole      TEX <name under data/3d>   a raw texture
-- tools/playtext.py maps these lines to the picture ids of script/text.tsv.
local PC_READ_FILE = 0x0207B454 -- r2 = path
local PC_LOAD_TEX = 0x02065D04  -- r1 = name

local seen = {}
local function put(kind, a)
  local t = {}
  for i = 0, 95 do
    local c = a ~= 0 and memory.readbyte(a + i) or 0
    if c < 33 or c > 126 then break end
    t[#t + 1] = string.char(c)
  end
  if #t == 0 then return end
  local line = kind .. " " .. table.concat(t)
  if L.event then
    L.event(line)
  elseif not seen[line] then
    seen[line] = true
    L.log(line)
  end
end
L.on_exec(PC_READ_FILE, function() put("FILE", memory.getregister("arm9.r2")) end)
L.on_exec(PC_LOAD_TEX, function() put("TEX", memory.getregister("arm9.r1")) end)
