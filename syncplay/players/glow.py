# Part of SyncBloom, GPL-3.0. The setting of the glow for normal video. syncplay/resources/glow.lua does it in mpv.
import os

from syncplay import constants
from syncplay.messages import getMessage


def isOldGlow(argument):
    """The older way: a line in the settings that makes mpv read a glow.conf. Together with ours it would be double."""
    name, unused, value = argument.lstrip("-").partition("=")
    return name == "include" and os.path.basename(value.strip('"')) == "glow.conf"


def getGlow(client):
    """How bright, in nits. 0 is off. Who never chose has it off, except with the older way: then it stays on."""
    chosen = client._config["glow"]
    if chosen == "":
        return constants.GLOW_STANDARD if any(isOldGlow(a) for a in client._config["playerArgs"]) else 0
    return int(chosen)


def rememberGlow(client, nits):
    from syncplay.ui.ConfigurationGetter import ConfigurationGetter  # It imports the players, which import this file
    client._config["glow"] = str(nits)
    if not client._config["noStore"]:
        ConfigurationGetter().setConfigOption("glow", str(nits))


def setGlow(client, nits):
    """Remembers it, and changes the player right away if it is open."""
    before = getGlow(client)
    if before and not nits:
        client.glowBeforeOff = before
    rememberGlow(client, nits)
    if client._player and client._player.glowSupported:
        client._player.sendGlow()
        client._player.displayMessage(getMessage("glow-osd-on").format(getMessage("glow-{}-label".format(nits))) if nits else getMessage("glow-osd-off"))


def toggleGlow(client):
    """Ctrl+G in the player."""
    setGlow(client, 0 if getGlow(client) else client.glowBeforeOff or constants.GLOW_STANDARD)
