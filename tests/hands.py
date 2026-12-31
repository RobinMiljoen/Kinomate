# The way a person uses it: a real mouse and keyboard, on an invisible screen. screen.sh <folder> python hands.py <source> <port> <out>
import sys,os,time,socket,threading,json,hashlib
src,port,out=sys.argv[1:4]; sys.path[:0]=[src,os.path.dirname(os.path.abspath(__file__))]
sys.argv=['syncplay','-a','127.0.0.1:'+port,'-n','robin','-r','room','--player-path','/usr/bin/mpv','--no-store','--','--ao=null','--script-opts=ytdl_hook-ytdl_path=/nowhere/yt-dlp','--script-opts-append=hands=a b#c']
from syncplay import ui,constants,updater,videoprogram; from syncplay.ui import video; from syncplay.ui.ConfigurationGetter import ConfigurationGetter
ConfigurationGetter._forceGuiPrompt=lambda self:None; constants.STREMIO_LOCAL_SERVER='127.0.0.1:21470'
cfg=ConfigurationGetter().getConfiguration()
from syncplay.client import SyncplayClient
gui=ui.getUi(graphical=True,passedBar=cfg.get('menuBar')); c=SyncplayClient(cfg['playerClass'],gui,cfg); gui.addClient(c)
from twisted.internet import reactor
from PySide6 import QtCore,QtWidgets
from realinput import Hands
hands=Hands(); bad=[]; hdr=[False]; video.isHdrOn=lambda screen:hdr[0]
load=video._loadLibrary
def slowSocket():  # A busy PC: mpv opens its connection a bit later than SyncBloom asks for it
    library=load(); real=library.mpv_set_property_string
    library.mpv_set_property_string=lambda handle,name,value: (threading.Timer(.3,real,(handle,name,value)).start(),0)[1] if name==b'input-ipc-server' else real(handle,name,value)
    return library
video._loadLibrary=slowSocket
def ok(what,right,note=''):
    print('ok  ' if right else 'FAIL','hands:',what,note,flush=True)
    if not right: bad.append(what)
