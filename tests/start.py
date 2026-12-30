# The start window like a new person sees it: start.py <source> <pictures> <join, settings or close>
import sys,os,faulthandler; faulthandler.dump_traceback_later(12,exit=True)
os.environ['QT_QPA_PLATFORM']='offscreen'; src,out,mode=sys.argv[1:4]; sys.path.insert(0,src)
sys.argv=['x','--force-gui-prompt','--no-store']
from PySide6 import QtWidgets,QtCore
from syncplay.ui import GuiConfiguration as G
from syncplay.ui.ConfigurationGetter import ConfigurationGetter
bad=[]
def ok(what,right):
    print('ok  ' if right else 'FAIL','start window (%s):'%mode,what,flush=True)
    if not right: bad.append(what)
def go():
    w=[x for x in QtWidgets.QApplication.topLevelWidgets() if isinstance(x,G.StartWindow)][0]
    ok('server is filled in, no error, Join waits for a name and room',w.hostInput.currentText()=='syncplay.pl:8997' and not w.error.text() and not w.joinButton.isEnabled()); w.grab().save(out+'-1.png')
    w.nameInput.setText(' tester '); w.roomInput.setEditText('movie night'); ok('Join works now',w.joinButton.isEnabled()); w.grab().save(out+'-2.png')
    if mode=='settings':
        w.showServer(); w.hostInput.setEditText('own.example:1234'); w.passwordInput.setText('x'); w.showSettings()
        ok('settings take over what was typed',w.settings.isVisible() and not w.isVisible() and w.settings.usernameTextbox.text()=='tester' and w.settings.serverpassTextbox.text()=='x'); w.settings._saveDataAndLeave(False)
    elif mode=='close': w.close(); ok('closing it stops the program',False)
    else: w.join()
old=G.GuiConfiguration.run
def run(self): QtCore.QTimer.singleShot(500,go); return old(self)
G.GuiConfiguration.run=run
try: c=ConfigurationGetter().getConfiguration()
except SystemExit: ok('closing it stops the program',mode=='close'); sys.exit(bool(bad))
ok('name, room, server and mpv are right',(c['name'],c['room'],c['host'],int(c['port']))==(('tester','movie night','own.example',1234) if mode=='settings' else ('tester','movie night','syncplay.pl',8997)) and os.path.basename(c['playerPath']).lower() in ('mpv','mpv.exe'))
os._exit(bool(bad))
