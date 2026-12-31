# Changed for SyncBloom in 2026, see NOTICE.md. The changes are GPL-3.0, the original is Apache-2.0
import os

import syncplay.players
from syncplay.players.defaultPlayer import getDefaultPlayerPaths
from syncplay.utils import getOwnPlayerPath


class PlayerFactory(object):
    def __init__(self):
        self._players = syncplay.players.getAvailablePlayers()

    def getAvailablePlayerPaths(self):
        l = []
        for player in self._players:
            l.extend(player.getDefaultPlayerPathsList())
        return l

    def getPlayerPathForNewPerson(self):
        """The player this person already uses, if we can control it. Otherwise the mpv that came with SyncBloom, or the first one found."""
        for path in getDefaultPlayerPaths():
            player = self.getPlayerByPath(path)
            # MPlayer only starts together with a file, so someone who just joins a room can't use it
            if player and not player.getPlayerPathErrors(path, None):
                return player.getExpandedPath(path)
        if getOwnPlayerPath():
            return getOwnPlayerPath()
        for path in self.getAvailablePlayerPaths():
            if os.path.isfile(path) and not self.getPlayerByPath(path).getPlayerPathErrors(path, None):
                return path
        return None

    def getPlayerByPath(self, path):
        for player in self._players:
            if player.isValidPlayerPath(path):
                return player

    def getPlayerIconByPath(self, path):
        for player in self._players:
            if player.isValidPlayerPath(path):
                return player.getIconPath(path)
        return None

    def getExpandedPlayerPathByPath(self, path):
        for player in self._players:
            if player.isValidPlayerPath(path):
                return player.getExpandedPath(path)
        return None
