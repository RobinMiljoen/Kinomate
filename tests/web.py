# Stands in for Stremio's own server: same kind of address, with seeking (Range)
import http.server,os,re
V=os.environ['S']+'/media/clip2.mkv'
class H(http.server.BaseHTTPRequestHandler):
    protocol_version='HTTP/1.1'
    def log_message(s,*a): pass
    def do_HEAD(s): s.go(False)
    def do_GET(s): s.go(True)
    def go(s,b):
        n=os.path.getsize(V); m=re.match(r'bytes=(\d+)-(\d*)',s.headers.get('Range','')); a=int(m[1]) if m else 0; e=int(m[2]) if m and m[2] else n-1
        s.send_response(206 if m else 200); s.send_header('Content-Type','video/x-matroska'); s.send_header('Accept-Ranges','bytes'); s.send_header('Content-Length',str(e-a+1))
        if m: s.send_header('Content-Range',f'bytes {a}-{e}/{n}')
        s.end_headers()
        if b:
            f=open(V,'rb'); f.seek(a)
            try: s.wfile.write(f.read(e-a+1))
            except OSError: pass
http.server.ThreadingHTTPServer(('127.0.0.1',int(os.environ.get('WEBPORT','21470'))),H).serve_forever()
