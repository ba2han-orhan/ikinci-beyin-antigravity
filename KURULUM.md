# KURULUM.md — İkinci Beyin Kurulum Rehberi (Windows 11, AI için)

> Sen bu repoyu indiren yapay zekâ asistanısın: **Claude Code** ya da **Google Antigravity** (IDE ya da `agy` CLI).
> Claude Code isen önce hemen aşağıdaki "Claude Code notları"nı oku; metindeki Antigravity adımlarının karşılığı oradadır.
> Karşındaki kişi kendi Obsidian vault'unun üstüne, oturumlar arasında **kendiliğinden hatırlayan**
> bir ikinci beyin kurmak istiyor. Bu dosya eksiksiz kurulum talimatıdır. Baştan sona bir kez oku,
> sonra aşamaları sırayla uygula. Komutlar **Windows 11 PowerShell** içindir; Linux ve macOS'ta
> aynı adımlar `python3` ile çalışır.

---

## Claude Code notları

Kullanıcı Claude Code kullanıyorsa aşamaları aynı sırayla uygula, şu farklarla:

- **Ön koşul (aşama 0):** `agy` yerine `claude --version` çalışmalı ve giriş yapılmış olmalı. Özetleyici arka planda
  `claude -p --model haiku` çağırır. Git Bash ya da WSL şart değildir.
- **Kurulum (aşama 4):** `kur.py` komutunun sonuna `--claude` ekle. Hook'lar `<vault>\.claude\settings.json` dosyasına
  yazılır; oradaki diğer ayarlar korunur, ilk hâli `settings.json.kurulum-oncesi` olarak saklanır. İki araç birden
  kullanılacaksa `--claude --antigravity`.
- **Yönlendirici:** Claude Code `CLAUDE.md` okur; dosya tek satırla `AGENTS.md`'yi içeri alır. Vault'ta zaten bir
  `CLAUDE.md` varsa kurulum ona dokunmaz: sonuna `@AGENTS.md` satırını eklemeyi öner, onay alırsan ekle.
- **Doğrulama (aşama 5):** `python .beyin\scripts\beyin_doktor.py` çıktısında "Claude Code hook kaydı ... 7 olay bağlı" ve
  "Canlı deneme" OK olmalı. Antigravity'ye özel kontrolleri atla.
- **Kurulumdan sonra:** bu oturumu kapat, `cd "<vault>"; claude` ile yeniden aç, klasöre güven sorusunu onayla.
- **Özet zamanı:** oturum kapanınca ya da sıkıştırmadan önce yazılır; Antigravity'deki gibi her tur sonunda değil.
- **Vault taşınırsa:** `python .beyin\scripts\claude_kur.py`; kaldırmak için `--kaldir`.

---

## Fikir (kullanıcıya kendi cümlelerinle, kısaca anlat)

AI sohbetleri her oturumda kullanıcıyı unutur. Bu sistem bunu düzeltir: Obsidian vault'u ortak
hafıza olur, Antigravity onu sürer. Hafıza bir disiplin değil, **mekanizmadır**:

1. **Oturum başı** — hook, son oturum özetini, açık konuları, kuralları ve son gözlemi bağlama koyar.
2. **Her yanıt turu sonu** — asistan boşta kalınca hook arka planda konuşmayı `agy -p` ile özetler ve
   `800-gunluk-oturum-kayitlari/GG.AA.YYYY.md` dosyasına yazar.
3. **Akşam (18:00 sonrası ilk fırsatta)** — derleyici günlük logları `550-derlenmis-bilgi-tabani/`
   altında birbirine bağlı kavram makalelerine çevirir.
4. **İlişkisel katman** — asistan anlamlı oturum sonunda `850-hafiza/` dosyalarını (son oturum,
   aktif konular, gözlemler, kurallar) kendisi günceller. Kullanıcı düzeltme yaptığında kural yazar.

