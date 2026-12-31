# New versions: finding, downloading and installing them, from a pretend GitHub on this PC. update.py <source> [updates or page: with the real window]
import faulthandler,hashlib,http.server,json,os,random,socket,stat,subprocess,sys,tempfile,threading,time
faulthandler.dump_traceback_later(50,exit=True); W=tempfile.mkdtemp(prefix='syncbloom-update-test-'); mode=sys.argv[2] if len(sys.argv)>2 else ''
os.environ.update(HOME=W,XDG_CONFIG_HOME=W+'/config',XDG_DATA_HOME=W+'/data',XDG_CACHE_HOME=W+'/cache',QT_QPA_PLATFORM='offscreen',LANG='C.UTF-8',SYNCBLOOM_TEST=W); os.makedirs(W+'/config')
sys.path.insert(0,sys.argv[1]); src=sys.argv[1]
from syncplay import updater as U
bad=0
def ok(what,right,note=''):
    global bad; bad+=not right; print('ok  ' if right else 'FAIL','update:',what,note if not right else '',flush=True)
def until(check,seconds=10):
    end=time.time()+seconds
    while time.time()<end and not check(): time.sleep(.05)
    return check()

NEW=b'#!/bin/sh\nenv > "$SYNCBLOOM_TEST/started.txt.part"; mv "$SYNCBLOOM_TEST/started.txt.part" "$SYNCBLOOM_TEST/started.txt"\n'+b'#'*300000; OLD=b'#!/bin/sh\nexit 0\n'; asked=[]
class Answer(http.server.BaseHTTPRequestHandler):
    release=None; body=NEW; cut=None; to=None; slow=0
    def log_message(self,*a): pass
    def do_GET(self):
        asked.append(self.path); S=type(self)
        if self.path=='/latest':
            if S.release is None: time.sleep(4); return
            data=S.release if isinstance(S.release,bytes) else json.dumps(S.release).encode()
        elif S.to and self.path.startswith('/files/'): self.send_response(302); self.send_header('Location',S.to); self.end_headers(); return
        else: data=S.body
        self.send_response(200); self.send_header('Content-Length',str(len(data))); self.end_headers()
        data=data[:S.cut] if self.path!='/latest' else data
        try:
            for i in range(0,len(data),30000): self.wfile.write(data[i:i+30000]); time.sleep(S.slow if self.path!='/latest' else 0)
        except OSError: pass  # SyncBloom hung up, as it should when it is too much
def serve():
    s=http.server.ThreadingHTTPServer(('127.0.0.1',0),Answer); s.daemon_threads=True; threading.Thread(target=s.serve_forever,daemon=True).start(); return 'http://127.0.0.1:%d'%s.server_port
HERE,OTHER=serve(),serve()
def release(tag='v0.10',**more):
    e=dict(name='SyncBloom-Linux.AppImage',size=len(NEW),digest='sha256:'+hashlib.sha256(NEW).hexdigest(),browser_download_url=OTHER+'/evil'); e.update(more.pop('asset',{}))
    return dict(dict(tag_name=tag,draft=False,prerelease=False,assets=[dict(name='SyncBloom-Setup.exe',size=5,digest='sha256:'+'0'*64),e]),**more)
real=(U.API,U.DOWNLOADS,U.ORIGINS)
U.API,U.DOWNLOADS,U.ORIGINS,U.syncbloom_version=HERE+'/latest',HERE+'/files',(HERE,),'0.9'
folder=W+'/my apps'; os.makedirs(folder+'/mount'); app=folder+'/SyncBloom mine.AppImage'
def fresh():
    with open(app,'wb') as f: f.write(OLD)
    os.chmod(app,0o744)
def content(path=app):
    with open(path,'rb') as f: return f.read()
def leftovers(): return [n for n in os.listdir(folder) if n not in ('mount','SyncBloom mine.AppImage')]
def pretend():  # What the AppImage and PyInstaller set
    sys.frozen=True; sys.executable=folder+'/mount/SyncBloom'; os.environ.update(APPIMAGE=app,APPDIR=folder+'/mount',_PYI_ARCHIVE_FILE='x')
def stop(work):
    """The name of the message someone gets, or what else came out of it."""
    try: return work()
    except U.UpdateError as e: return e.name
    except Exception as e: return type(e)

