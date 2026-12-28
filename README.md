# İkinci Beyin — Windows 11 için Claude Code ya da Antigravity hafıza sistemi

Obsidian vault'unu, oturumlar arasında kendiliğinden hatırlayan bir AI ikinci beynine çevirir.
Oturum sonunda konuşma otomatik özetlenir, akşam bilgi tabanına derlenir, bir sonraki oturumun
başında asistan kaldığınız yeri bilir. API anahtarı gerekmez; **Claude Code** ya da **Google Antigravity** aboneliğiyle çalışır.

Bu sürüm Windows 11 içindir. Bash ve WSL gerekmez: hook'ların tamamı Python'dur. Mac kullanıyorsan: https://github.com/ba2han-orhan/ikinci-beyin-mac

## Kurulum

Claude Code'u (PowerShell'de `claude`) aç ve şunu yaz:

> Bu repoyu indir ve içindeki KURULUM.md dosyasını baştan sona okuyup benim için ikinci beynimi kur, Claude Code kullanacağım: https://github.com/ba2han-orhan/ikinci-beyin-antigravity

Antigravity kullanıyorsan aynı cümleyi Antigravity'de yaz, sonundaki aracı değiştir.

Önce tarayıcıda kısa bir sayfa açılır; orada asistanının adını, tarzını ve sınırlarını seçersin. Asistan
sonra mevcut notlarına dokunmadan kurar ve test eder.

Gereksinimler: Windows 11 (Linux/macOS da çalışır) · git · Python 3.10+ · Claude Code (`claude`, girişli) ya da Antigravity ve `agy` CLI (girişli).

## Zaten kurduysan: yenilikler

Kendi asistanına şunu yaz:

> Şu repodan alabileceğimiz bir şey var mı? İndir, içindeki YENILIKLER.md dosyasını oku, bizim sistemle karşılaştır ve işimize yarayanları bana seçtir: https://github.com/ba2han-orhan/ikinci-beyin-antigravity

Hiçbir şey sormadan değiştirmez. Sonraki seferde de aynı mesaj yeter.

## İçerik

- `YENILIKLER.md` — kurulu sisteme sonradan alınabilecekler listesi (AI okur, sen seçersin)
- `KURULUM.md` — AI'ın okuyup uyguladığı kurulum rehberi
- `araclar/kur.py` — şablonu üzerine yazmadan kuran yardımcı (`--guncelle` ile yalnız hook/script yeniler)
- `araclar/profil-anketi.html` — asistanı kişiselleştirme sayfası (tarayıcıda açılır, internet istemez)
- `sablon/` — vault iskeleti, hafıza dosyaları, hook'lar (`.beyin/hooks`), script'ler, Antigravity skill'leri (`.agents/skills`)
