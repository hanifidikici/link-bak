# link-bak

Gelen bir linki ya da mesajı, linki açmadan inceleyen tek dosyalık bir Python aracı. Gerçek adresin hangisi olduğunu ve neresinin şüpheli olduğunu yazar. Ek paket istemez.

```bash
python bak.py "Kargonuz teslim edilemedi, adresinizi güncelleyin: ptt-kargo.teslim-onay.example/odeme"
```

```
ptt-kargo.teslim-onay.example/odeme
  asıl site: teslim-onay.example   (öndeki “ptt-kargo” yalnız süs, site sahibi istediğini yazar)
  !!! taklit ad: adreste “ptt” geçiyor ama site teslim-onay.example. Resmî adres: ptt.gov.tr
  !   istek: yol kısmında ödeme, giriş ya da onay geçiyor
  !   acele ettirme: mesajda “teslim edilemedi” geçiyor
  SONUÇ: BASMA
```

## Kurulum

```bash
git clone <bu reponun adresi>
cd link-bak
```

Python 3.10 ya da üstü yeterli.

## Neye bakıyor

- Asıl site: adresin sondaki parçası. `ptt.gov.tr.teslim.example` PTT'nin değil, `teslim.example` sahibinindir.
- Taklit ve benzer yazım: `trendy0l`, `garantl`, Kiril harfli `аpple`. Kargo, banka, alışveriş ve kamu sitelerinden 40'ı aşkın resmî adresle karşılaştırır.
- Tuzaklar: `@` işareti, sayı adres, adresin içine gizlenmiş ikinci adres, kurulabilir dosya, kısaltılmış link, herkesin açabildiği ücretsiz alan.

Varsayılan hâliyle ağa hiç çıkmaz. Kısaltılmış linkin nereye gittiğini görmek için:

```bash
python bak.py "https://kisa.link/abc" --izle
```

`--izle` sunucuya bağlanır. Sayfayı indirmez ve çalıştırmaz, ama karşı taraf bağlantıyı görür.

## Sınırlar

- "Belirgin işaret yok" güvenli demek değildir. Yeni açılmış, hiçbir markayı taklit etmeyen kötü bir site temiz görünebilir.
- Emin değilseniz linke hiç dokunmayın, sitenin adresini kendiniz yazarak girin ya da kurumu resmî numarasından arayın.
- Listede olmayan bir markanın taklidini yakalamaz. Eklemek için `bak.py` içindeki `MARKA` tablosuna bir satır yazın.

## Testler

```bash
python -m unittest
```

MIT lisansı. Listedeki markalarla bir bağı yoktur.
