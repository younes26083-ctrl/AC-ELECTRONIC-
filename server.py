import os, hmac, base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
HTML = Path(__file__).with_name("index.html").read_bytes()
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        headers={"Cache-Control":"no-store","X-Robots-Tag":"noindex, nofollow","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer"}
        def send(status,body,typ="text/plain; charset=utf-8",extra=None):
            self.send_response(status)
            for k,v in {**headers,**(extra or {})}.items(): self.send_header(k,v)
            self.send_header("Content-Type",typ)
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        if self.path=="/health": return send(200,b"ok")
        user,password=os.getenv("PREVIEW_USER"),os.getenv("PREVIEW_PASSWORD")
        if not user or not password: return send(503,b"Private preview not configured")
        expected=b"Basic "+base64.b64encode((user+":"+password).encode("utf-8"))
        actual=self.headers.get("Authorization","").encode("utf-8")
        if not hmac.compare_digest(actual,expected): return send(401,b"Private preview",extra={"WWW-Authenticate":'Basic realm="AC GlobalShop Preview"'})
        if self.path!="/": return send(404,b"Not found")
        return send(200,HTML,"text/html; charset=utf-8")
ThreadingHTTPServer(("0.0.0.0",int(os.environ.get("PORT","8080"))),Handler).serve_forever()
