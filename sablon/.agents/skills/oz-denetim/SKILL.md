---
name: oz-denetim
description: Asistanın kendi iddiasını, teşhisini ya da planını teslimden önce çürütmeye çalışması. "Bitti, geçti, çalışıyor, nedeni şu, hiç yok" demeden önce, bir faz ya da uzun iş bitince ve kullanıcı "emin misin, tekrar bak" dediğinde kullan. Kod değişikliğinin sınanması verification'ın işi; bu skill iddiaları denetler.
---
# Öz denetim

Anahtar kelime: çürüt. Amaç haklı çıkmak değil, nerede yanıldığını bulmak.

1. İddiaları çıkar. Teslim edeceğin metindeki her olgu iddiasını listele: sayılar, nedenler, "çalışıyor", "yok", "hepsi".
2. Etiketle. Her iddia ya GÖRDÜM'dür (bu oturumda koşan komut, okunan dosya:satır, kaynak URL), ya ÇIKARDIM'dır (kanıttan akıl yürütme), ya da VARSAYDIM'dır.
3. Çürütmeyi dene. Sonucu en çok değiştiren iki iddia için "Bu yanlışsa nerede görünür?" diye sor ve o kontrolü koş. Tek örneğe dayanan genelleme varsa bütün kayıtları grupla.
4. Ortamı karşılaştır. Kontrolün koştuğu yer, kullanıcının kullanacağı yerle aynı mı? Offscreen pencere, sahte veri, /tmp kopyası, düzeltme öncesi sürüm gibi farkları yaz.
5. Kör noktayı yaz: kontrol etmediğin şeyleri tek satırda.
6. Kayda geç. Kendi hatanı bulduysan hata-defteri biçimiyle `davranis:oz-denetim:<kisa-ad>` imzası aç.

Teslimin sonuna üç satır ekle:
- Düzelttiğim: …
- Görmediğim: …
- Varsayım: …

Tamam: her iddia etiketli, en az bir çürütme denemesi koştu ve sonucu yazıldı.
