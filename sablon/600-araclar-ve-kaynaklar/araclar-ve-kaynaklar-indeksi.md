# Araçlar ve Kaynaklar

> ⬆️ [[kontrol-paneli]] · Kullanılan araçlar, linkler ve kaynaklar.

## Beyin bileşenleri

| Bileşen | Yer | Ne yapar |
| --- | --- | --- |
| Antigravity adaptörü | `.beyin/scripts/antigravity_hooks.py` | Antigravity olaylarını (SessionStart, PreInvocation, PostToolUse, Stop) beyne çevirir; oturum sonunda arka planda günlük özet yazdırır |
| session-start | `.beyin/hooks/session_start.py` | Oturum başında hafızayı bağlama koyar |
| prompt-counter | `.beyin/hooks/prompt_counter.py` | Mesaj sayar, 15'te bir hatırlatır, ` 000` yakalar |
| flush / compile | `.beyin/scripts/` | Özetleyici ve akşam derleyicisi (`agy -p`, Antigravity aboneliğinle) |
| bağlam bekçisi | `.beyin/hooks/baglam-bekcisi.py` | 200k/250k bağlamda devir uyarısı |
| hata yakalayıcı | `.beyin/hooks/hata-yakalayici.py` | Başarısız araç çağrılarını hata defterine yazar |
| hook bağlantısı | `.beyin/scripts/antigravity_kur.py` | Hook'ları `.agents/hooks.json` dosyasına yazar / kaldırır |
| yedek | `.beyin/scripts/yedek.py` | Vault'u git ile commit'ler, remote varsa push'lar |
| skill'ler | `.agents/skills/` | beyin-doktor, haftalik-ozet, hata-defteri, gecmis-import |
