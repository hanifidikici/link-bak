"""Bir linki ya da gelen mesajı, linki açmadan inceler: gerçek adres hangisi, neresi taklit, neresi şüpheli.

  python bak.py "https://..."
  python bak.py "Kargonuz teslim edilemedi: ptt-kargo.teslim-onay.example/odeme"     mesajın tamamı da olur
  python bak.py "https://kisa.link/x" --izle      yönlendirmeleri takip et (sunucuya bağlanır, sayfayı çalıştırmaz)

"İşaret yok" güvenli demek değildir. Emin değilseniz siteye adresi kendiniz yazarak girin.
"""
from __future__ import annotations

import argparse
import http.client
import ipaddress
import re
import socket
import ssl
import sys
from collections import namedtuple
from urllib.parse import unquote, urljoin, urlsplit

Isaret = namedtuple("Isaret", "agir ad aciklama")  # agir: 3 tek başına yeter, 2 dikkat, 1 küçük
# taklit edilen adlar -> resmî alan adları
MARKA = {
    "ptt": ["ptt.gov.tr", "pttavm.com"], "yurtici": ["yurticikargo.com"], "aras": ["araskargo.com.tr"], "surat": ["suratkargo.com.tr"], "mng": ["mngkargo.com.tr"], "hepsijet": ["hepsijet.com"],
    "trendyol": ["trendyol.com"], "hepsiburada": ["hepsiburada.com"], "sahibinden": ["sahibinden.com"], "letgo": ["letgo.com"], "dolap": ["dolap.com"], "getir": ["getir.com"], "yemeksepeti": ["yemeksepeti.com"],
    "edevlet": ["turkiye.gov.tr"], "turkiye": ["turkiye.gov.tr"], "gib": ["gib.gov.tr"], "sgk": ["sgk.gov.tr"], "hgs": ["ptt.gov.tr"], "ogs": ["ptt.gov.tr"], "mhrs": ["mhrs.gov.tr"], "enabiz": ["enabiz.gov.tr"],
    "ziraat": ["ziraatbank.com.tr"], "isbank": ["isbank.com.tr"], "garanti": ["garantibbva.com.tr"], "akbank": ["akbank.com"], "yapikredi": ["yapikredi.com.tr"], "halkbank": ["halkbank.com.tr"], "vakifbank": ["vakifbank.com.tr"],
    "instagram": ["instagram.com"], "facebook": ["facebook.com"], "whatsapp": ["whatsapp.com"], "telegram": ["telegram.org"], "netflix": ["netflix.com"], "spotify": ["spotify.com"], "apple": ["apple.com"], "icloud": ["icloud.com"],
    "google": ["google.com", "google.com.tr"], "microsoft": ["microsoft.com"], "paypal": ["paypal.com"], "amazon": ["amazon.com", "amazon.com.tr"], "steam": ["steampowered.com", "steamcommunity.com"], "binance": ["binance.com"],
}
KISA_AD = {"ptt", "gib", "sgk", "hgs", "ogs", "mng", "aras", "surat", "dolap", "getir", "apple", "steam", "turkiye"}  # yalnız tireyle ayrılmış tam parça olarak aranır
IKILI = set("com.tr gov.tr edu.tr org.tr net.tr gen.tr web.tr bel.tr k12.tr av.tr dr.tr pol.tr co.uk org.uk ac.uk com.au com.br co.jp com.cn co.in com.mx co.za".split())
UCRETSIZ = set("github.io web.app firebaseapp.com pages.dev workers.dev vercel.app netlify.app blogspot.com weebly.com wixsite.com herokuapp.com ngrok.io ngrok-free.app r2.dev glitch.me repl.co duckdns.org".split())
KISALTICI = set("bit.ly tinyurl.com t.co goo.gl cutt.ly is.gd ow.ly shorturl.at rebrand.ly t.ly rb.gy s.id lnkd.in l.ead.me bl.ink tiny.cc v.gd qr.page".split())
UCUZ = set("top xyz icu click shop live online site buzz cyou sbs cfd rest fun monster vip work loan support help".split())
BENZER = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "ı": "i", "ş": "s", "ç": "c", "ğ": "g", "ö": "o", "ü": "u"})
ACELE = re.compile(r"(teslim edilemedi|adres(iniz)?i? (güncelle|doğrula)|son (gün|saat|uyarı)|hesabınız (askıya|kapat|kısıtla)|24 saat|hemen (tıkla|öde)|ceza(nız)?|borcunuz|ödül|kazandınız|iade(niz)? (onay|bekli))", re.I)
YOL = re.compile(r"(odeme|öde|giris|giriş|login|verify|dogrula|guncelle|teslim|iade|sifre|password|kart|hesap|onay)", re.I)
LINK = re.compile(r"(?:https?://|www\.)[^\s<>\"']+|(?<![@\w.])(?:[\w-]+\.)+[a-zçğıöşü]{2,24}(?:/[^\s<>\"']*)?", re.I)


