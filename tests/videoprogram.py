# Getting yt-dlp for SyncBloom, from pretend makers on this PC. videoprogram.py <source>
import hashlib,http.server,json,os,stat,sys,tempfile,threading
W=tempfile.mkdtemp(prefix='syncbloom-test-program-'); os.environ.update(HOME=W,XDG_DATA_HOME=W+'/data',PATH='/usr/bin:/bin'); sys.path.insert(0,sys.argv[1])
from syncplay import updater as U, videoprogram as V
bad=0
def ok(what,right,note=''):
    global bad; bad+=not right; print('ok  ' if right else 'FAIL','yt-dlp:',what,note if not right else '',flush=True)
def program(version): return b'#!/bin/sh\necho %s\n'%version.encode()+b'#'*200000
class Makers(http.server.BaseHTTPRequestHandler):
    tag='2026.02.02'; body=program(tag); digest=None; cut=None; to=None; asked=[]
    def log_message(self,*a): pass
    def do_GET(self):
        M=type(self); M.asked.append(self.path)
        if self.path!='/latest' and M.to: self.send_response(302); self.send_header('Location',M.to); self.end_headers(); return
        data=json.dumps(dict(tag_name=M.tag,assets=[dict(name=V.FILES['linux'],size=len(M.body),digest=M.digest or 'sha256:'+hashlib.sha256(M.body).hexdigest())])).encode() if self.path=='/latest' else M.body
        self.send_response(200); self.send_header('Content-Length',str(len(data))); self.end_headers(); self.wfile.write(data[:M.cut] if self.path!='/latest' else data)
def serve(): s=http.server.ThreadingHTTPServer(('127.0.0.1',0),Makers); s.daemon_threads=True; threading.Thread(target=s.serve_forever,daemon=True).start(); return 'http://127.0.0.1:%d'%s.server_port
HERE,OTHER=serve(),serve(); real=(V.DOWNLOADS,U.ORIGINS); V.API,V.DOWNLOADS,U.ORIGINS=HERE+'/latest',HERE+'/files',(HERE,)
def attempt(work=lambda:V.install(lambda p:None),**how):
    old={k:getattr(Makers,k) for k in how}; [setattr(Makers,k,v) for k,v in how.items()]
    try: work()
    except Exception as e: return e
    finally: [setattr(Makers,k,v) for k,v in old.items()]
def content(): return open(V.getFile(),'rb').read() if os.path.exists(V.getFile()) else None
def alone(): return os.listdir(V.getFolder()) in ([],['yt-dlp'])
ok('from its makers at GitHub, over https',real[0]=='https://github.com/yt-dlp/yt-dlp/releases/download' and all(o.startswith('https://') for o in real[1]))
ok('in a folder of SyncBloom',V.getFile()==W+'/data/syncbloom/programs/yt-dlp')
Makers.asked.clear(); V.update(); ok('not there: nothing is asked or downloaded without a click',Makers.asked==[] and not os.path.exists(V.getFolder()))
WRONG=(('a wrong checksum',dict(digest='sha256:'+'0'*64)),('no checksum',dict(digest='none')),('a broken off download',dict(cut=9000)),('another site',dict(to=OTHER+'/evil')),
    ('one that says another version',dict(body=program('2020.01.01'))),('one that does not start',dict(body=b'\x7fELF'+b'x'*5000)),('one that stops with an error',dict(body=b'#!/bin/sh\nexit 1\n')),('an odd version',dict(tag='../../x')))
for when in ('first time','later'):
    for what,how in WRONG:
        before=content(); error=attempt(**how); ok('%s, %s: refused, and nothing changed'%(what,when),error is not None and content()==before and alone(),(error,os.listdir(V.getFolder()) if os.path.isdir(V.getFolder()) else ''))
    if when=='first time': steps=[]; error=attempt(lambda:V.install(steps.append)); ok('a good one is put in place, and can be started',error is None and content()==Makers.body and os.stat(V.getFile()).st_mode&stat.S_IXUSR and steps[-1]==100 and alone(),error)
Makers.asked.clear(); V.update(); ok('the newest stays',Makers.asked==['/latest'],Makers.asked)
ok('a newer one takes its place',attempt(V.update,tag='2026.03.01',body=program('2026.03.01')) is None and V.getVersion(V.getFile())=='2026.03.01')
V.update(); ok('never back to an older one',V.getVersion(V.getFile())=='2026.03.01')
open(V.getFile(),'w').write('broken'); V.update(); ok('a broken one is replaced',content()==Makers.body)
os.chmod(V.getFolder(),0o500); before=content(); error=attempt(tag='2026.04.01',body=program('2026.04.01')); os.chmod(V.getFolder(),0o700); ok('a folder that can not be written',error is not None and content()==before,error)
V.letPlayerFindIt(); V.letPlayerFindIt(); ok("mpv looks there last, so someone's own goes first",os.environ['PATH']=='/usr/bin:/bin:'+V.getFolder(),os.environ['PATH'])
sys.exit(bool(bad))
