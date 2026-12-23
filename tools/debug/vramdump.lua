-- warp.lua plus a dump of the video memory at frame AT: vram.bin in the run's folder, for finding where a picture on
-- screen comes from (search the program and the unpacked files for its tiles).
-- vram.bin: 0x80000 main backgrounds, 0x20000 sub backgrounds, 0x40000 main sprites, 0x20000 sub sprites, 0x800 palettes,
-- then the display registers 0x04000000-0x0400006F and 0x04001000-0x0400106F.
-- Needs --var "WARP='<absolute path of warp.lua, forward slashes>'" --var AT=500 --var "DUMP='<absolute path of vram.bin>'".
dofile(WARP)
local done
L.on_frame(function(n)
  if n < AT or done then return end
  done = true
  local f = assert(io.open(DUMP, "wb"))
  for _, r in ipairs({ { 0x06000000, 0x80000 }, { 0x06200000, 0x20000 }, { 0x06400000, 0x40000 }, { 0x06600000, 0x20000 },
    { 0x05000000, 0x800 }, { 0x04000000, 0x70 }, { 0x04001000, 0x70 } }) do
    for a = r[1], r[1] + r[2] - 1, 0x400 do
      local t = memory.readbyterange(a, math.min(0x400, r[1] + r[2] - a))
      for i = 1, #t do t[i] = string.char(t[i]) end
      f:write(table.concat(t))
    end
  end
  f:close()
  L.log("VRAM frame " .. n)
end)