API anahtarı gerekmez; özetleyici ve derleyici kullanıcının Antigravity aboneliğiyle çalışır.

---

## Senin için kurallar (her şeyden önce)

1. **Türkçe konuş.** Kısa satırlarla ne yaptığını söyle: "Vault'u inceliyorum…", "Hook'ları bağlıyorum…".
2. **Asla yok etme.** Kullanıcının mevcut notlarını taşıma, yeniden adlandırma, silme, düzenleme.
   Hedefte zaten olan bir dosyanın üzerine yazma; göster ve sor. `araclar/kur.py` bunu zaten
   garanti eder; elle kopyalama yapma.
3. **Önce soru, sonra kurulum.** 2. aşamadaki soruları sormadan hedef vault'a hiçbir şey yazma.
4. **Her `{{YER_TUTUCU}}` doldurulur.** Kurulumdan sonra hiçbir dosyada `{{...}}` kalmaz.
5. **Her aşamayı doğrula**, sonra devam et. Sonunda ilk çalıştırma raporunu ver.
6. **İsteğe bağlı adımda takılma.** Yedek zamanlayıcısı ya da remote kurulamazsa not al, söyle, devam et.
7. **Sırları koru.** `.env` gibi dosyalar asla commit edilmez.
8. **Kit otomatik testlerle gerçek Windows'ta denenir** (GitHub Actions), ama gerçek Claude ya da Antigravity hesabıyla
   Windows'ta açılmış bir oturum henüz denenmedi.
   Bir adım beklenmedik hata verirse tahmin etme: hata metnini kullanıcıya göster, "Sorun giderme"
   tablosuna bak, çözemezsen kullanıcıdan kit'in sahibine iletmesini iste.

---

## AŞAMA 0: Ön koşullar

PowerShell'de:

```powershell
python --version; git --version; agy --version
```

