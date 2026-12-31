# A keyboard and a mouse on the invisible screen of screen.sh. KDE gives this input to the windows, just like that of a real hand.
# Only for that screen: it refuses any other.
import os,socket,struct,time
KEYS=dict(esc=1,space=57,f=33,f11=87,q=16,enter=28,a=30,s=31,right=106,m=50)
class Hands:
    def __init__(self):
        assert os.environ['WAYLAND_DISPLAY']=='syncbloom' and '/syncbloom-test.' in os.environ['XDG_RUNTIME_DIR']
        self.s=socket.socket(socket.AF_UNIX); self.s.connect(os.environ['XDG_RUNTIME_DIR']+'/syncbloom'); self.s.settimeout(5)
        self.send(1,1,struct.pack('I',2)); self.send(1,0,struct.pack('I',3)); data=b''; found=None
        while True:  # The list of what the screen offers, until "done" for number 3
            piece=self.s.recv(65536); assert piece,'KDE closed the connection'; data+=piece
            while len(data)>=8:
                who,what=struct.unpack('II',data[:8]); size=what>>16
                if len(data)<size: break
                body,data=data[8:size],data[size:]
                if who==2 and what&0xffff==0:
                    name,length=struct.unpack('II',body[:8]); kind=body[8:8+length-1].decode()
                    if kind=='org_kde_kwin_fake_input': found=(name,struct.unpack('I',body[-4:])[0])
                if who==3: data=None; break
            if data is None: break
        assert found,'KDE does not offer test input'
        self.send(2,0,struct.pack('I',found[0])+self.text('org_kde_kwin_fake_input')+struct.pack('II',min(found[1],4),4)); self.send(4,0,self.text('SyncBloom test')+self.text('test'))
    def text(self,t): b=t.encode()+b'\0'; return struct.pack('I',len(b))+b+b'\0'*(-len(b)%4)
    def send(self,who,what,body=b''): self.s.sendall(struct.pack('II',who,(8+len(body))<<16|what)+body)
    def move(self,x,y): self.send(4,9,struct.pack('ii',int(x*256),int(y*256)))
    def button(self,down,code=0x110): self.send(4,2,struct.pack('II',code,int(down)))
    def click(self,x=None,y=None,times=1):
        if x is not None: self.move(x-3,y-3); self.move(x,y)
        for _ in range(times): self.button(True); time.sleep(.03); self.button(False); time.sleep(.03)
    def key(self,name):
        for down in (1,0): self.send(4,10,struct.pack('II',KEYS[name],down)); time.sleep(.02)
