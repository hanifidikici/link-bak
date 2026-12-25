"""python -m unittest  (repo kökünden; ağ gerekmez). Örnek adresler .example ve .test gibi ayrılmış uzantılardadır."""
import os
import subprocess
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
import bak as b  # noqa: E402


def adlar(link):
    return {i.ad for i in b.incele(link)["isaret"]}


class Adres(unittest.TestCase):
    def test_asil_site_sondaki_parcadir(self):
        self.assertEqual(b.kayitli_alan("ptt.gov.tr.teslim.example"), ("teslim.example", "ptt.gov.tr"))
        self.assertEqual(b.kayitli_alan("sube.banka.com.tr"), ("banka.com.tr", "sube"))
        self.assertEqual(b.kayitli_alan("com.tr"), ("com.tr", ""))

    def test_resmi_adresler_temiz(self):
        for v in b.MARKA.values():
            for d in v:
                for l in (f"https://{d}", f"https://www.{d}/giris", f"https://kargotakip.{d}/"):
                    self.assertEqual(b.incele(l)["isaret"], [], l)

    def test_siradan_siteler_temiz(self):
        for l in ("https://tr.wikipedia.org/wiki/Kahve", "https://github.com/a/b", "https://yaras.com.tr/x", "https://steamdb.info/", "https://pineapple.org/", "https://www.surat.bel.tr/"):
            self.assertEqual(b.karar(b.incele(l)["isaret"])[:8], "belirgin", l)

    def test_taklitler(self):
        self.assertIn("taklit ad", adlar("https://ptt-kargo.teslim-onay.example/odeme"))
        self.assertIn("taklit ad", adlar("http://ptt.gov.tr.teslim.example"))
        self.assertIn("benzer yazım", adlar("https://trendy0l.example"))
        self.assertIn("benzer yazım", adlar("https://garantl-giris.example"))
        self.assertIn("resmî kurum süsü", adlar("https://e-devlet-iade.example"))
        self.assertIn("özel harf", adlar("https://аpple.example"))
        self.assertIn("özel harf", adlar("https://xn--pple-43d.example"))

    def test_teknik_tuzaklar(self):
        self.assertIn("@ tuzağı", adlar("https://www.ptt.gov.tr@kotu.example/x"))
        self.assertIn("sayı adres", adlar("http://192.0.2.7/giris"))
        self.assertIn("program indiriyor", adlar("https://dosya.example/fatura.apk"))
        self.assertIn("gizli yönlendirme", adlar("https://site.example/git?u=https%3A%2F%2Fkotu.example"))
        self.assertIn("kısaltılmış link", adlar("https://bit.ly/abc"))
        self.assertIn("ücretsiz alan", adlar("https://kargo.web.app"))

    def test_kararlar(self):
        self.assertEqual(b.karar(b.incele("https://ptt-kargo.teslim-onay.example")["isaret"]), "BASMA")
        self.assertEqual(b.karar(b.incele("https://bit.ly/x")["isaret"]), "DİKKAT")


class Metin(unittest.TestCase):
    def test_mesajdan_link(self):
        self.assertEqual(b.linkler("Kargonuz teslim edilemedi. Adres: ptt-kargo.teslim-onay.example/odeme, son gün 25.12.2026. a@b.com"), ["ptt-kargo.teslim-onay.example/odeme"])
        self.assertEqual(b.linkler("bak (https://a.example/x)."), ["https://a.example/x"])

    def test_komut(self):
        r = subprocess.run([sys.executable, os.path.join(KOK, "bak.py"), "Kargonuz teslim edilemedi: ptt-kargo.teslim-onay.example/odeme"], capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 1, r.stderr)
        self.assertIn("SONUÇ: BASMA", r.stdout)
        self.assertIn("acele ettirme", r.stdout)


if __name__ == "__main__":
    unittest.main()