def rules():
    ok('only this project at GitHub, only https',real==('https://api.github.com/repos/RobinMiljoen/SyncBloom-Syncplay/releases/latest','https://github.com/RobinMiljoen/SyncBloom-Syncplay/releases/download',real[2]) and all(o.startswith('https://') and o.endswith(('github.com','.githubusercontent.com')) for o in real[2]))
    def newest(value): Answer.release=value; return U.getNewest()
    ok('0.10 is newer than 0.9',newest(release()).version=='0.10')
    ok('the same or an older one is not offered',[newest(release(t)) for t in ('v0.9','v0.9.0','v0.8.9','v0.1')]==[None]*4)
    U.syncbloom_version='0.10'; ok('0.9 is older than 0.10',newest(release('v0.9')) is None); U.syncbloom_version='0.9'
    ok('a draft or prerelease is not offered',newest(release(prerelease=True)) is None and newest(release(draft=True)) is None)
    odd=[b'<html>',b'',b'\xff\xfe',b'[]',b'null',b'5',b'{}',b'['*100000,release('nightly'),release('v1.0/../x'),release('v1.0\n'),release(5),release('v٣'),b' '*3000000]
    wrong=[]
    for o in odd:
        Answer.release=o; r=stop(U.getNewest)
        if not (isinstance(r,type) and issubclass(r,Exception)): wrong.append((o[:20],r))
    ok('an odd answer is an error, not an update',not wrong,wrong)
    r=random.Random(5); values=[None,True,-1,10**30,'','x','sha256:','é'*9,[],{},[None],[[]],{'name':'SyncBloom-Linux.AppImage'}]; wrong=[]
    for _ in range(300):
        x=release(); [x.__setitem__(k,r.choice(values)) for k in r.sample(['draft','prerelease','assets','tag_name'],r.randrange(1,4))]
        if r.random()<.5: x['assets']=[r.choice(values),dict(name='SyncBloom-Linux.AppImage',size=r.choice(values),digest=r.choice(values))]
        Answer.release=x
        try:
            n=U.getNewest(); good=x['assets']==release()['assets'] and not x['draft'] and not x['prerelease']
            if n and (stop(lambda:U.install(n,[].append)) is None)!=good: wrong.append((x,'installed' if not good else 'refused'))
            if (content()==NEW)!=(n is not None and good) or leftovers(): wrong.append((x,'files'))
            if n and good: fresh()
        except ValueError: pass
        except Exception as e: wrong.append((x,repr(e)))
    ok('300 odd releases: never a crash, only a whole one is installed',not wrong,wrong[:2]); until(lambda:os.path.exists(W+'/started.txt'),2); time.sleep(.5); [os.remove(W+'/'+f) for f in os.listdir(W) if f.startswith('started')]
    Answer.release=None; t=U.TIMEOUT; U.TIMEOUT=1; b=time.time(); ok('no answer: gives up',isinstance(stop(U.getNewest),type) and time.time()-b<3); U.TIMEOUT=t
    U.API='http://127.0.0.1:9/latest'; ok('nobody there',isinstance(stop(U.getNewest),type)); U.API=HERE+'/latest'
    def tryIt(asset={},**server):
        fresh(); Answer.release=release(asset=asset); n=U.getNewest(); [setattr(Answer,k,v) for k,v in server.items()]; asked.clear(); steps=[]
        result=stop(lambda:U.install(n,steps.append)); [setattr(Answer,k,v) for k,v in dict(body=NEW,cut=None,to=None).items()]
        return result,content()==OLD and not leftovers(),steps
    ok('wrong digest: not installed',tryIt(body=NEW[:-1]+b'x')[:2]==('new-version-wrong-error',True))
    ok('no or an odd digest: not even downloaded',all(tryIt(dict(digest=d))[:2]==('new-version-wrong-error',True) and not asked for d in (None,'','md5:abc','sha256:'+'g'*64,'sha256:'+'0'*63,7)))
    ok('broken off: the old one stays, and it can be tried again',tryIt(cut=100000)[:2]==('new-version-broken-error',True) and U.UpdateError('new-version-broken-error').again and not U.UpdateError('new-version-wrong-error').again)
    r=tryIt(body=NEW+b'x'*9000000); ok('more than it should be: stops',r[:2]==('new-version-wrong-error',True) and max(r[2])<=100,r)
    ok('far too big: not even downloaded',tryIt(dict(size=U.MAX_SIZE+1))[:2]==('new-version-wrong-error',True) and not asked)
    ok('sent on to an unknown site: refused',tryIt(to=OTHER+'/x')[:2]==('new-version-broken-error',True) and '/x' not in asked)
    ok('sent on to a site of GitHub: fine',(U.__setattr__('ORIGINS',(HERE,OTHER)),tryIt(to=OTHER+'/x')[0] is None and content()==NEW,U.__setattr__('ORIGINS',(HERE,)))[1]); until(lambda:os.path.exists(W+'/started.txt')); os.remove(W+'/started.txt')
    os.chmod(folder,0o555); r=tryIt()[:2]; ok('folder not writable: says so',r==('new-version-folder-error',True) and not asked,r); os.chmod(folder,0o755)
    old=folder+'/'+U.PREFIX+'old'; open(old,'w').close(); os.utime(old,(1,1)); young=folder+'/'+U.PREFIX+'young'; open(young,'w').close(); U.removeLeftovers(); ok('a leftover of an earlier try is removed, one that may be busy is not',leftovers()==[U.PREFIX+'young']); os.remove(young)
    result,_,steps=tryIt(); started=until(lambda:os.path.exists(W+'/started.txt'))
    ok('the new one is in place and was started',result is None and content()==NEW and started and stat.S_IMODE(os.stat(app).st_mode)==0o744 and not leftovers(),(result,started))
    ok('progress up to 100, from the address we chose ourselves',steps[-1:]==[100] and steps==sorted(set(steps)) and asked==['/files/v0.10/SyncBloom-Linux.AppImage'],(steps,asked))
    e=dict(l.rstrip('\n').split('=',1) for l in open(W+'/started.txt') if '=' in l); ok('without the settings of the old one',not [k for k in e if k.startswith('_PYI') or k in ('APPDIR','APPIMAGE')])
    os.environ['APPDIR']='/somewhere/else'; a=U.getOwnFile(); pretend(); b=U.getOwnFile(); del sys.frozen; c=U.getOwnFile(); pretend()
    ok('another app\'s AppImage, or the source folder, is never replaced',(a,b,c)==(None,os.path.realpath(app),None),(a,b,c))