def linkler(metin: str) -> list[str]:
    return list(dict.fromkeys(x.rstrip(".,;:!?)»”'") for x in LINK.findall(metin)))


def kayitli_alan(host: str) -> tuple[str, str]:
    """'a.b.site.com.tr' -> ('site.com.tr', 'a.b'): asıl adres sondaki parçadır, öncesini isteyen istediği gibi yazar."""
    p = host.split(".")
    n = 3 if ".".join(p[-2:]) in IKILI | UCRETSIZ and len(p) > 2 else 2
    return ".".join(p[-n:]), ".".join(p[:-n])


def uzaklik(a: str, b: str) -> int:
    o = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        y = [i]
        for j, z in enumerate(b, 1):
            y.append(min(o[j] + 1, y[-1] + 1, o[j - 1] + (x != z)))
        o = y
    return o[-1]


def incele(link: str) -> dict:
    """Ağa çıkmaz; yalnız adresin yazılışına bakar."""
    u = urlsplit(link if "://" in link else "http://" + link)
    is_: list[Isaret] = []
    host = (u.hostname or "").rstrip(".")
    ekle = lambda a, ad, x: is_.append(Isaret(a, ad, x))
    if "@" in u.netloc:
        ekle(3, "@ tuzağı", f"@ işaretinden öncesi ({u.netloc.split('@')[0][:40]}) adres değil, asıl site {host}")
    try:
        ipaddress.ip_address(host)
        ekle(3, "sayı adres", "site adı yerine IP adresi kullanılmış")
        return dict(link=link, host=host, alan=host, on="", isaret=is_)
    except ValueError:
        pass
    try:
        gorunen = host.encode("ascii").decode("idna") if "xn--" in host else host
    except UnicodeError:
        gorunen = host
    if any(ord(c) > 127 for c in gorunen):
        yabanci = {c for c in gorunen if ord(c) > 127 and c not in "çğıöşü"}
        ekle(3 if yabanci else 2, "özel harf", f"adreste latin olmayan ya da aksanlı harf var: {gorunen}" + (f" ({' '.join(sorted(yabanci))})" if yabanci else ""))
    alan, on = kayitli_alan(gorunen)
    resmi = {x for v in MARKA.values() for x in v}
    govde = alan.split(".")[0]
    guvenilir = alan in resmi or alan.endswith((".gov.tr", ".edu.tr", ".bel.tr", ".pol.tr"))
    if not guvenilir:
        parca = set(re.split(r"[.\-_]", gorunen))
        for m, r in MARKA.items():
            if m in parca or (m not in KISA_AD and m in gorunen.replace("-", "")):
                ekle(3, "taklit ad", f"adreste “{m}” geçiyor ama site {alan}. Resmî adres: {r[0]}")
                break
        else:
            duz = govde.translate(BENZER).replace("rn", "m").replace("vv", "w")
            for m, r in MARKA.items():
                if len(m) >= 5 and any(duz.replace("-", "") == m or uzaklik(x, m) == 1 for x in (duz, *duz.split("-")) if len(x) >= 5):
                    ekle(3, "benzer yazım", f"“{govde}”, “{m}” gibi görünsün diye yazılmış olabilir. Resmî adres: {r[0]}")
                    break
        if re.search(r"(^|[.\-])gov([.\-]|$)|devlet", gorunen):
            ekle(3, "resmî kurum süsü", "gov ya da devlet yazıyor ama alan adı .gov.tr değil")
    if alan in KISALTICI:
        ekle(2, "kısaltılmış link", "nereye gittiği görünmüyor. --izle ile bakılabilir")
    if any(alan.endswith("." + x) for x in UCRETSIZ):
        ekle(2, "ücretsiz alan", "bu adresi herkes dakikalar içinde açabilir, banka ya da kargo kullanmaz")
    if alan.rsplit(".", 1)[-1] in UCUZ:
        ekle(2, "uzantı", f".{alan.rsplit('.', 1)[-1]} uzantısı dolandırıcılıkta sık kullanılıyor")
    if re.search(r"https?(:|%3a)", unquote(u.path + "?" + u.query), re.I):
        ekle(2, "gizli yönlendirme", "adresin içinde başka bir adres var")
    if re.search(r"\.(apk|exe|scr|msi|bat|js|vbs)($|\?)", u.path, re.I):
        ekle(3, "program indiriyor", "link bir sayfa değil, kurulabilir dosya")
    if u.scheme == "http" and "://" in link:
        ekle(1, "şifresiz", "http kullanıyor, bilgi yazılmaz")
    if gorunen.count("-") >= 3 or len(gorunen) > 45 or on.count(".") >= 2:
        ekle(1, "uzun ad", "adres gereğinden uzun ya da parçalı")
    if not guvenilir and is_ and YOL.search(u.path):
        ekle(1, "istek", "yol kısmında ödeme, giriş ya da onay geçiyor")
    try:
        if u.port not in (None, 80, 443):
            ekle(1, "port", f"alışılmadık port: {u.port}")
    except ValueError:
        ekle(2, "port", "bozuk port")
    return dict(link=link, host=gorunen, alan=alan, on=on, isaret=is_)


