# mpv that dies while a command waits for its answer: how long is Syncplay stuck?
import sys,socket,threading,time,tempfile,os
sys.path.insert(0,sys.argv[1])
from syncplay.vendor.python_mpv_jsonipc import python_mpv_jsonipc as j
j.TIMEOUT=8  # 120 in real life
p=os.path.join(tempfile.mkdtemp(),'s'); srv=socket.socket(socket.AF_UNIX); srv.bind(p); srv.listen()
def serve(): c,_=srv.accept(); c.recv(100); c.close()
threading.Thread(target=serve,daemon=True).start()
m=j.MPVInter(p,quit_callback=lambda:None); t=time.time()
try: m.command('get_property','pause'); r='no error'
except BaseException as e: r=repr(e)
print(os.path.basename(sys.argv[1]),'stuck for %.2f s (limit set to 8 s for this test),'%(time.time()-t),r)
