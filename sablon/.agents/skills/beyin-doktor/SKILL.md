---
name: beyin-doktor
description: Beynin sağlık kontrolü. Hook kaydı, script'ler, hafıza dosyaları, günlük loglar, derleme durumu ve vault hijyeni tek tabloda raporlanır. "beyin doktor", "doktor", "sağlık kontrolü", "beyin çalışıyor mu", "hafıza bozuk mu" dendiğinde veya bir hafıza mekanizmasının sessizce çalışmadığından şüphelenildiğinde kullan.
---

# Beyin Doktoru

Beynin mekanik katmanını denetler: hook'lar bağlı mı ve çalışıyor mu, loglar tazeliğini koruyor mu,
derleyici takılmış mı, vault kirlenmiş mi. Amaç sessiz arızayı görünür yapmak.

## Nasıl çalışırsın

1. Vault kökünde (`AGENTS.md`'nin bulunduğu klasör) çalış.
2. Şunu çalıştır (Windows PowerShell, Linux ve macOS'ta aynı):

   ```
   python .beyin/scripts/beyin_doktor.py
   ```

   Linux/macOS'ta `python` yoksa `python3`. Betik her kontrol için bir satır basar:
   `OK`, `UYARI` ya da `HATA`. Canlı deneme, hook adaptörünü gerçek bir SessionStart
   girdisiyle çalıştırıp bağlam üretip üretmediğine bakar.
3. Çıktıyı 🟢 (OK) / 🟡 (UYARI) / 🔴 (HATA) tablosuna çevir; her 🔴 için bir "Düzeltme:" satırı yaz.
4. Sonda tek cümlelik hüküm ver.

Kontroller vault notlarına yazmaz. Hiçbir şeyi kendiliğinden düzeltme: önce raporla, kullanıcı
isterse düzelt.

## Bulgulara göre düzeltme

| Bulgu | Düzeltme |
| --- | --- |
| `Hook kaydı` HATA | `python .beyin/scripts/antigravity_kur.py`, sonra Antigravity'yi kapatıp vault klasöründe yeniden aç. Vault taşındıysa yol eskidir; aynı komut yenisini yazar. |
| `Canlı deneme` HATA | Önce `Dosyalar` ve `Python` satırlarına bak. Sonra `850-hafiza/` altında dosyalar var mı kontrol et. |
| `agy` UYARI | Antigravity CLI (`agy`) PATH'te değil. Özetleyici ve derleyici onsuz çalışmaz; Antigravity'yi yeniden kur ya da PATH'e ekle. |
| `Günlük log` UYARI/HATA | Oturum bitir, yeniden başlat, tekrar dene. Hâlâ boşsa `Hook kaydı` ve `agy` satırlarına dön. |
| `Derleme` HATA | Hatayı gör: `python .beyin/scripts/compile.py --dry-run`, sonra `python .beyin/scripts/compile.py`. |
| `Yedek uyarısı` HATA | Metni oku (push/kimlik/sır uyarısı). Sır uyarısında `.gitignore`'u kontrol et. |
| `Sır artığı` HATA | Dosyayı vault dışına taşı; git izliyorsa `git rm --cached <dosya>`; içinde anahtar varsa sağlayıcıdan iptal edip yenile. |
| `Git` UYARI | Repo yoksa `git init` ve ilk commit; birikme varsa commit at. |

## Ek kontroller (isteğe bağlı, derin inceleme)

```
python .beyin/scripts/hata_sayaci.py       # hook sınırlarında yutulan sessiz hatalar
python .beyin/scripts/hata_defteri.py rapor # tekrar eden hatalar; onay bekleyenleri hata-defteri skill'ine yönlendir
python .beyin/scripts/flush_recovery.py     # kesilmiş özet işleri (salt okunur)
```

- `hata_sayaci.py`: 🟢 kayıt yok ya da 7 günden eski; 🟡 son 48 saatte 1-2; 🔴 3+ (bir hook düzenli
  patlıyor). Kök nedeni düzelt, sonra `--sifirla`.
- `hata_defteri.py rapor`: `TEKRARLADI` satırı varsa uygulanan çözüm tutmamış; 🔴.
- `flush_recovery.py`: açıklanmamış eski `inflight`/`fail` 🔴; çıktıda oturum içeriği basılmaz.
  `--reconcile` yalnız kilidi boş, 24 saatten eski işi `interrupted` yapar.

## Rapor formatı

```
| Kontrol | Durum | Bulgu |
| --- | --- | --- |
| Dosyalar | 🟢 | hepsi yerinde |
| Hook kaydı | 🟢 | 4 olay bağlı |
| Canlı deneme | 🟢 | SessionStart 6120 karakter bağlam üretti |
| Python | 🟢 | 3.12.4 |
| agy | 🟢 | bulundu |
| Günlük log | 🟡 | son log 51 saat önce |
| Derleme | 🔴 | last_status fail:timeout |
```

Tablodan sonra yalnız 🔴 satırlar için "Düzeltme:" yaz, komutu da ver. Her şey yeşilse hüküm kısa
olsun: "Beyin sağlıklı, yapılacak bir şey yok."
