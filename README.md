# İkinci Beyin — Obsidian + Antigravity hafıza sistemi (Windows 11)

Obsidian vault'unu, oturumlar arasında kendiliğinden hatırlayan bir AI ikinci beynine çevirir.
Oturum sonunda konuşma otomatik özetlenir, akşam bilgi tabanına derlenir, bir sonraki oturumun
başında asistan kaldığınız yeri bilir. API anahtarı gerekmez; **Google Antigravity** aboneliğiyle çalışır.

Bu sürüm Antigravity ve Windows 11 içindir. Bash gerekmez: hook'ların tamamı Python'dur.

## Kurulum

Antigravity'yi aç ve şunu yaz:

> Bu repoyu indir ve içindeki KURULUM.md dosyasını baştan sona okuyup benim için ikinci beynimi kur: https://github.com/ba2han-orhan/ikinci-beyin-antigravity

Asistan önce birkaç soru sorar (adın, asistanın adı, vault'unun yeri, konuşma tarzı), mevcut
notlarına dokunmadan kurar ve test eder.

Gereksinimler: Windows 11 (Linux/macOS da çalışır) · git · Python 3.10+ · Antigravity ve `agy` CLI (girişli).

## Zaten kurduysan: yenilikler

Kendi asistanına şunu yaz:

> Şu repodan alabileceğimiz bir şey var mı? İndir, içindeki YENILIKLER.md dosyasını oku, bizim sistemle karşılaştır ve işimize yarayanları bana seçtir: https://github.com/ba2han-orhan/ikinci-beyin-antigravity

Hiçbir şey sormadan değiştirmez. `yenilik-al` skill'ini de alırsan sonraki seferde "kitte yeni ne var?" yeter; aynı skill başka repo, mail ya da txt için de çalışır.

## İçerik

- `YENILIKLER.md` — kurulu sisteme sonradan alınabilecekler listesi (AI okur, sen seçersin)
- `KURULUM.md` — AI'ın okuyup uyguladığı kurulum rehberi
- `araclar/kur.py` — şablonu üzerine yazmadan kuran yardımcı (`--guncelle` ile yalnız hook/script yeniler)
- `araclar/profil-anketi.html` — isteğe bağlı kişiselleştirme anketi
- `sablon/` — vault iskeleti, hafıza dosyaları, hook'lar (`.beyin/hooks`), script'ler, Antigravity skill'leri (`.agents/skills`)