def P(name): return c._player._listener.mpvpipe.command('get_property',name)
def place(widget,x=None,y=None):
    # KDE puts a new window in the middle, and a maximised or full screen one at 0,0. Wayland does not tell a program where it is
    if QtWidgets.QApplication.platformName()=='xcb': p=widget.mapToGlobal(widget.rect().center() if x is None else QtCore.QPoint(x,y)); return p.x(),p.y()
    s=gui.screen().size(); w,h=gui.width(),gui.height(); title=0 if gui.isFullScreen() else TITLE
    p=widget.mapTo(gui,widget.rect().center() if x is None else QtCore.QPoint(x,y)); big=gui.isFullScreen() or gui.isMaximized()
    return (0 if big else (s.width()-w)//2)+p.x(),(0 if big else (s.height()-h-title)//2)+title+p.y()
TITLE=28
def click(widget,x=None,y=None,times=1): hands.click(*place(widget,x,y),times=times)
def playing(): return P('pause') is False
LINK='http://127.0.0.1:21470/0123456789abcdef0123456789abcdef01234567/0'
before=[]
def join(): click(gui.linkInput)
def f11(): ok('the link field has the keys after a click',QtWidgets.QApplication.focusWidget() is gui.linkInput); hands.key('f11')
def f11_(): ok('F11 fills the screen, also without a video',gui.isFullScreen()); hands.key('f11')
def paste(): ok('and F11 goes back',not gui.isFullScreen()); QtWidgets.QApplication.clipboard().setText(LINK); click(gui.pasteLinkButton)
def space(): ok('Paste opens the link',c.userlist.currentUser.file is not None and P('path')==LINK); hands.key('space')
def f(): ok('the space bar plays, without a click on the video',playing()); hands.key('f')
def f_(): ok('F fills the screen',gui.isFullScreen()); hands.key('esc')
def ready(): ok('Escape goes back',not gui.isFullScreen()); before.append(gui.readyPushButton.isChecked()); click(gui.readyPushButton)
def pause(): ok("a click on I'm ready",gui.readyPushButton.isChecked()!=before[0]); before.append(playing()); hands.key('space')
def chat(): ok('and the space bar is still for the video',playing()!=before[1] and gui.readyPushButton.isChecked()!=before[0]); before.append(playing()); click(gui.chatInput)
def type_():
    for k in ('f','space','m','enter'): hands.key(k)
def said(): ok('typing goes to the chat, not to the video','f m' in gui.chatBox.toPlainText() and not gui.isFullScreen() and playing()==before[2]); gui.showMaximized(); c._player.setPaused(True)
def wiggle():  # A quarter of an hour in one go: Qt makes one move of many quick ones, so these go straight to the video
    for i in range(3000): gui.look.video.picture.send('mouse',300+i%200,200+i%90)
def dead(): click(gui.look.video,300,200)
def dead_(): at=P('mouse-pos'); ok('after 3000 moves of the mouse a click and the keys still arrive, in the right place',(at['x'],at['y'])==(300,200),at); hands.key('space')
def double(): ok('and the space bar',playing()); click(gui.look.video,400,300,times=2)
def double_(): ok('a double click fills the screen',gui.isFullScreen()); hands.key('esc')
def other(): ok('and it is as large as before that',gui.isMaximized() and not gui.isFullScreen()); hdr[0]=True; window=gui.look.video.picture; window.checkHdr()
def other_(): click(gui.look.video,250,350)
def other__(): at=P('mouse-pos'); ok('on another screen, with HDR, the mouse still works',(at['x'],at['y'])==(250,350),at); hands.key('space')
def button(): ok('and the keys',not playing()); w=gui.look.video.picture; hands.move(*place(gui.look.video,w.width()//2,w.height()-60))
def button_(): w=gui.look.video.picture; x,y=place(gui.look.video,w.width()-BUTTON[0],w.height()-BUTTON[1]); hands.move(x-4,y); hands.click(x,y)
BUTTON=(30,20)  # The full screen button of mpv's own bar
def wheel():
    ok("mpv's own full screen button",gui.isFullScreen()); hands.key('esc'); ok('an argument that only exists on a command line works',P('script-opts').get('hands')=='a b#c',P('script-opts'))
    before.append(P('time-pos')); turn(8,14)
def turn(size,times):  # Sideways
    from PySide6 import QtGui
    for _ in range(times): p=QtCore.QPointF(300,200); QtCore.QCoreApplication.sendEvent(gui.look.video.picture,QtGui.QWheelEvent(p,p,QtCore.QPoint(),QtCore.QPoint(size,0),QtCore.Qt.NoButton,QtCore.Qt.NoModifier,QtCore.Qt.NoScrollPhase,False))
def wheel_(): ok('a small move on a touchpad does not jump',P('time-pos')==before[-1],(before[-1],P('time-pos'))); turn(8,1)
def wheel__(): moved=abs(P('time-pos')-before[-1]); ok('a whole step jumps once',4<moved<11,moved)
silent=socket.create_server(('127.0.0.1',0))  # Stands in for a site that never answers
def enter(): hands.key('enter')
def enter_(): ok('Enter in the video goes to the field for messages',QtWidgets.QApplication.focusWidget() is gui.chatInput); hands.key('esc')
def escape(): ok('and Escape back to the video',QtWidgets.QApplication.focusWidget() is not gui.chatInput); hands.key('f')
def fullEnter(): ok('F fills the screen again',gui.isFullScreen()); [reactor.callLater(i*.2,hands.key,k) for i,k in enumerate(('enter','s','s','enter'))]
def fullEnter_(): ok('in full screen you write in the video itself','ss' in gui.chatBox.toPlainText().split(),gui.chatBox.toPlainText()[-80:]); hands.key('esc')
import http.server
class Page(http.server.BaseHTTPRequestHandler):  # Stands in for a site like YouTube: a page, not a video
    def log_message(self,*a): pass
    def do_GET(self):  # And for the makers of yt-dlp
        self.send_response(200); self.end_headers(); name='yt-dlp_linux'
        self.wfile.write(json.dumps(dict(tag_name='2099.01.02',assets=[dict(name=name,size=len(PROGRAM),digest='sha256:'+hashlib.sha256(PROGRAM).hexdigest())])).encode() if self.path=='/latest' else PROGRAM if self.path.endswith(name) else b'<html>'+b'a page '*3000)
PROGRAM=b'''#!/bin/sh
case "$*" in *--version*) echo 2099.01.02;; *) echo '{"id":"a","title":"A film","url":"%s","ext":"mkv","protocol":"http","extractor":"test","extractor_key":"Test"}';; esac
'''%LINK.encode()
site=http.server.ThreadingHTTPServer(('127.0.0.1',0),Page); site.daemon_threads=True; HERE='http://127.0.0.1:%d'%site.server_port; videoprogram.API,videoprogram.DOWNLOADS=HERE+'/latest',HERE+'/files'; updater.ORIGINS=(HERE,); os.environ['PATH']='/usr/bin:/bin'; threading.Thread(target=site.serve_forever,daemon=True).start()
def page(): constants.DEFAULT_TRUSTED_DOMAINS.append('127.0.0.1'); c.openNewVideo('http://127.0.0.1:%d/watch'%site.server_port)
def page_(): said=gui.chatBox.toPlainText(); ok('a page without yt-dlp offers to get it',gui.look.videoProgram.frame.isVisible() and 'Failed to recognize' not in said,said[-160:]); click(gui.look.videoProgram.getButton)
def got(): ok('one click gets it, and the video opens by itself',P('path').endswith('/watch') and P('duration')>50 and not gui.look.videoProgram.frame.isVisible(),(P('path'),P('duration'),gui.look.videoProgram.label.text()))
def stuck(): c.openNewVideo('http://127.0.0.1:%d/film.mkv'%silent.getsockname()[1])
def stuck_(): ok('it says that the link is loading',gui.nowStatus.text()=='Loading...',gui.nowStatus.text()); before.append(gui.look.video.picture.player); gui.videoAction.trigger()
def end(): old=before[-1]; ok('moving the video while a link does not answer closes the old mpv',old.handle is None and not old.ending.is_alive() and not gui.look.hasVideo); gui.close()
steps=[(3,join),(3.5,f11),(4.5,f11_),(5.5,paste),(9,space),(10.5,f),(11.5,f_),(12.5,ready),(13,pause),(13.7,chat),(14.2,type_),(15,said),(16,wiggle),(17.5,dead),(18.2,dead_),(19,double),(20,double_),(21,other),(22,other_),(22.6,other__),(23.3,button),(23.8,button_),(25,wheel),(26,wheel_),(27,wheel__),(27.3,enter),(27.8,enter_),(28.3,escape),(28.8,fullEnter),(29.8,fullEnter_),(30.6,page),(33,page_),(37,got),(37.5,stuck),(38.5,stuck_),(42.5,end)]
for when,step in steps:
    def run(step=step):
        try: step()
        except BaseException:
            import traceback; bad.append('error'); print('FAIL hands:',step.__name__,traceback.format_exc(),flush=True)
    reactor.callLater(when,run)
def picture(): import subprocess; subprocess.Popen(['spectacle','-b','-n','-f','-o',out+'.png'],stderr=subprocess.DEVNULL)
reactor.callLater(23.7,picture); reactor.callLater(49,lambda:os._exit(3)); c.start(cfg['host'],cfg['port']); gui.destroyWindows(); print('RESULT','FAIL' if bad else 'all right',flush=True)
