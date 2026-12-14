import unittest
from unittest.mock import patch
import shopify_preview as s
import server


class Preview(unittest.TestCase):
    def setUp(self):
        self.v = dict(id="gid://shopify/ProductVariant/1", title="Default Title",
                      availableForSale=True, price=dict(amount="1.2", currencyCode="EUR"))
        self.data = dict(extensions=dict(context=dict(country="DE")),
                         data=dict(products=dict(nodes=[dict(title="<demo>", variants=dict(nodes=[self.v]*2))])))
        s._cache = ("", 0, "")

    def test_escape_and_deduplicate(self):
        html = s.sample(self.data)
        self.assertEqual(html.count("1,20 €"), 1)
        self.assertIn("&lt;demo&gt;", html)

    def test_unavailable(self):
        self.v["availableForSale"] = False
        self.assertNotIn("€", s.sample(self.data))

    def test_currency(self):
        self.v["price"]["currencyCode"] = "USD"
        self.assertNotIn("€", s.sample(self.data))

    def test_amount(self):
        for amount in ("0", "-1", "1.001", "NaN", "Infinity", ""):
            self.v["price"]["amount"] = amount
            self.assertNotIn("€", s.sample(self.data))

    def test_market(self):
        self.data["extensions"]["context"]["country"] = "AT"
        self.assertRaises(ValueError, s.sample, self.data)

    def test_partial_error(self):
        self.data["errors"] = [{"message":"internal"}]
        self.assertRaises(ValueError, s.sample, self.data)

    def test_domain(self):
        for domain in ("localhost", "bad.myshopify.com/path", "a@b.myshopify.com", "a.myshopify.com.example"):
            self.assertRaises(ValueError, s.fetch, domain)

    @patch.dict(s.os.environ, {}, clear=True)
    @patch("shopify_preview.fetch")
    def test_disabled(self, fetch):
        self.assertIn("لم", s.preview())
        fetch.assert_not_called()

    @patch.dict(s.os.environ, {"AC_SHOPIFY_PREVIEW_DOMAIN":"test.myshopify.com"})
    @patch("shopify_preview.fetch")
    def test_private_cache(self, fetch):
        fetch.return_value = self.data
        server.public_landing()
        fetch.assert_not_called()
        self.assertIn("1,20 €", s.preview())
        s.preview()
        fetch.assert_called_once()

    @patch.dict(s.os.environ, {"AC_SHOPIFY_PREVIEW_DOMAIN":"test.myshopify.com"})
    @patch("shopify_preview.fetch", side_effect=TimeoutError("internal"))
    def test_timeout(self, fetch):
        self.assertNotIn("internal", s.preview())
