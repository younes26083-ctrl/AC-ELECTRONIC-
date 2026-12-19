import http.client
import os
import threading
import unittest
from unittest.mock import patch
import kaufhilfe as guides
from test_server import env, offer
import server

class TestGuides(unittest.TestCase):
    def test_preview(self):
        o=offer(title="Black trousers <test>", image_url='https://cdn.example.com/item.jpg')
        with patch.dict(os.environ,env([o],AC_STUDY_MODE="yes"),clear=True), patch.object(server,"sync_status",return_value={"networks":{"awin":{"state":"ok"}}}),server.ThreadingHTTPServer(("127.0.0.1",0),server.Handler) as httpd:
            threading.Thread(target=httpd.serve_forever,daemon=True).start()
            c=http.client.HTTPConnection(*httpd.server_address,timeout=4)
            def get(path,code=200):
                c.request("GET",path)
                r=c.getresponse()
                self.assertEqual(code,r.status)
                return r.read()
            try:
                self.assertIn(b'href="/hose"',get('/'))
                for slug in guides.GUIDES:
                    self.assertIn((server.PUBLIC_URL+slug).encode(), get('/sitemap.xml'))
                    self.assertIn(b'<output',get('/'+slug))
                    self.assertTrue(get('/ratgeber/'+slug+'.jpg').startswith(b'\xff\xd8'))
                with patch("builtins.print") as log:
                    h=get('/hose?utm_source=tiktok&utm_medium=organic&utm_campaign=vergleich_de&utm_content=hose&private=secret').decode()
                    self.assertIn('Black trousers &lt;test&gt;',h)
                    self.assertIn(server.product_path(o)+'?via=hose-tt',h)
                    self.assertNotIn('secret',h)
                    self.assertNotIn(o['url'],h)
                    self.assertNotIn('secret',str(log.call_args_list))
                    log.assert_any_call('guide_event hose guide tiktok',flush=True)
                    get(server.product_path(o)+'?via=hose-tt')
                    log.assert_any_call('guide_event hose detail tiktok',flush=True)
                self.assertIn(b'/#produkte',get('/product/'+'f'*24,404))
                self.assertNotIn(b'?via=',get('/reise'))
                self.assertFalse(server.commercial_ready())
            finally:
                c.close()
                httpd.shutdown()

    def test_filtering(self):
        for k,t,bad in [('hose','Black pants','Black shoes'),('reise','Austria eSIM 1 GB','France eSIM 1 GB'),('tasten','ISO Keyboard','Keyboard Carrying Case')]:
            o=offer(title=t)
            self.assertEqual([o],list(guides.selection(k,[offer(title=bad),o,o],server.product_path)))
        self.assertFalse(list(guides.selection('hose',[offer(title="Blue pants",market="IT")],server.product_path)))
        self.assertFalse(guides.tagged('utm_source=tiktok','hose'))