def window():
    subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc=s=320x180:r=24:d=60','-c:v','libx264','-preset','ultrafast',W+'/clip.mkv'],check=True)
    with socket.socket() as x: x.bind(('127.0.0.1',0)); port=x.getsockname()[1]
    server=subprocess.Popen([sys.executable,os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/syncplayServer.py','--port',str(port),'--ipv4-only'],stdout=subprocess.DEVNULL)
    sys.argv=['x','-a','127.0.0.1:%d'%port,'-n','robin','-r','room','--player-path','/usr/bin/mpv','--no-store',W+'/clip.mkv','--','--vo=null','--ao=null']
    from syncplay import ui; from syncplay.ui import look; from syncplay.ui.ConfigurationGetter import ConfigurationGetter
    light=mode=='page'; look.getColours=lambda:look.LIGHT if light else look.DARK; look.UPDATE_CHECK_DELAY=500 if light else 999999
    os.makedirs(W+'/config',exist_ok=True)
    with open(W+'/config/syncbloom.ini','w') as f: f.write('[client_settings]\nforceguiprompt = False\n[general]\nlanguage = en\n')
    cfg=ConfigurationGetter().getConfiguration()
    from syncplay.client import SyncplayClient
    from PySide6 import QtWidgets
    gui=ui.getUi(graphical=True,passedBar=cfg.get('menuBar')); c=SyncplayClient(cfg['playerClass'],gui,cfg); gui.addClient(c); n=gui.look.update; gui.resize(720,420)
    from twisted.internet import reactor
    pages=[]; look.QtGui.QDesktopServices.openUrl=lambda url: pages.append(url.toString())
    def snap(name): gui.grab().save(W+'/%s-%s.png'%(mode,name))
    def buttons(): return [b.text() for b in (n.doButton,n.laterButton) if b.isVisible()]
    def menu(): next(a for a in gui.menuButton.menu().actions() if a.text()=='Check for updates').trigger()
    def seen(text): return n.frame.isVisible() and text in n.label.text()
    def steps():
        """Every yield waits until that is true, the window goes on in the meantime."""
        if light:
            Answer.release=b'<html>'; yield lambda:'new version' in gui.outputbox.toPlainText(); ok('window: an odd answer at the start is only in the log',not n.frame.isVisible() and 'new version' not in gui.chatBox.toPlainText())
            menu(); yield lambda:seen('Could not'); ok('window: but says so when you ask',buttons()==['Open the download page','Close']); snap('failed')
            Answer.release=release('v0.9'); menu(); yield lambda:seen('You have the newest version'); ok('window: newest version',buttons()==['Close']); snap('newest'); n.laterButton.click(); ok('window: Close hides it',not n.frame.isVisible())
            Answer.release=release(); menu(); yield lambda:seen('SyncBloom 0.10 is out.'); ok('window: from the source folder it opens the page',buttons()==['Open the download page','Later']); snap('source'); asked.clear(); n.doButton.click()
            ok('window: the right page, nothing downloaded',pages==['https://github.com/RobinMiljoen/SyncBloom-Syncplay/releases/latest'] and not asked); gui.close(); return
        yield lambda:c._player and c.userlist.currentUser.file; pretend(); n.timer.start(500)  # mpv has to be open first, pretending would confuse that
        yield lambda:seen('SyncBloom 0.10 is out.'); ok('window: a new version shows by itself, nothing downloaded yet',buttons()==['Update','Later'] and asked==['/latest'],(buttons(),asked)); snap('offer')
        n.laterButton.click(); ok('window: Later hides it',not n.frame.isVisible()); menu(); yield lambda:seen('is out')
        Answer.cut=100000; n.doButton.click(); yield lambda:seen('stopped'); ok('window: broken off, Update is still there',buttons()==['Update','Later'] and content()==OLD); snap('broken'); Answer.cut=None
        os.chmod(folder,0o555); n.doButton.click(); yield lambda:seen('folder'); ok('window: folder not writable, offers the page',buttons()==['Open the download page','Later']); snap('folder'); os.chmod(folder,0o755); menu(); yield lambda:seen('is out')
        Answer.slow=.15; n.doButton.click(); n.doButton.click(); yield lambda:seen('Downloading SyncBloom 0.10:') and '0%' not in n.label.text()[-3:-1]+'%'; ok('window: shows how far it is',buttons()==[]); snap('busy')
        yield lambda:content()==NEW
        yield lambda:not c._running
        ok('window: closes by itself after that',not gui.isVisible())
    if not light: fresh(); Answer.release=release()
    else: Answer.release=b'<html>'
    flow=steps(); waiting=[None,time.time()]
    def tick():
        try:
            if waiting[0] is None or waiting[0](): waiting[:]=[next(flow),time.time()]
            elif time.time()-waiting[1]>12: raise RuntimeError('waited too long, the bar says: '+n.label.text()+str((n.frame.isVisible(),gui.isVisible())))
        except StopIteration: return
        except Exception as e: ok('window: '+repr(e),False); snap('fail'); gui.close(); return
        reactor.callLater(.05,tick)
    reactor.callLater(.1,tick); began=time.time(); c.start(cfg['host'],cfg['port']); gui.destroyWindows()
    server.kill()
    if not light:
        ok('window: the new one was started, once',until(lambda:os.path.exists(W+'/started.txt')) and asked.count('/files/v0.10/SyncBloom-Linux.AppImage')==2,asked)
        ok('window: mpv is closed too',until(lambda:subprocess.run(['pgrep','-f','[m]pv.*'+W],stdout=subprocess.DEVNULL).returncode==1,5))
        ok('window: size and place are saved',any('MainWindow' in names for _,_,names in os.walk(W+'/config')) or any(f.startswith('MainWindow') for _,_,fs in os.walk(W+'/config') for f in fs))
    print('pictures in',W)

if mode: window()
else: pretend(); fresh(); rules()
sys.stdout.flush(); os._exit(bool(bad))
