import os, hmac, hashlib, time, secrets
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from http.cookies import SimpleCookie
HTML = Path(__file__).with_name("index.html").read_bytes()
LOGIN = """<!doctype html><html lang="ar" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>AC GlobalShop AI</title><style>body{margin:0;background:#f2f6fa;font:16px system-ui;color:#12243c;display:grid;place-items:center;min-height:100vh}main{box-sizing:border-box;width:min(92%,420px);background:white;border-radius:20px;padding:32px;box-shadow:0 12px 40px #142c4920}h1{font-size:26px;direction:ltr}p{line-height:1.6}label{display:block;margin:16px 0 6px}input,button{box-sizing:border-box;width:100%;border:1px solid #c5d0dc;padding:14px;border-radius:10px;font:inherit}input{direction:ltr}button{background:#087c76;color:white;border:0;margin-top:22px;font-weight:700}</style><main><h1>AC GlobalShop AI</h1><p>مرحباً بك. هذه معاينة خاصة قبل الإطلاق التجاري.</p><form method="post" action="/login"><label for="u">اسم المستخدم</label><input id="u" name="user" autocomplete="username" value="owner" required><label for="p">كلمة المرور</label><input id="p" name="password" type="password" autocomplete="current-password" required><button>دخول إلى المتجر</button></form></main></html>"""
def credentials():
    return os.getenv("PREVIEW_USER",""),os.getenv("PREVIEW_PASSWORD","")
def signature(value,password):
    return hmac.new(password.encode(),value.encode(),hashlib.sha256).hexdigest()
def token(password):
    value=str(int(time.time())+43200)+"."+secrets.token_hex(16)
    return value+"."+signature(value,password)
class Handler(BaseHTTPRequestHandler):
    def send_body(self,status,body,typ="text/plain; charset=utf-8",extra=None):
        self.send_response(status)
        headers={"Cache-Control":"no-store","X-Robots-Tag":"noindex, nofollow","X-Content-Type-Options":"nosniff","Referrer-Policy":"no-referrer","X-Frame-Options":"DENY"}
        for k,v in {**headers,**(extra or {})}.items(): self.send_header(k,v)
        self.send_header("Content-Type",typ)
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def login_page(self,failed=False):
        body=LOGIN.replace("<form",'<p style="color:#a52626">بيانات الدخول غير صحيحة. حاول مجدداً.</p><form',1) if failed else LOGIN
        return self.send_body(200,body.encode(),"text/html; charset=utf-8")
    def authorized(self,password):
        try:
            cookies=SimpleCookie(self.headers.get("Cookie",""))
            value,mac=cookies["acpreview"].value.rsplit(".",1)
            expiry=int(value.split(".",1)[0])
            return int(time.time())<expiry<=int(time.time())+43200 and hmac.compare_digest(mac,signature(value,password))
        except (KeyError,ValueError,TypeError): return False
    def do_GET(self):
        path=urlsplit(self.path).path
        if path=="/health": return self.send_body(200,b"ok")
        user,password=credentials()
        if not user or not password: return self.send_body(503,b"Private preview not configured")
        if path not in ("/","/login"): return self.send_body(404,b"Not found")
        if not self.authorized(password): return self.login_page()
        return self.send_body(200,HTML,"text/html; charset=utf-8")
    def do_POST(self):
        if urlsplit(self.path).path!="/login": return self.send_body(404,b"Not found")
        user,password=credentials()
        if not user or not password: return self.send_body(503,b"Private preview not configured")
        try:
            n=int(self.headers.get("Content-Length","0"))
            if not 0<n<=4096: return self.send_body(400,b"Bad request")
            form=parse_qs(self.rfile.read(n).decode(),max_num_fields=4)
            valid=hmac.compare_digest(form.get("user",[""])[0].encode(),user.encode()) & hmac.compare_digest(form.get("password",[""])[0].encode(),password.encode())
        except (ValueError,UnicodeError): return self.send_body(400,b"Bad request")
        if not valid:
            time.sleep(0.5)
            return self.login_page(True)
        return self.send_body(303,b"",extra={"Location":"/","Set-Cookie":"acpreview="+token(password)+"; Path=/; Max-Age=43200; Secure; HttpOnly; SameSite=Strict"})
ThreadingHTTPServer(("0.0.0.0",int(os.environ.get("PORT","8080"))),Handler).serve_forever()
