# Changed for SyncBloom in 2026, see NOTICE.md. The changes are GPL-3.0, the original is Apache-2.0
import sys

from syncplay.clientManager import SyncplayClientManager
from syncplay.utils import blackholeStdoutForFrozenWindow, restoreLibraryPath

def main():
    blackholeStdoutForFrozenWindow()
    restoreLibraryPath()
    SyncplayClientManager().run()

if __name__ == "__main__":
    main()