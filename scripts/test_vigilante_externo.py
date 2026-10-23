import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import vigilante_externo as e  # noqa: E402

OK = (200, '{"status":"ok","db":"up"}')


class Externo(unittest.TestCase):
    def test_api_sana(self):
        self.assertTrue(e.check_target("api", "u", 3, 0, get=lambda u: OK, sleep=lambda s: None)["ok"])

    def test_db_down_es_caida(self):
        r = e.check_target("api", "u", 3, 0, get=lambda u: (200, '{"status":"ok","db":"down"}'), sleep=lambda s: None)
        self.assertFalse(r["ok"])

    def test_502_cloudflare_es_caida_tras_3_intentos(self):
        n = []
        r = e.check_target("api", "u", 3, 0, get=lambda u: (n.append(1), (502, ""))[1], sleep=lambda s: None)
        self.assertFalse(r["ok"])
        self.assertEqual(len(n), 3)

    def test_parpadeo_se_recupera(self):
        seq = iter([(0, "timeout"), OK])
        r = e.check_target("api", "u", 3, 0, get=lambda u: next(seq), sleep=lambda s: None)
        self.assertTrue(r["ok"])
        self.assertEqual(r["attempts"], 2)

    def test_portal(self):
        self.assertTrue(e.healthy("portal", 200, "")[0])
        self.assertFalse(e.healthy("portal", 503, "")[0])

    def test_targets(self):
        self.assertEqual(e.parse_targets("a=http://x/y?z=1,b=http://q"), [("a", "http://x/y?z=1"), ("b", "http://q")])


if __name__ == "__main__":
    unittest.main()
