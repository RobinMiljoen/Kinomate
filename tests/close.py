# The real program from start to end: join, open every window, close. close.py <source> <port> <media>. It once crashed at the end.
import sys,runpy
root,port,V=sys.argv[1:4]; sys.path.insert(0,root)
sys.argv=[root+'/syncplayClient.py','-a','127.0.0.1:'+port,'-n','test','-r','room','--player-path','/usr/bin/mpv','--no-store',V+'/clip.mkv','--','--vo=null','--ao=null']
from syncplay.ui import gui as M
from PySide6 import QtCore
i=M.MainWindow.__init__
def init(self,*a,**k):
    i(self,*a,**k)
    def windows():
        self.look.showLog(); self.look.showRooms(); self.grab(); self.look.logWindow.grab(); self.look.roomsWindow.grab(); self.look.logWindow.close(); self.look.showChat('a','b'); self.menuButton.menu().grab()
    QtCore.QTimer.singleShot(1900,windows); QtCore.QTimer.singleShot(2600,self.close)
M.MainWindow.__init__=init
runpy.run_path(sys.argv[0],run_name='__main__'); print('END REACHED',flush=True)