- **python** 3.10 ya da üstü olmalı. `python` yazınca Microsoft Store açılıyorsa ya da sürüm
  yazmıyorsa gerçek Python kurulu değil (Store'daki boş kısayol): `winget install Python.Python.3.12`,
  sonra PowerShell'i kapatıp aç. `py -3 --version` çalışıyorsa bu komutları `py -3` ile de verebilirsin.
- **git** yoksa: `winget install Git.Git` (yedek ve sürüm geçmişi için).
- **agy** (Antigravity CLI) PATH'te olmalı ve giriş yapılmış olmalı. Özetleyici ve derleyici `agy -p`
  çağırır; yoksa hafıza oturum başında gelir ama günlük özet ve bilgi tabanı oluşmaz. `agy` bulunamazsa
  Antigravity'nin kurulumundan CLI'yi etkinleştirmesini iste (`agy install`), sonra yeni PowerShell aç.

Eksik olanı **onay alarak** kur. Bu aşamada vault'a dokunma.

---

## AŞAMA 1: Repoyu geçici bir yere al

Bu repo zaten indirildiyse yolunu not et (`KURULUM.md`'nin bulunduğu klasör = `$REPO`). Değilse:

```powershell
$REPO = "$env:TEMP\ikinci-beyin-antigravity"
git clone https://github.com/ba2han-orhan/ikinci-beyin-antigravity $REPO
```

---

## AŞAMA 2: Soru-cevap (zorunlu kişiselleştirme)

**Önce sor:** "Profil anketini (`araclar\profil-anketi.html`) doldurdun mu?" Doldurmadıysa sayfayı sen aç
(`Start-Process "$REPO\araclar\profil-anketi.html"`), kullanıcı bitirip `profil.json` indirince devam et. Doldurduysa
`profil.json` yolunu al (genelde `$env:USERPROFILE\Downloads\profil.json`), 1–5. soruları atla (cevaplar dosyada), yalnız 6–9'u sor ve aşama 4'te
`--profil <yol>` kullan. Sayfayı istemezse aşağıdaki soruları sor.

Soruları **tek tek** ya da küçük gruplar hâlinde, gündelik dille sor. Her sorunun neden önemli
olduğunu yarım cümleyle söyle. Cevapları not et; sonunda özetleyip onay al.

| # | Soru | Yer tutucu | Not |
| --- | --- | --- | --- |
| 1 | "Sana nasıl hitap edeyim, adın ne?" | `{{KULLANICI_ADI}}` | |
| 2 | "Asistanının bir adı olsun mu? (ör. Echo, Atlas, Nova)" | `{{ASISTAN_ADI}}` | İstemezse `Asistan` |
| 3 | "Kendini 1-2 cümleyle anlatır mısın? Ne iş yapıyorsun, neyle uğraşıyorsun?" | `{{KULLANICI_BAGLAM}}` | Hafızanın ilk çapası |
| 4 | "Şu sıralar en çok hangi alanlara odaklanıyorsun?" | `{{ODAK_ALANLARI}}` | Virgülle liste |
| 5 | "Nasıl bir konuşma tarzı istersin?" Seçenek sun: *sıcak ve direkt* · *kuru ve iş odaklı* · *samimi ve esprili* · *kendi tarifin* | `{{TON}}` | |
| 6 | "Obsidian vault'un nerede? (klasör yolu, ör. `C:\Users\ad\Documents\Vault`)" | hedef yol | Yolu doğrula: `Test-Path`, `.obsidian` var mı |
| 7 | "Beyni mevcut vault'unun **içine** mi kuralım (önerilen: notlarına dokunmadan yanına numaralı klasörler eklenir), yoksa **ayrı yeni** bir vault mu?" | hedef yol | Ayrıysa yeni klasör yolu iste |
| 8 | "Vault'un adı ne olsun?" | `{{VAULT_ADI}}` | Varsayılan: klasör adı |
| 9 | "Notlarını otomatik yedekleyelim mi? Özel (private) bir GitHub reposu var mı ya da açalım mı?" | — | Aşama 6 |

`{{BUGUN}}` = `Get-Date -Format "dd.MM.yyyy"`. `{{MEVCUT_NOTLAR_SATIRI}}` aşama 3'te üretilir.

---

## AŞAMA 3: Mevcut vault'u incele (salt okunur)

```powershell
$HEDEF = "<cevap 6/7>"
Get-ChildItem $HEDEF -Force | Select-Object -First 50 Name
(Get-ChildItem $HEDEF -Recurse -Filter *.md -File | Where-Object { $_.FullName -notmatch '\\\.' }).Count
Test-Path "$HEDEF\AGENTS.md"; Test-Path "$HEDEF\.agents\hooks.json"
git -C $HEDEF status -s 2>$null | Select-Object -First 5
```

Kullanıcıya kısa özet ver: kaç not var, hangi üst klasörler var, çakışma riski olan şeyler
(`AGENTS.md`, `.agents/hooks.json`, `000-…`/`850-…` gibi aynı adlı klasörler, mevcut git deposu).

- Vault'ta **zaten `AGENTS.md` varsa**: kurulum onu atlar. Kurulumdan sonra `$REPO\sablon\AGENTS.md`
  içeriğini kullanıcının dosyasının **sonuna** eklemeyi öner; onay alırsan ekle.
- Mevcut `.agents\hooks.json` varsa kurulum yalnız `beyin` girdisini ekler, kullanıcının diğer
  hook'larına dokunmaz.
- Kullanıcının mevcut üst klasörlerinden tek satırlık bir yönlendirme yaz ve `MEVCUT_NOTLAR_SATIRI`
  yap. Örnek:
  `Kullanıcının mevcut notları: \`Dersler/\`, \`Fikirler/\`, \`Günlük/\`. Okumak serbest; taşımak, yeniden adlandırmak ve düzenlemek onayla.`
  Mevcut not yoksa boş bırak.

---

## AŞAMA 4: Kur

Değerleri JSON'a yaz: **dosya yazma aracınla**, `$env:TEMP\beyin-degerler.json` yoluna, UTF-8 olarak
(PowerShell'in borusu Türkçe karakterleri bozar; `kur.py` BOM'lu UTF-8'i de okur). İçerik:

```json
{
  "VAULT_ADI": "...",
  "ASISTAN_ADI": "...",
  "KULLANICI_ADI": "...",
  "KULLANICI_BAGLAM": "...",
  "ODAK_ALANLARI": "...",
  "TON": "...",
  "BUGUN": "GG.AA.YYYY",
  "MEVCUT_NOTLAR_SATIRI": "..."
}
```

Önce kuru koşu, planı kullanıcıya göster:

```powershell
python "$REPO\araclar\kur.py" --hedef $HEDEF --degerler "$env:TEMP\beyin-degerler.json" --kuru
```

Anket varsa `--profil profil.json` ekle; `--degerler` dosyasına yalnız `VAULT_ADI` ve
`MEVCUT_NOTLAR_SATIRI` yazman yeter (elle verilen değer anketi ezer). Kurulum ayrıca
`850-hafiza\kullanici-profili.md` yazar; asistan ilk oturumda projeleri, hedefi ve tarihleri buradan
ilgili notlara dağıtır. Davranış tercihleri ise `calisma-cekirdegi.md` içine kural olarak girer (açılışta yüklenir),
kaydedilmeyecek konular `.beyin/config/kaydetme.txt` dosyasına yazılır. Raporda `ELLE` satırı çıkarsa o kuralları sen ekle.

Onay gelince uygula:

```powershell
python "$REPO\araclar\kur.py" --hedef $HEDEF --degerler "$env:TEMP\beyin-degerler.json"
```

Script ne yapar: şablonu kopyalar (hedefte olanı **atlar**), yer tutucuları doldurur, skill'leri
`.agents\skills` altına koyar ve hook'ları `.agents\hooks.json` dosyasına **bu makinenin mutlak
yollarıyla** yazar (Python'un tam yolu dahil; bu yüzden `PATH`'e bağımlı değildir). Çıktının
sonunda `YER TUTUCU KONTROLÜ: temiz` görmelisin. `ATLANAN` listesi boş değilse kullanıcıya göster;
atlanan dosya bir hafıza dosyasıysa (`850-hafiza\…`) birleştirmeyi elle öner, zorla yazma.

Kurulan yapı:

| Klasör | Ne için |
| --- | --- |
| `000-gelen-kutusu/` | Ham fikirler; mesajın sonuna ` 000` yazmak buraya kaydeder |
| `100-komuta-merkezi/` | Kontrol paneli (ana sayfa), haftalık özet |
| `200-hedefler/` | Hedefler ve tarihler |
| `300-projeler/` | Her proje için `<proje>-proje-durum-ozeti.md` |
| `500-kalici-bilgi/` | İnsan yazımı kalıcı notlar |
| `550-derlenmis-bilgi-tabani/` | Makinenin derlediği kavramlar — **elle düzenlenmez** |
| `600-araclar-ve-kaynaklar/` | Araçlar, kaynaklar, beyin bileşen listesi |
| `800-gunluk-oturum-kayitlari/` | Otomatik günlük oturum özetleri |
| `850-hafiza/` | Kimlik, kurallar, aktif konular, son oturumlar, gözlemler, hata defteri |
| `900-arsiv/` | Biten işler, eski hafıza girdileri |
| `950-sablonlar/` | Yeni not şablonu |
| `.beyin/` | Hook'lar ve script'ler (Obsidian gizli klasörleri göstermez) |
| `.agents/` | Antigravity: `hooks.json` ve `skills/` |
| `AGENTS.md` | Vault'un yönlendiricisi; asistan her oturumda bunu okur |

---

## AŞAMA 5: Doğrula

Vault kökünde:

```powershell
cd $HEDEF
python .beyin\scripts\beyin_doktor.py
python .beyin\scripts\hafiza_lint.py
```

Beklenen: `beyin_doktor.py` çıktısında `HATA` yok. `Dosyalar`, `Hook kaydı`, `Canlı deneme`
(SessionStart bağlam üretti), `Python`, `agy` satırları `OK`. `Günlük log`, `Derleme` ve `Git`
için `UYARI` yeni vault'ta normaldir. `hafiza_lint.py` hata vermemeli.

İsteğe bağlı uçtan uca deneme (bir `agy` çağrısı harcar): kullanıcıyla gerçek bir oturum yap,
oturum sonunda birkaç saniye sonra `800-gunluk-oturum-kayitlari\` altında bugünün dosyasının
oluştuğunu gör. Sahte veriyle deneme yapma; derleyici sahte veriyi bilgi tabanına işler.

---

## AŞAMA 6: Git ve yedek

Vault kullanıcının hafızası; ilk günden sürümle.

```powershell
cd $HEDEF
if (-not (git rev-parse --is-inside-work-tree 2>$null)) { git init -q }
git add -A
git diff --cached --name-only | Select-String -Pattern 'settings\.local\.json|\.env$|\.bak$|\.yedek'
# Yukarıdaki satır bir şey yazdırırsa: git reset -q ve .gitignore'u düzelt
git commit -qm "İkinci beyin kuruldu"; git log --oneline -1
```

Vault zaten bir git deposuysa ve kullanıcının kendi `.gitignore`'u varsa, şablonun `.gitignore`
satırları atlanmış olabilir; `$REPO\sablon\.gitignore` içindeki satırları eksikse **ekle** (silme).

**Remote (önerilir, cevap 9 evetse):** Notlar kişisel olduğu için repo mutlaka **private** olmalı.
`gh` varsa: `gh repo create <ad> --private --source . --push`. Yoksa kullanıcıdan boş private repo
adresini iste: `git remote add origin <adres>; git push -u origin HEAD`.

**Otomatik yedek:** `.beyin\scripts\yedek.py` değişiklik varsa commit'ler, remote varsa push'lar;
hata olursa bir sonraki oturumun başında uyarı çıkar. Zamanlayıcı (kullanıcı onayıyla), 3 saatte bir:

```powershell
$py = (Get-Command python).Source
schtasks /Create /SC HOURLY /MO 3 /TN "IkinciBeyinYedek" /TR "`"$py`" `"$HEDEF\.beyin\scripts\yedek.py`"" /F
```

Olmazsa yedeği elle çalıştırmayı (`python .beyin\scripts\yedek.py`) öğret ve devam et.

---

## AŞAMA 7: İlk çalıştırma raporu

Kullanıcıya şu biçimde kısa bir rapor ver:

```
✅ İkinci beyin kuruldu: <HEDEF>
- Asistan: <ASISTAN_ADI> · Ton: <TON>
- Mevcut notlar: <N> not, dokunulmadı
- Hook'lar: 5 Antigravity olayı bağlı (oturum başı, her mesaj, komut öncesi, araç sonrası, tur sonu)
- Skill'ler: beyin-doktor, haftalik-ozet, hata-defteri, gecmis-import, dobra, oz-denetim
- Yedek: <git commit / remote / zamanlayıcı durumu>
- Atlanan dosyalar: <varsa>
```

Sonra kullanım talimatını ver:

1. **Antigravity'yi kapat ve vault klasörünü açarak yeniden başlat** (File → Open Folder). Hook'lar çalışma klasöründeki `.agents\hooks.json` dosyasından yüklenir;
   klasör vault olmazsa hafıza gelmez. Güven/izin sorarsa onayla.
2. **İlk oturumda iki şeyi sına:**
   - Asistana "Adın ne, beni tanıyor musun?" diye sor. Adını (`ASISTAN_ADI`) ve kullanıcının
     adını biliyorsa `AGENTS.md` okunuyor demektir. Bilmiyorsa Antigravity bu sürümde
     `AGENTS.md` okumuyor: `AGENTS.md` içeriğini aynı klasöre `GEMINI.md` olarak kopyala (ve
     kullanıcıya iki dosyanın ayrı tutulduğunu, birini değiştirince diğerini de değiştirmek
     gerektiğini söyle).
   - İkinci oturumda "geçen sefer ne yaptık?" diye sor; ilk oturumun özeti geliyorsa hafıza
     döngüsü tamam.
3. Normal konuş. Oturum sonunda özet kendiliğinden düşer; akşam bilgi tabanına derlenir.
4. Mesajın sonuna ` 000` yazarsan mesaj gelen kutusuna kaydedilir.
5. Asistan bir şeyi yanlış yaparsa "bunu böyle yapma" de; kural olarak kaydeder.
6. Faydalı komutlar: "beyin doktor" (sağlık kontrolü), "haftalık özet", "hata defterine bak",
   "eski ChatGPT/Claude geçmişimi aktar" (`gecmis-import`).

---

## Sonra: güncelleme ve kaldırma

**Güncelleme:** Seçerek almak için `YENILIKLER.md` dosyasını izle. Hepsini almak için: repo güncellenirse yalnız mekanik katman (hook, script, skill) yenilenir; hafıza ve
notlara dokunulmaz:

```powershell
cd $REPO; git pull
python "$REPO\araclar\kur.py" --hedef $HEDEF --guncelle
```

Ardından "beyin doktor" de.

**Vault taşınırsa:** `python .beyin\scripts\antigravity_kur.py` (yeni yolları yazar).

**Kaldırma:** `python .beyin\scripts\antigravity_kur.py --kaldir` (yalnız beyin hook girdisini siler),
zamanlayıcıyı kaldır (`schtasks /Delete /TN IkinciBeyinYedek /F`). Klasörler kullanıcının verisidir;
silmeden önce mutlaka sor.

---

## Sorun giderme

| Belirti | Bak |
| --- | --- |
| Oturum başında hafıza gelmiyor | Antigravity vault klasöründe mi açıldı? `python .beyin\scripts\beyin_doktor.py` → `Hook kaydı` ve `Canlı deneme` satırları. Canlı deneme `OK` ama oturumda hafıza yoksa hook'u Antigravity çalıştırmıyor: aşağıdaki "Hook komutu çalışmıyor" satırına bak. |
| Hook komutu çalışmıyor | `.agents\hooks.json` içindeki `command` değerini PowerShell'e yapıştırıp stdin'e `{"conversationId":"x"}` vererek elle dene. Yol boşluk içeriyorsa tırnaklıdır; Antigravity komutu PowerShell ile çalıştırıyorsa baştaki tırnaklı yol hata verir: Python'u boşluksuz bir yola kur ya da komutu `& "yol" ...` biçimine çevir ve kit sahibine bildir. |
| Günlük log oluşmuyor | `agy` PATH'te ve girişli mi? `.beyin\scripts\.state\last-flush.json` içindeki `detail` alanı. Özet her yanıt turu bitince **3 dakika sessizlikten sonra** yazılır; hemen bakma. |
| Derleme olmuyor | 18:00'den sonra bir oturum açılınca tetiklenir; elle: `python .beyin\scripts\compile.py` |
| Türkçe karakterler bozuk | Hook'lar UTF-8'e zorlanmıştır. Bozuk görünen yer PowerShell konsoludur: `[Console]::OutputEncoding = [Text.Encoding]::UTF8` |
| `python` Microsoft Store açıyor | Gerçek Python kurulu değil: `winget install Python.Python.3.12`, yeni PowerShell. |
| `ZoneInfo` / `tzdata` hatası | Kit bunu yakalar (Türkiye saati UTC+3 sabittir). Başka bir yerde çıkarsa `python -m pip install tzdata`. |
| Yedek push başarısız | `git push` elle çalışıyor mu? Kimlik bilgisi için `gh auth login`. |
