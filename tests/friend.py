# Pretend friend: speaks Syncplay's protocol, keeps "watching", logs what the room does to them.
import socket,json,time,sys,threading
port,room,log=int(sys.argv[1]),sys.argv[2],open(sys.argv[3],'w',buffering=1); me=sys.argv[4] if len(sys.argv)>4 else "friend"
t0=time.time(); pos=float(sys.argv[5]) if len(sys.argv)>5 else 0.0; paused=sys.argv[6:]!=['playing']; last=time.time(); cignore=0
def L(*a): print('%6.2f'%(time.time()-t0),*a,file=log)
s=socket.create_connection(('127.0.0.1',port)); f=s.makefile('r')
lock=threading.Lock()
def send(o):
    with lock: s.sendall((json.dumps(o)+'\r\n').encode())
def cur(): return pos if paused else pos+time.time()-last
def seek(p=None,pa=None):
    global pos,paused,last,cignore
    pos=cur() if p is None else p; last=time.time()
    if pa is not None: paused=pa
    cignore+=1
    send({"State":{"ignoringOnTheFly":{"client":cignore},"playstate":{"position":pos,"paused":paused,"doSeek":p is not None},"ping":{"clientLatencyCalculation":time.time(),"clientRtt":0}}})
def cmds():
    for l in sys.stdin:
        c=l.split()
        if not c: continue
        L('CMD',l.strip())
        if c[0]=='play': seek(pa=False)
        if c[0]=='seek': seek(p=float(c[1]))
        if c[0]=='pause': seek(pa=True)
        if c[0]=='list': send({'Set':{'playlistChange':{'files':c[1:]}}}); send({'Set':{'playlistIndex':{'index':len(c)-2}}})
        if c[0]=='say': send({'Chat':' '.join(c[1:])})
        if c[0]=='file': send({'Set':{'file':{'name':c[1],'duration':float(c[2]),'size':0}}})
        if c[0]=='pos': L('POS',round(cur(),2),'paused',paused)
threading.Thread(target=cmds,daemon=True).start()
send({"Hello":{"username":me,"room":{"name":room},"version":"1.2.255","realversion":"1.7.6","features":{"sharedPlaylists":True,"chat":True,"readiness":True,"featureList":True,"managedRooms":True,"uiMode":"GUI"}}})
for line in f:
    m=json.loads(line)
    if 'Hello' in m:
        send({"Set":{"file":{"name":"clip.mkv","duration":180.0,"size":1}}}); send({"Set":{"ready":{"isReady":True,"manuallyInitiated":True}}}); L('hello')
    if 'Set' in m: L('SET',json.dumps(m['Set'])[:400])
    if 'State' in m:
        st=m['State']; ig=st.get('ignoringOnTheFly',{}); ps=st.get('playstate',{}); si=ig.get('server',0)
        if ig.get('client')==cignore: cignore=0
        if cignore==0 or si:
            if ps.get('setBy') not in (None,me) :
                d=ps['position']-cur()
                if ps['paused']!=paused or ps.get('doSeek') or abs(d)>4:
                    L('ROOM CHANGED BY',ps['setBy'],'position',round(ps['position'],2),'mine',round(cur(),2),'paused',ps['paused'],'seek',ps.get('doSeek'))
                    pos=ps['position']; paused=ps['paused']; last=time.time()
        r={"ping":{"latencyCalculation":st.get('ping',{}).get('latencyCalculation'),"clientLatencyCalculation":time.time(),"clientRtt":0},"playstate":{"position":cur(),"paused":paused}}
        if si: r["ignoringOnTheFly"]={"server":si}
        send({"State":r})
