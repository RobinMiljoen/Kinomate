-- Part of SyncBloom, GPL-3.0. The glow for normal video in mpv, with the shader anime-glow.glsl next to this file.
-- SyncBloom loads this only when the glow is used, and says how bright: script-opt syncbloom-glow=<nits>, 0 is off.
-- It is a script and not an mpv profile, because a profile can't name a file that is in SyncBloom's own folder,
-- and because off has to give mpv back exactly the settings it had.
local utils = require "mp.utils"

local folder = utils.split_path(debug.getinfo(1, "S").source:sub(2))
local shader = utils.join_path(folder, "anime-glow.glsl")
local nits = 0
local before = {}  -- What mpv had before we changed it

local function change(name, value)
    if before[name] == nil then before[name] = mp.get_property_native(name) end
    mp.set_property(name, value)
end

local function putBack(name)
    if before[name] ~= nil then
        mp.set_property_native(name, before[name])
        before[name] = nil
    end
end

local function hasShader()
    for _, path in ipairs(mp.get_property_native("glsl-shaders")) do
        if path == shader then return true end
    end
    return false
end

local function inOurWindow()  -- Then SyncBloom says how the picture goes to the screen (video.py)
    return mp.get_property("current-vo") == "libmpv"
end

local function update()
    if inOurWindow() then
        local gamma = mp.get_property("video-params/gamma")
        local wanted = nits > 0 and gamma ~= "pq" and gamma ~= "hlg" and mp.get_property("target-trc") == "pq"
        if wanted then mp.commandv("change-list", "glsl-shader-opts", "append", "peak=" .. nits) end
        if wanted ~= hasShader() then
            mp.commandv("change-list", "glsl-shaders", wanted and "append" or "remove", shader)
        end
        return
    end
    -- The screen: stays like this as long as the glow is on
    if nits > 0 then
        if mp.get_property("current-vo") ~= "gpu-next" then change("vo", "gpu-next") end
        change("target-colorspace-hint", "yes")
        if mp.get_property("hwdec") == "no" then change("hwdec", "auto-safe") end
    end
    -- The video: only normal video gets the glow, real HDR video is left alone
    local gamma = mp.get_property("video-params/gamma")
    if nits > 0 and gamma == nil then return end  -- Between two videos, or nothing open yet
    if nits > 0 and gamma ~= "pq" and gamma ~= "hlg" then
        change("target-trc", "pq")
        change("target-prim", "bt.2020")
        mp.commandv("change-list", "glsl-shader-opts", "append", "peak=" .. nits)
        if not hasShader() then mp.commandv("change-list", "glsl-shaders", "append", shader) end
    else
        if hasShader() then
            mp.commandv("change-list", "glsl-shaders", "remove", shader)
            mp.commandv("change-list", "glsl-shader-opts", "remove", "peak")
        end
        putBack("target-trc")
        putBack("target-prim")
    end
    if nits == 0 then
        putBack("hwdec")
        putBack("target-colorspace-hint")
        putBack("vo")
    end
end

mp.observe_property("video-params/gamma", "string", update)
mp.observe_property("current-vo", "string", update)
mp.observe_property("target-trc", "string", function() if inOurWindow() then update() end end)  -- To another screen
mp.observe_property("options/script-opts", "native", function(_, options)
    local wanted = tonumber(options["syncbloom-glow"] or "0")
    if wanted ~= nits then
        nits = wanted
        update()
    end
end)

-- SyncBloom does the switching, so its menu and this key always say the same
mp.add_key_binding("ctrl+g", "syncbloom-glow", function() mp.msg.info("<syncbloom-glow-toggle>") end)
