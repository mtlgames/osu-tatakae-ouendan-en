-- warp.lua plus a log of memory use, to see how much bigger the pictures may get (docs/re/graphics.md):
--   HEAP <shot> free <bytes> largest <bytes>   least free main memory while that shot was on (only new lows of each shot)
--   OBJ <shot> <A|B> <end offset>              highest sprite memory written while that shot was on
-- Needs --var "WARP='<absolute path of warp.lua, forward slashes>'".
dofile(WARP)

local rd, rw = memory.readdword, memory.readword
local P_HEAP = 0x020907CC -- its +8: the NitroSystem expanded heap everything is allocated from
local where, low, high, before = "-", {}, {}, nil
L.on_exec(0x0202CC84, function() -- opens a shot, r1 = its name
  local a, t = memory.getregister("arm9.r1"), {}
  for i = 0, 31 do
    local c = memory.readbyte(a + i)
    if c == 0 then break end
    t[#t + 1] = string.char(c)
  end
  where = table.concat(t)
end)
for e, pc in pairs({ B = 0x02007440, A = 0x020074A0 }) do -- (source, offset, size)
  L.on_exec(pc, function()
    local top = memory.getregister("arm9.r1") + memory.getregister("arm9.r2")
    local k = where .. " " .. e
    if top > (high[k] or 0) then high[k] = top; L.log(string.format("OBJ %s %d", k, top)) end
  end)
end
-- SCREEN <bg 0-3 main, 4-7 sub> map <base> chr <base> size <tile bytes> sum <map> <tiles>: every background set up
-- (NNS_G2dBGSetup: background, map, tiles, palette, [sp] = the two bases). The sums tell the files apart.
local seen = {}
local function sum(a, bytes)
  local s = 0
  for i = 0, math.min(bytes, 1024) - 4, 4 do s = (s * 31 + rd(a + i)) % 0x1000000 end
  return s
end
L.on_exec(0x0206C2EC, function()
  local function r(i) return memory.getregister("arm9.r" .. i) end
  local scr, chr, sp = r(1), r(2), r(13)
  local size = rd(chr + 0x10)
  local key = string.format("%d map %05x chr %05x size %d", r(0), rd(sp), rd(sp + 4), size)
  local id = key .. scr .. "/" .. chr .. where
  if seen[id] then return end
  seen[id] = true
  L.log(string.format("SCREEN %s sum %06x %06x", key, sum(scr + 12, rd(scr + 8)), sum(rd(chr + 0x14), size)))
end)
L.on_frame(function(n)
  local o = rd(P_HEAP)
  if o < 0x02000000 or o > 0x02400000 then return end
  local h = rd(o + 8)
  if rd(h) ~= 0x45585048 then -- "EXPH"
    if n % 600 == 1 then L.log(string.format("heap? %08x: %08x", h, rd(h))) end
    return
  end
  local b, sum, big, count = rd(h + 0x24), 0, 0, 0
  while b ~= 0 and count < 4000 do
    local size = rd(b + 4)
    sum, big, count = sum + size, math.max(big, size), count + 1
    b = rd(b + 12)
  end
  -- A frame can end while the game rearranges the list, with its biggest block missing: count only what two frames show.
  local now = sum
  sum = math.max(sum, before or 0)
  before = now
  local l = low[where]
  if not l or sum < l - 2048 then low[where] = sum; L.log(string.format("HEAP %s free %d largest %d", where, sum, big)) end
end)
