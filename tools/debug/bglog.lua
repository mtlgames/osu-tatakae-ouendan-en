-- warp.lua plus a log of how the display is set up: every new combination of layers, tile base, map base, size and
-- video memory banks, with the shot it was seen in. That is the room each layer has for tiles (docs/re/graphics.md).
--   BG <shot or screen> <A|B> mode <dispcnt> bg<n> cnt <value> chr <tile base> scr <map base> size <0-3> bpp <4|8>
-- Needs --var "WARP='<absolute path of warp.lua, forward slashes>'".
dofile(WARP)

local seen, where = {}, "-"
L.on_exec(0x0202CC84, function() -- opens a shot, r1 = its name
  local a, t = memory.getregister("arm9.r1"), {}
  for i = 0, 31 do
    local c = memory.readbyte(a + i)
    if c == 0 then break end
    t[#t + 1] = string.char(c)
  end
  where = table.concat(t)
end)
L.on_frame(function(n)
  local banks = {}
  for i = 0, 9 do if i ~= 7 then banks[#banks + 1] = string.format("%02X", memory.readbyte(0x04000240 + i)) end end
  local b = table.concat(banks, " ")
  if not seen[b] then seen[b] = true; L.log("BANKS " .. where .. " frame " .. n .. " " .. b) end
  for e = 0, 1 do
    local base = 0x04000000 + e * 0x1000
    local d = memory.readdword(base)
    for i = 0, 3 do
      if math.floor(d / 2 ^ (8 + i)) % 2 == 1 then
        local c = memory.readword(base + 8 + 2 * i)
        local chr = math.floor(c / 4) % 16 * 0x4000 + (e == 0 and math.floor(d / 2 ^ 24) % 8 * 0x10000 or 0)
        local scr = math.floor(c / 256) % 32 * 0x800 + (e == 0 and math.floor(d / 2 ^ 27) % 8 * 0x10000 or 0)
        local line = string.format("%s bg%d mode %d chr %05x scr %05x size %d bpp %d", e == 0 and "A" or "B", i, d % 8, chr, scr,
          math.floor(c / 0x4000), math.floor(c / 128) % 2 == 1 and 8 or 4)
        if not seen[line] then seen[line] = true; L.log("BG " .. line .. " in " .. where .. " frame " .. n) end
      end
    end
  end
end)
