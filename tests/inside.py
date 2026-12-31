# The video inside the room window, with real drawing on an invisible screen: screen.sh <folder> python inside.py <source> <port> <out> <media> [hdr]
import sys,os,time,subprocess
src,port,out,V=sys.argv[1:5]; hdr='hdr' in sys.argv[5:]; sys.path.insert(0,src)
sys.argv=['syncplay','-a','127.0.0.1:'+port,'-n','robin','-r','room','--player-path','/usr/bin/mpv','--no-store',V+'/clip.mkv','--','--ao=null','--log-file='+out+'-mpv.log']
from syncplay.ui import video
from syncplay import constants; constants.DEBUG_MODE=True  # So a failure can be explained
if hdr: video.isHdrOn=lambda screen: True
from syncplay import ui; from syncplay.ui.ConfigurationGetter import ConfigurationGetter
cfg=ConfigurationGetter().getConfiguration(); cfg['mediaSearchDirectories']=[V]
from syncplay.client import SyncplayClient
gui=ui.getUi(graphical=True,passedBar=cfg.get('menuBar')); c=SyncplayClient(cfg['playerClass'],gui,cfg); gui.addClient(c)
from twisted.internet import reactor
from PySide6 import QtCore,QtGui
from PySide6.QtCore import Qt
t0=time.time(); bad=[]
def ok(what,right,note=''):
    print('ok  ' if right else 'FAIL','inside:',what,note,flush=True)
    if not right: bad.append(what)
def shot(name): subprocess.Popen(['spectacle','-b','-n','-f','-o',out+'-'+name+'.png'],stderr=subprocess.DEVNULL)
def P(name): return c._player._listener.mpvpipe.command('get_property',name)
def window(): return gui.look.video.picture
def key(k,t=''):
    for kind in (QtCore.QEvent.KeyPress,QtCore.QEvent.KeyRelease): QtCore.QCoreApplication.sendEvent(window(),QtGui.QKeyEvent(kind,k,Qt.NoModifier,t))
def mouse(kind,button): p=QtCore.QPointF(300,200); QtCore.QCoreApplication.sendEvent(window(),QtGui.QMouseEvent(kind,p,p,button,button,Qt.NoModifier))
def doubleClick():
    mouse(QtCore.QEvent.MouseMove,Qt.NoButton)
    for kind in (QtCore.QEvent.MouseButtonPress,QtCore.QEvent.MouseButtonDblClick): mouse(kind,Qt.LeftButton); mouse(QtCore.QEvent.MouseButtonRelease,Qt.LeftButton)
def fits(): return (P('osd-dimensions/w'),P('osd-dimensions/h'))==window().size().toTuple()
def start(): ok('mpv draws in our window',P('current-vo')=='libmpv' and gui.look.hasVideo and fits(),window().size().toTuple()); ok('HDR only when the screen has it',P('target-trc')==('pq' if hdr else 'auto')); ok('the chat is next to it',gui.chatBox.isVisible() and gui.chatInput.isVisible() and not gui.look.middle.isVisible()); shot('start'); key(Qt.Key_Space,' ')
def played(): ok('the space bar plays',not c.getPlayerPaused() and c.getPlayerPosition()>1); ok('the screen stays on',gui.look.video.awake is not None and gui.look.video.awake.isConnected()); key(Qt.Key_Space,' ')
def paused(): ok('and pauses',c.getPlayerPaused()); ok('and the screen may go off again',gui.look.video.awake is None); doubleClick()
def full(): ok('mouse and picture are in step',P('mouse-pos')['x']==300 and P('mouse-pos')['y']==200); ok('a double click fills the screen, with only the video',gui.isFullScreen() and window().size().toTuple()==(1280,800) and fits() and not gui.look.top.isVisible() and not gui.look.side.isVisible()); shot('full'); key(Qt.Key_Escape)
def back(): ok('Escape goes back',not gui.isFullScreen() and gui.look.top.isVisible() and gui.look.side.isVisible() and fits()); gui.showFullScreen(); gui.look.setFullScreen(False); c.openNewVideo(V+'/clip2.mkv')
def next_(): ok('the next video, at 0:00',P('path').endswith('clip2.mkv') and P('time-pos')<1); key(Qt.Key_F,'f')
def keyF(): ok('f does that too',gui.isFullScreen()); key(Qt.Key_Q,'q')
def closed(): ok('q closes the video, not the app, and leaves full screen',not gui.isFullScreen() and c._player is None and gui.closedFrame.isVisible() and window().player is None); gui.openPlayerButton.click()
def again(): ok('it opens again',P('current-vo')=='libmpv' and P('path').endswith('clip2.mkv')); c.setPosition(30); gui.videoAction.trigger()
def own(): ok('the menu gives it an own window',P('current-vo')!='libmpv' and not gui.look.hasVideo and gui.look.middle.isVisible() and P('path').endswith('clip2.mkv')); gui.videoAction.trigger()
def inside(): ok('and brings it back',P('current-vo')=='libmpv' and gui.look.hasVideo and P('path').endswith('clip2.mkv')); dict(gui.look.glowChoices)[500].trigger()
def glows(): ok('the glow is on when the screen has HDR, else not',([os.path.basename(p) for p in P('glsl-shaders')],P('current-vo'))==(['anime-glow.glsl'] if hdr else [],'libmpv')); ok('and is as bright as chosen',not hdr or str(P('glsl-shader-opts').get('peak'))=='500'); shot('glow'); dict(gui.look.glowChoices)[0].trigger()
def otherScreen(): ok('and off again',P('glsl-shaders')==[] and P('current-vo')=='libmpv'); video.isHdrOn=lambda screen: not hdr; window().checkHdr()
def moved(): ok('on a screen without or with HDR the video changes along',P('target-trc')==('auto' if hdr else 'pq') and fits()); key(Qt.Key_Space,' '); shot('moved')
def end(): colours=len({QtGui.QImage(out+'-moved.png').pixel(x,y) for x in range(100,800,50) for y in range(250,600,50)}); ok('and is still visible',colours>4,colours); gui.close()
for when,step in ((4,start),(6,played),(7,paused),(9,full),(10.5,back),(13,next_),(14.5,keyF),(16,closed),(19,again),(23,own),(27,inside),(29,glows),(31,otherScreen),(33,moved),(35,end)):
    def run(step=step):
        try: step()
        except BaseException:
            import traceback; bad.append('error'); print('FAIL inside:',step.__name__,traceback.format_exc(),flush=True)
    reactor.callLater(when,run)
reactor.callLater(48,lambda:os._exit(3)); c.start(cfg['host'],cfg['port']); gui.destroyWindows(); print('RESULT','FAIL' if bad else 'all right',flush=True)
