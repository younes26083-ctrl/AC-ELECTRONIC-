import os
import unittest
from unittest.mock import patch
import threading
import http.client
from xml.etree import ElementTree as ET
import server as s
from test_server import env,offer

class LegalPreviewTests(unittest.TestCase):
    def test_requires_full_approval_and_never_enables_sales(self):
        for config in ({}, {"AC_PREVIEW_LEGAL_APPROVED":"yes"},
                       {"AC_PREVIEW_IMPRINT_TEXT":"Test","AC_PREVIEW_PRIVACY_TEXT":"Test"}):
            with patch.dict(os.environ, config, clear=True):
                self.assertFalse(s.preview_legal_ready())
                self.assertEqual(s.preview_legal_links(b"<body></body>"), b"<body></body>")
        cfg=env([offer()],AC_STUDY_MODE="yes",AC_PREVIEW_LEGAL_APPROVED="yes",
                AC_PREVIEW_IMPRINT_TEXT="<script>fixture</script>",
                AC_PREVIEW_PRIVACY_TEXT="Fixture notice",AC_PUBLIC_COMMERCIAL_APPROVED="yes")
        with patch.dict(os.environ,cfg,clear=True):
            self.assertTrue(s.preview_legal_ready())
            self.assertFalse(s.commercial_ready())
            self.assertIn(b"&lt;script&gt;fixture",s.preview_legal_page("/impressum"))
            self.assertNotIn(b"<script>fixture",s.preview_legal_page("/impressum"))
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                client=http.client.HTTPConnection(*httpd.server_address)
                try:
                    for path in ("/", "/study", "/impressum", "/datenschutz",
                                 s.product_path(s.approved_offers()[0])):
                        client.request("GET",path)
                        response=client.getresponse(); body=response.read()
                        self.assertEqual(response.status,200,path)
                        self.assertIn(b'href="/impressum"',body,path)
                        self.assertIn(b'href="/datenschutz"',body,path)
                        self.assertNotIn(b'rel="sponsored',body,path)
                        if path == "/study":
                            self.assertNotIn(b'https://wa.me/', body, path)
                        else:
                            self.assertEqual(body.count(b'href="https://wa.me/491746565087"'),1,path)
                            self.assertIn(b'href="mailto:ac.engeneering@outlook.com"',body,path)
                            self.assertIn(b'rel="noopener noreferrer" target="_blank"', body,path)
                            self.assertNotIn(b'src="https://wa.me/',body,path)
                    client.request("HEAD","/impressum")
                    response=client.getresponse()
                    self.assertEqual(response.status,200)
                    self.assertEqual(response.read(),b"")
                    client.request("GET","/sitemap-urls.xml")
                    response=client.getresponse()
                    self.assertEqual(response.status,200)
                    xml=ET.fromstring(response.read())
                    ns={"s":"http://www.sitemaps.org/schemas/sitemap/0.9"}
                    urls=[x.text for x in xml.findall("s:url/s:loc",ns)]
                    self.assertIn(s.PUBLIC_URL+"impressum",urls)
                    self.assertIn(s.PUBLIC_URL+"datenschutz",urls)
                    self.assertIn(s.PUBLIC_URL.rstrip("/")+s.product_path(s.approved_offers()[0]),urls)
                    self.assertNotIn("image:image",ET.tostring(xml).decode())
                finally:
                    client.close();httpd.shutdown()
    def test_customer_support_link_is_additive_and_idempotent(self):
        page=b"<html><body><main>Fixture</main><footer>Legal</footer></body></html>"
        updated=s.customer_support_links(page)
        self.assertIn(b"<main>Fixture</main><footer>Legal</footer>", updated)
        self.assertIn(b"externer Dienst", updated)
        self.assertEqual(s.customer_support_links(updated),updated)
        self.assertEqual(s.customer_support_links(b"not HTML"),b"not HTML")
    def test_image_allowlist_filters_unreviewed_hosts_from_html_and_sitemap(self):
        sample=offer(image_url="https://unknown.example/one.png",
                     image_urls=["https://approved.example/two.png","https://unknown.example/three.png"])
        cfg=env([sample],AC_STUDY_MODE="yes",AC_PREVIEW_LEGAL_APPROVED="yes",
                AC_PREVIEW_IMPRINT_TEXT="Fixture",AC_PREVIEW_PRIVACY_TEXT="Fixture",
                AC_PREVIEW_IMAGE_HOSTS="approved.example")
        with patch.dict(os.environ,cfg,clear=True):
            self.assertEqual(s.preview_image_list(sample),["https://approved.example/two.png"])
            self.assertIn("unknown.example",str(s.image_list(sample)))
            self.assertIn("approved.example",s.editorial_picture(sample))
            self.assertNotIn("unknown.example",s.editorial_picture(sample))
            approved=s.approved_offers()[0]
            page=s.public_product_page(approved)
            self.assertNotIn(b"unknown.example",page)
            self.assertIn(b"approved.example",page)
            sitemap=s.public_sitemap()
            self.assertNotIn(b"unknown.example",sitemap)
            self.assertIn(b"approved.example",sitemap)
            with s.ThreadingHTTPServer(("127.0.0.1",0),s.Handler) as httpd:
                threading.Thread(target=httpd.serve_forever,daemon=True).start()
                client=http.client.HTTPConnection(*httpd.server_address)
                try:
                    client.request("GET",s.product_path(approved))
                    response=client.getresponse()
                    self.assertEqual(response.status,200)
                    self.assertIn("https://approved.example",response.getheader("Content-Security-Policy"))
                    self.assertNotIn("unknown.example",response.getheader("Content-Security-Policy"))
                    response.read()
                finally:
                    client.close();httpd.shutdown()
if __name__=="__main__":
    unittest.main()
