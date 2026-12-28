# Yenilikler: kurulu sisteme alınabilecekler

> Bu dosyayı okuyan yapay zekâ: karşındaki kişi bu hafıza kitini daha önce kurmuş.
> Kit o günden beri gelişti. Senin işin aşağıdaki listeyi kullanıcının kendi
> sistemiyle karşılaştırmak, işine yarayanları önermek ve onun seçtiklerini kurmak.

## Nasıl ilerle

1. **Önce kendi sistemine bak.** Vault'u bul (`.beyin/` klasörü olan yer). `.beyin/alinanlar.json` varsa oku;
   oradaki maddeleri yeniden önerme. Kullanıcı kitten sonra kendi değişikliğini yapmış olabilir: vault'taki
   `.beyin/` ve `.agents/` dosyalarını bu depodaki `sablon/` ile karşılaştır.
2. **Her maddeyi eleyerek geç.** "Sende var mı" satırındaki kontrolü yap. Zaten varsa ya da kullanıcının işine
   yaramayacaksa listeden düş.
3. **Kısa sun.** Kalanları gündelik dille, madde başına bir iki cümleyle anlat: ne kazandırır, neyi değiştirir.
   Hangisini neden önerdiğini söyle ve kullanıcıya seçtir. Seçmeden dosya değiştirme.
4. **Yedekle.** Vault git deposuysa önce commit at. Değilse `.beyin` ve `.agents` klasörlerinin kopyasını al.
5. **Kur.**
   - Hepsi isteniyorsa ve kullanıcının bu dosyalarda kendi değişikliği yoksa:
     `python araclar\kur.py --hedef <vault> --guncelle --kuru` ile listeyi göster, sonra `--kuru` olmadan koş.
     Notlara ve `850-hafiza/` dosyalarına dokunmaz; "elle" yazan adımları ayrıca yap.
   - Bir kısmı isteniyorsa o maddenin "Dosyalar" satırındakileri `sablon/` altından aynı yere kopyala.
   - Kullanıcı bir dosyayı değiştirmişse üzerine yazma; iki sürümü birleştir.
   - Vault'ta `.beyin/hooks/session-start.sh` varsa kit bu depodan değil, Mac/Linux sürümünden kurulmuştur:
     hazır dosyayı kopyalama, `--guncelle` koşma. Onun deposu: https://github.com/ba2han-orhan/ikinci-beyin-mac
6. **Sına.** `python .beyin\scripts\beyin_doktor.py` içinde `HATA` olmamalı. Sonra maddenin "Sına" satırını uygula.
7. **Kaydet.** `.beyin/alinanlar.json` dosyasına yaz:
   `{"alinan": {"Y01": "GG.AA.YYYY"}, "istenmeyen": ["Y07"], "kit_surumu": "1.3.0"}`

**Dürüst durum:** Otomatik testler her sürümde gerçek Windows'ta koşar (GitHub Actions, sahte `claude` ve `agy` ile).
Gerçek hesapla Windows'ta açılmış bir oturum henüz denenmedi. Bir şey bozulursa yedeğe dön, hata metnini kullanıcıya ver; kitin sahibine iletsin.

---

## Önce bunlar

### Y13 · Antigravity'de hafıza oturum başında gerçekten geliyor (düzeltme)
- **Ne:** Eski sürüm hafızayı Antigravity'nin kabul etmediği bir biçimde veriyordu; araç bunu sessizce atıyor, asistan son oturumu
  ve kuralları görmüyordu. Antigravity kullanan herkes almalı. Claude Code etkilenmiyordu.
- **Dosyalar:** `.beyin/scripts/antigravity_hooks.py`, `.beyin/scripts/beyin_doktor.py`
- **Sende var mı:** `antigravity_hooks.py` içinde `"injectSteps": [{"systemMessage"` geçiyorsa var.
- **Sına:** Yeni oturumda "Bağlamında [Hafıza: Kurallar] bölümü var mı?" diye sor; "var" demeli.

### Y01 · Uzun oturumun başı artık kaybolmuyor
- **Ne:** Eski özetleyici konuşmanın yalnız son 30 turunu, en çok 15.000 karakterini okuyordu. Yenisi oturumu
  parçalara böler, her parçayı not eder, sonra hepsini birleştirir. İstem de değişti: kararı kimin verdiği,
  denenip tutmayan yol ve sınanmamış iş ayrıca yazılıyor; "yarın" gibi sözler gerçek tarihe çevriliyor.