def karar(isaret: list[Isaret]) -> str:
    en = max((i.agir for i in isaret), default=0)
    return "BASMA" if en == 3 or sum(i.agir for i in isaret if i.agir > 1) >= 4 else "DİKKAT" if en == 2 else "belirgin işaret yok (güvenli demek değil)"


def izle(link: str, en_fazla: int = 8) -> list[tuple[str, int | str]]:
    """Yalnız başlıkları ister; sayfayı indirmez, betik çalıştırmaz. Sunucu bağlantıyı görür."""
    zincir, u = [], link if "://" in link else "http://" + link
    for _ in range(en_fazla):
        p = urlsplit(u)
        try:
            for a in socket.getaddrinfo(p.hostname, None):
                if not ipaddress.ip_address(a[4][0]).is_global:
                    return zincir + [(u, "iç ağ adresi, durduruldu")]
            b = (http.client.HTTPSConnection(p.hostname, p.port, timeout=8, context=ssl.create_default_context()) if p.scheme == "https" else http.client.HTTPConnection(p.hostname, p.port, timeout=8))
            b.request("HEAD", (p.path or "/") + ("?" + p.query if p.query else ""), headers={"User-Agent": "Mozilla/5.0"})
            y = b.getresponse()
            b.close()
        except (OSError, http.client.HTTPException, ValueError) as e:
            return zincir + [(u, f"açılamadı ({type(e).__name__})")]
        zincir.append((u, y.status))
        hedef = y.getheader("Location")
        if y.status not in (301, 302, 303, 307, 308) or not hedef:
            break
        u = urljoin(u, hedef)
        if not u.startswith(("http://", "https://")):
            return zincir + [(u, "web dışı adres")]
    return zincir


def main(argv: list[str] | None = None) -> int:
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="Linki açmadan inceler.")
    ap.add_argument("metin", nargs="+", help="link ya da mesajın tamamı")
    ap.add_argument("--izle", action="store_true", help="yönlendirmeleri takip et (sunucuya bağlanır)")
    a = ap.parse_args(argv)
    metin = " ".join(a.metin)
    ll = linkler(metin)
    if not ll:
        print("link bulunamadı", file=sys.stderr)
        return 2
    kotu = False
    for l in ll:
        r = incele(l)
        if a.izle:
            z = izle(l)
            print("\n".join(f"  {i + 1}. {u}  [{d}]" for i, (u, d) in enumerate(z)))
            son = incele(z[-1][0])
            if son["alan"] != r["alan"]:
                son["isaret"].insert(0, Isaret(1, "yönlendirme", f"{r['alan']} seni {son['alan']} adresine götürüyor"))
                r = son
        acele = ACELE.search(metin)
        if acele and r["isaret"]:
            r["isaret"].append(Isaret(1, "acele ettirme", f"mesajda “{acele[0]}” geçiyor"))
        k = karar(r["isaret"])
        kotu |= k == "BASMA"
        print(f"{l}\n  asıl site: {r['alan']}" + (f"   (öndeki “{r['on']}” yalnız süs, site sahibi istediğini yazar)" if r["on"] and r["on"] != "www" else ""))
        for i in sorted(r["isaret"], key=lambda x: -x.agir):
            print(f"  {'!' * i.agir:<3} {i.ad}: {i.aciklama}")
        print(f"  SONUÇ: {k}\n")
    return 1 if kotu else 0


if __name__ == "__main__":
    sys.exit(main())
