-- warp.lua plus a log of every block written to sprite memory (tools/debug/objcheck.py compares two ROMs with it):
--   OBJ <A|B> <offset> <size> <frame> <shot>
-- Needs --var "WARP='<absolute path of warp.lua, forward slashes>'".
dofile(WARP)

local where, frame = "-", 0
L.on_frame(function(n) frame = n end)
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
    L.log(string.format("OBJ %s %d %d %d %s", e, memory.getregister("arm9.r1"), memory.getregister("arm9.r2"), frame, where))
  end)
end