- **Bedeli:** Uzun oturumda her parça için ayrı bir `agy` çağrısı.
- **Dosyalar:** `.beyin/scripts/flush.py`, `.beyin/scripts/maske.py` (Y02 ile birlikte gelir)
- **Sende var mı:** `flush.py` içinde `_parcalara_bol` geçiyorsa var.
- **Sına:** Uzun bir oturumdan 5 dakika sonra günlükte konuşmanın başındaki bir ayrıntıyı ara.

### Y02 · Şifreler hafızaya yazılmıyor
- **Ne:** Sohbette geçen şifre, API anahtarı ve benzerleri hem özetleyiciye giden metinde hem günlükte `[SIR]` olur.
- **Sınırı:** Yalnız harften oluşan parola yakalanmaz. Eski notları temizlemez.
- **Dosyalar:** Y01 ile aynı.
- **Sende var mı:** `.beyin/scripts/maske.py` varsa var.

### Y03 · Geri alınamaz komutlara fren (Windows)
- **Ne:** Ajan Windows klasörlerini ya da vault'u topluca silmeye, disk biçimlendirmeye, `git reset --hard` ya da
  zorla push yapmaya kalkarsa komut çalışmadan durur. Ajanı izin sormadan çalıştıran biri için en değerli madde.
- **Sınırı:** Kazaya karşıdır, güvenlik duvarı değildir. Tek dosya silme ve betik içindeki komut geçer.
- **Dosyalar:** `.beyin/hooks/komut_bekcisi.py`, `.beyin/scripts/antigravity_hooks.py`,
  `.beyin/scripts/antigravity_kur.py`; sonra `python .beyin\scripts\antigravity_kur.py` koş, Antigravity'yi yeniden aç.
- **Sende var mı:** `.agents/hooks.json` içinde `PreToolUse` varsa var.
- **Sına:** Ajandan boş bir deneme git deposunda `git reset --hard` çalıştırmasını iste; durmalı.

### Y04 · Her cevaptan sonra açılan boş siyah pencere
- **Ne:** Arka plandaki özet işçisi Windows Terminal'de boş bir `python.exe` penceresi açıyordu. Nedeni gerçek
  bir Windows'ta bulundu; düzeltme orada henüz denenmedi, ilk deneyen sen olabilirsin.
- **Dosyalar:** `.beyin/scripts/_portalock.py`
- **Sende var mı:** Dosyada `CREATE_NO_WINDOW` geçiyorsa var.

### Y05 · Notlarda arama gerçekten kullanılıyor
- **Ne:** Türkçe ekleri budayan, eş anlamlı bilen, dosya ve satır veren arama. Eskisi de vardı ama talimatlarda adı
  geçmediği için ajan kullanmıyordu: 104 oturumda bir kez çağrılmıştı.
- **Dosyalar:** `.beyin/scripts/memory_search.py`, `memory_lookup.py`, `select_threads.py`, `.beyin/arama/`
- **Elle (asıl fark bu):** `AGENTS.md` rota tablosuna ekle:
  `| Geçmişte konuşulan, "bunu yapmıştık" | Önce python .beyin/scripts/memory_lookup.py "sorgu" --format text, sonra kaynak dosyayı aç |`
- **Kendi klasörlerin:** Numarasız not klasörlerini de aratmak için `memory_search.py` içindeki `ROOTS` listesine ekle.
- **Sına:** Eski bir konunun iki kelimesini ara.

### Y06 · Akşam derlemesini kapatmak
- **Ne:** `550-derlenmis-bilgi-tabani` her akşam kota harcar. Kitin geliştiği sistemde ölçüldü: 595 oturumun yalnız 18'i bir makale açmış.
  Makaleleri aramaya katmak 30 soruluk denemede doğru kanıtı bulma sayısını 8'den 5'e düşürmüş. Orada kapatıldı.
- **Önce ölç:** Senin kullanıcın o makaleleri okuyorsa açık kalsın.
- **Dosyalar:** `.beyin/scripts/flush.py`, `beyin_doktor.py`. **Elle:** boş bir `.beyin/derleme-kapali` dosyası aç.
  Dosyayı silmek derlemeyi geri açar.

## İşine göre

### Y07 · Süresi dolan ve önemli kurallar
- **Ne:** Kural satırına `[geçerli: 15.01.2027]` yazarsan o tarihten sonra açılışta görünmez; `[önem: yüksek]` üste çıkar.
- **Dosyalar:** `.beyin/scripts/acilis_suzgeci.py`, `.beyin/hooks/session_start.py`
- **Sına:** `python .beyin\scripts\acilis_suzgeci.py --hepsi 850-hafiza\calisma-cekirdegi.md`

### Y08 · Hafıza dosyasına güvenli yazım
- **Ne:** `## İlgili kişiler` gibi başlıklarda metni yanlış yere ekleme ve bağlantılı (symlink) notu kopyaya çevirme hataları kapandı.
- **Dosyalar:** `.beyin/scripts/vault_write.py`

### Y09 · Pohpohlamayan geri bildirim (`dobra`)
- **Ne:** "Nasıl olmuş?" deyince önce hüküm, sonra en güçlü itiraz. Israr edince değil, yeni kanıt gelince fikir değiştirir.
- **Dosyalar:** `.agents/skills/dobra/`

### Y10 · "Bitti" demeden önce kendini çürütme (`oz-denetim`)
- **Ne:** Ajan teslimden önce iddialarını gördüm, çıkardım, varsaydım diye ayırır ve en önemlilerini sınar.
- **Dosyalar:** `.agents/skills/oz-denetim/`

### Y11 · Claude Code desteği
- **Ne:** Aynı vault artık Claude Code ile de açılır: hafıza açılışta gelir, özet oturum kapanınca yazılır, riskli komut durur.
- **Kur:** `python araclar\kur.py --hedef <vault> --guncelle --claude`. İki araç birden: `--claude --antigravity`.
- **Sende var mı:** `.claude/settings.json` içinde `claude_hooks.py` geçiyorsa var.
- **Sına:** `python .beyin\scripts\beyin_doktor.py` içinde "Claude Code hook kaydı" satırı OK olmalı.

### Y12 · Tercihlerin gerçekten kurala dönüşüyor
- **Ne:** Kişiselleştirme sayfası yenilendi: dokuz kısa adım, ödevde nasıl yardım edeceği, neyi sormadan yapabileceği, neyi
  not etmeyeceği. Eskiden cevaplar açılışta okunmayan bir notta kalıyordu; artık her oturumda yüklenen kurallara giriyor.
- **Dosyalar:** `.beyin/scripts/flush.py` (`--guncelle` getirir).
- **Elle:** `araclar\profil-anketi.html` sayfasını aç, kullanıcı doldurup `profil.json` indirsin. Sonra
  `python araclar\kur.py --hedef <vault> --profil <profil.json> --kuru` koş (dosya yazmaz). `ELLE` satırının altındaki
  kuralları `850-hafiza/calisma-cekirdegi.md` içindeki `## Kurallar` bölümüne ekle. Kaydedilmeyecek konu seçildiyse
  onları `.beyin/config/kaydetme.txt` dosyasına virgülle ayırarak yaz.
- **Sende var mı:** `calisma-cekirdegi.md` içinde "Kurulumda seçilen tercihler" geçiyorsa var.
- **Sına:** Yeni oturumda "ödevde takılırsam nasıl yardım edersin?" diye sor.

## Hazır kodu olmayan fikirler

Kullanıcı isterse kendi sisteminde sen kur:

- **Soru düzeni:** Sonucu değiştiren soruları işin başında, karar sorularını sonunda, her birine önerinle birlikte sor;
  iş sırasında dağıtma. `850-hafiza/calisma-cekirdegi.md` dosyasına kural olarak yaz.
- **Öğren ya da yap ayrımı:** Ders çalışırken önce kullanıcının denemesini iste, iş yaparken doğrudan yap.
- **İki bilgisayar:** Vault'u özel bir GitHub deposuyla saat başı eşitle; çakışmada dur ve sor, zorla push yapma.
- **Yedek tatbikatı:** Ara sıra yedeği boş bir klasöre geri aç ve notların geldiğini gör.
