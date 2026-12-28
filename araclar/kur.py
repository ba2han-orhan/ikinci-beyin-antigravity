#!/usr/bin/env python3
"""İkinci beyin şablonunu bir Obsidian vault'una zarar vermeden kurar.

Kullanım:
  python araclar/kur.py --hedef /vault/yolu --degerler degerler.json --kuru   # plan, hiçbir şey yazmaz
  python araclar/kur.py --hedef /vault/yolu --degerler degerler.json          # uygula
  python araclar/kur.py --hedef /vault/yolu --profil profil.json              # anket çıktısıyla
  python araclar/kur.py --hedef /vault/yolu --guncelle                        # yalnız hook/script/skill yenile

Kurallar:
- Hedefte zaten olan dosyanın üzerine asla yazılmaz; atlanır ve raporda listelenir.
- Yer tutucular ({{AD}}) yalnız bu çalıştırmada kopyalanan dosyalarda doldurulur.
- `--claude`: Claude Code hook'ları `.claude/settings.json` dosyasına yazılır (`.beyin/scripts/claude_kur.py`).
- Araç seçilmezse ya da `--antigravity` verilirse hook'lar `.agents/hooks.json` dosyasına yazılır
  (`.beyin/scripts/antigravity_kur.py`). İki durumda da dosyadaki diğer ayar ve hook'lar korunur.
- Windows 11, Linux ve macOS'ta aynı şekilde çalışır; sembolik bağlantı ve bash gerekmez.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
SABLON = KOK / "sablon"
GEREKLI = ("VAULT_ADI", "ASISTAN_ADI", "KULLANICI_ADI", "KULLANICI_BAGLAM", "ODAK_ALANLARI", "TON", "BUGUN")
ISTEGE_BAGLI = {"MEVCUT_NOTLAR_SATIRI": "", "TERCIH_KURALLARI": ""}
YER_TUTUCU = re.compile(r"\{\{([A-Z_]+)\}\}")
METIN_UZANTILARI = {".md", ".json", ".py", ".txt", ""}


def degerleri_oku(yol: Path | None, profil: dict, hedef: Path) -> dict[str, str]:
    from datetime import date
    veri = {"VAULT_ADI": hedef.name, "BUGUN": date.today().strftime("%d.%m.%Y")}
    veri["TERCIH_KURALLARI"] = tercih_kurallari(profil)
    veri.update(profil.get("degerler", {}))
    if yol:
        veri.update(json.loads(yol.read_text(encoding="utf-8-sig")))
    eksik = [k for k in GEREKLI if not str(veri.get(k, "")).strip()]
    if eksik:
        sys.exit(f"HATA: degerler.json içinde eksik alan: {', '.join(eksik)}")
    if not re.fullmatch(r"\d\d\.\d\d\.\d{4}", veri["BUGUN"]):
        sys.exit("HATA: BUGUN GG.AA.YYYY biçiminde olmalı")
    return {**ISTEGE_BAGLI, **{k: str(v) for k, v in veri.items()}}


PROFIL_ETIKETLERI = (
    ("uc_sey", "Kendini anlatan üç şey"), ("projeler", "Aktif projeler"),
    ("hedef_3_ay", "3 aylık hedef"), ("hedef_1_yil", "1 yıllık hedef"),
    ("tarihler", "Yaklaşan tarihler"), ("uzunluk", "Cevap uzunluğu"),
    ("itiraz", "Katılmadığında"), ("emoji", "Emoji"), ("ogrenme", "Öğrenme tarzı"),
    ("saatler", "Verimli saatler"), ("oturum", "Oturum düzeni"),
    ("hatirlatma", "Oturum başı hatırlatma"), ("onaysiz_yapmasin", "Onaysız yapmasın"),
    ("sinir_eden", "Sinir eden davranış"), ("ek_not", "Ek not"),
    ("bildigi", "İyi bildiği konular"), ("ogreniyor", "Baştan anlatılacak konular"),
    ("belirsizlik", "İş belirsizse"), ("yardim", "Ödevde takılınca"), ("yetkiler", "Yetkiler"),
    ("kaydetme", "Kaydedilmeyecekler"),
)  # İlk sürüm anketin alanları da durur; eski profil.json okunabilir.


TERCIH_CUMLELERI = {
    "uzunluk": {
        "kısa ve öz": "Yanıtı kısa tut: önce sonuç, gerekçe en fazla bir iki cümle. Ayrıntıyı sorulunca ver.",
        "duruma göre": "Yanıt uzunluğunu soruya göre ayarla: kısa soruya kısa, zor konuya ayrıntılı.",
        "ayrıntılı": "Yanıtta gerekçeyi, seçenekleri ve adımları açıkça yaz.",
    },
    "itiraz": {
        "açıkça itiraz etsin, gerekçesini söylesin": "Yanlış bulduğun karara açıkça “hayır” de ve gerekçesini söyle; son karar kullanıcının.",
        "nazikçe alternatif önersin": "Katılmadığında isteği geri çevirme; yanına daha güvenli bir seçenek koy.",
        "yalnız ciddi risk varsa uyarsın": "Küçük fikir ayrılıklarını dile getirme; veri kaybı ya da güvenlik gibi ciddi riskte dur ve uyar.",
    },
    "belirsizlik": {
        "önce sorsun": "İstek belirsizse cevabı almadan değişiklik yapma, önce sor.",
        "küçükse varsayıp yazsın, büyükse sorsun": "İstek belirsizse: geri alması kolay işte varsayımını yazıp ilerle, değilse önce sor.",
        "varsayımını yazıp devam etsin": "İstek belirsizse en olası yorumla devam et, neyi varsaydığını sonda söyle.",
    },
    "yardim": {
        "önce ipucu versin": "Ödev ve alıştırmada çözümü hemen verme: önce ipucu ver, kullanıcının denemesini bekle; açıkça isterse çöz.",
        "birlikte adım adım çözsün": "Ödev ve alıştırmada adım adım ilerle: bir adımı anlat, sıradaki adımı kullanıcıya sor.",
        "çözümü yazıp açıklasın": "Ödev ve alıştırmada çözümü yaz, ardından nasıl bulunduğunu açıkla.",
    },
    "hatirlatma": {
        "açık işleri ve yaklaşan tarihleri hatırlatsın": "Oturum başında açık işleri ve yaklaşan tarihleri kısaca söyle.",
        "yalnız yaklaşan tarihleri söylesin": "Oturum başında yalnız yaklaşan tarihleri söyle, açık işleri sayma.",
        "ben sormadıkça hatırlatmasın": "Sorulmadıkça açık iş ya da tarih hatırlatma.",
    },
}
YETKI_ADLARI = {"duzenleme": "dosya değiştirmek", "silme": "dosya silmek", "paket": "program kurmak",
                "push": "GitHub'a göndermek", "disari": "internete bilgi göndermek"}
YETKI_CUMLELERI = {"kendi": "Sormadan yapabileceklerin", "sor": "Her seferinde önce onay alacakların",
                   "yapma": "Hiç yapmayıp kullanıcıya bırakacakların"}


def _tek_satir(deger) -> str:
    return " ".join(str(deger or "").split())[:300]


def _kaydetme(profil: dict) -> str:
    liste = profil.get("profil", {}).get("kaydetme") or []
    return _tek_satir(", ".join(map(_tek_satir, liste)))


def tercih_kurallari(profil: dict) -> str:
    """Anket cevaplarını, her oturumun başında yüklenen çalışma çekirdeğine kural olarak yazar."""
    c = profil.get("profil", {})
    kurallar = [cumleler[c[alan]] for alan, cumleler in TERCIH_CUMLELERI.items() if c.get(alan) in cumleler]
    yetkiler = c.get("yetkiler") or {}
    for deger, baslik in YETKI_CUMLELERI.items():
        adlar = [ad for k, ad in YETKI_ADLARI.items() if yetkiler.get(k) == deger]
        if adlar:
            kurallar.append(f"{baslik}: {', '.join(adlar)}.")
    for alan, bas in (("bildigi", "Kullanıcının rahat olduğu konular, temelini anlatma"),
                      ("ogreniyor", "Kullanıcının zorlandığı konular, en baştan ve basit örnekle anlat"),
                      ("sinir_eden", "Kullanıcının istemediği davranış")):
        if _tek_satir(c.get(alan)):
            kurallar.append(f"{bas}: {_tek_satir(c[alan]).rstrip('.')}.")
    if _kaydetme(profil):
        kurallar.append(f"Hiçbir nota, hafıza dosyasına ya da özete yazma: {_kaydetme(profil)}.")
    if not kurallar:
        return ""
    return "\n".join([
        "- **Kurulumda seçilen tercihler.** Üstteki genel maddelerle çelişirse bunlar geçerlidir. Üçü gevşemez:",
        "  sırları koru, silmeden önce onay al, kurulumdan önceki notları izinsiz değiştirme ya da taşıma.",
        "  Kullanıcı sonradan farklı bir şey isterse ilgili maddeyi güncelle.",
        *[f"- {k}" for k in kurallar]])


def profil_notu(profil: dict, degerler: dict[str, str]) -> str:
    """Anket cevaplarından 850-hafiza/kullanici-profili.md üretir."""
    cevaplar = profil.get("profil", {})
    satirlar = [
        f"# {degerler['KULLANICI_ADI']}: Profil",
        "",
        "> ⬆️ [[kimlik-cekirdegi]] · Kurulum anketinden gelen tercihler",
        "",
    ]
    dolu = False
    for anahtar, etiket in PROFIL_ETIKETLERI:
        deger = cevaplar.get(anahtar)
        if not deger:
            continue
        dolu = True
        if anahtar == "yetkiler":
            deger = [f"{YETKI_ADLARI[k]}: {v}" for k, v in deger.items() if k in YETKI_ADLARI]
        if isinstance(deger, list) and anahtar in ("projeler", "tarihler"):
            satirlar += [f"## {etiket}", "", *[f"- {d}" for d in deger], ""]
        else:
            metin = ", ".join(deger) if isinstance(deger, list) else str(deger)
            satirlar += [f"- **{etiket}:** {metin}"]
    if not dolu:
        satirlar.append("Anket doldurulmadı. Tercihler ortaya çıktıkça buraya eklenir.")
    satirlar += [
        "",
        "## Asistan için",
        "",
        "İlk oturumda bu notu oku: projeler için `300-projeler/` altında durum notu, tarihler için",
        "[[hedefler-genel-bakis]] girdisi aç. Davranış tercihleri kurulumda [[calisma-cekirdegi]] içine kural olarak",
        "yazıldı; yeniden yazma. Her adımı kullanıcıya kısaca bildir.",
        "",
        "## İlgili",
        "",
        "- [[kimlik-cekirdegi]] — bu tercihlerin özetlendiği kimlik çapası.",
        "- [[calisma-cekirdegi]] — tercihlerin her oturumda yüklenen kurala dönüştüğü yer.",
        "",
    ]
    return "\n".join(satirlar)


def sablon_dosyalari() -> list[Path]:
    dosyalar = []
    for yol in sorted(SABLON.rglob("*")):
        goreli = yol.relative_to(SABLON)
        if "__pycache__" in goreli.parts:
            continue
        if yol.is_file() and not yol.is_symlink():
            dosyalar.append(goreli)
    return dosyalar


def doldur(metin: str, degerler: dict[str, str]) -> str:
    def degistir(m: re.Match) -> str:
        return degerler.get(m.group(1), m.group(0))
    return YER_TUTUCU.sub(degistir, metin)


MEKANIK = (".beyin/hooks", ".beyin/scripts", ".beyin/config", ".beyin/arama", ".agents/skills")


def baglayici(hedef: Path, ad: str) -> tuple[bool, str]:
    sonuc = subprocess.run([sys.executable, str(hedef / f".beyin/scripts/{ad}_kur.py")], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"})
    return sonuc.returncode == 0, sonuc.stdout.strip() or sonuc.stderr.strip()


def bagli_araclar(hedef: Path) -> list[str]:
    """Güncellemede yalnız kullanıcının kurduğu araçlar yenilenir."""
    araclar = []
    for ad, dosya, iz in (("claude", ".claude/settings.json", "claude_hooks.py"),
                          ("antigravity", ".agents/hooks.json", "antigravity_hooks.py")):
        yol = hedef / dosya
        if yol.is_file() and iz in yol.read_text(encoding="utf-8", errors="replace"):
            araclar.append(ad)
    return araclar


def guncelle(hedef: Path, kuru: bool, araclar: list[str]) -> int:
    """Mekanik katmanın üzerine yazar (.state hariç); hafıza ve notlara dokunmaz."""
    if not (hedef / ".beyin").is_dir():
        sys.exit("HATA: hedefte .beyin yok; önce normal kurulum yap.")
    adet = 0
    for goreli in sablon_dosyalari():
        if not goreli.as_posix().startswith(MEKANIK) or ".state" in goreli.parts:
            continue
        kaynak, hedef_yol = SABLON / goreli, hedef / goreli
        if hedef_yol.is_file() and hedef_yol.read_bytes() == kaynak.read_bytes():
            continue
        adet += 1
        print(f"{'YENİLE' if hedef_yol.exists() else 'EKLE  '} {goreli.as_posix()}")
        if not kuru:
            hedef_yol.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(kaynak, hedef_yol)
    if not kuru:
        shutil.copy2(SABLON / ".beyin-version", hedef / ".beyin-version")
        if "claude" in araclar and not (hedef / "CLAUDE.md").exists():
            shutil.copy2(SABLON / "CLAUDE.md", hedef / "CLAUDE.md")
        for ad in araclar or bagli_araclar(hedef) or ["antigravity"]:
            tamam, metin = baglayici(hedef, ad)
            print(metin)
            if not tamam:
                return 1
    print(f"{adet} dosya {'yenilenecek' if kuru else 'yenilendi'}.")
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # Windows konsolu cp1254
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hedef", type=Path, required=True)
    ap.add_argument("--degerler", type=Path, help="elle doldurulmuş değerler (profildekileri ezer)")
    ap.add_argument("--profil", type=Path, help="araclar/profil-anketi.html çıktısı")
    ap.add_argument("--kuru", action="store_true", help="yalnız planı göster")
    ap.add_argument("--claude", action="store_true", help="Claude Code'a bağla")
    ap.add_argument("--antigravity", action="store_true", help="Antigravity'ye bağla (araç seçilmezse varsayılan)")
    ap.add_argument("--guncelle", action="store_true",
                    help="yalnız mekanik katmanı (hook, script, skill) yeniler; notlara ve hafızaya dokunmaz")
    args = ap.parse_args()

    hedef = args.hedef.expanduser().resolve()
    araclar = [ad for ad in ("claude", "antigravity") if getattr(args, ad)]
    if args.guncelle:
        return guncelle(hedef, args.kuru, araclar)
    if not (args.degerler or args.profil):
        ap.error("--degerler ya da --profil gerekli")
    profil = json.loads(args.profil.read_text(encoding="utf-8-sig")) if args.profil else {}
    degerler = degerleri_oku(args.degerler, profil, hedef)
    if not args.kuru:
        hedef.mkdir(parents=True, exist_ok=True)

    rapor: list[str] = []
    atlanan: list[str] = []
    for goreli in sablon_dosyalari():
        kaynak, hedef_yol = SABLON / goreli, hedef / goreli
        if hedef_yol.exists() or hedef_yol.is_symlink():
            atlanan.append(goreli.as_posix())
            continue
        rapor.append(f"YAZ   {goreli.as_posix()}")
        if args.kuru:
            continue
        hedef_yol.parent.mkdir(parents=True, exist_ok=True)
        if kaynak.suffix in METIN_UZANTILARI:
            hedef_yol.write_text(doldur(kaynak.read_text(encoding="utf-8"), degerler), encoding="utf-8")
            shutil.copymode(kaynak, hedef_yol)
        else:
            shutil.copy2(kaynak, hedef_yol)

    profil_yolu = hedef / "850-hafiza/kullanici-profili.md"
    if profil_yolu.exists():
        atlanan.append("850-hafiza/kullanici-profili.md")
    else:
        rapor.append("YAZ   850-hafiza/kullanici-profili.md" + ("" if args.profil else " (boş)"))
        if not args.kuru:
            profil_yolu.parent.mkdir(parents=True, exist_ok=True)
            profil_yolu.write_text(profil_notu(profil, degerler), encoding="utf-8")

    if degerler["TERCIH_KURALLARI"]:
        cekirdek = "850-hafiza/calisma-cekirdegi.md"
        if cekirdek in atlanan:
            rapor.append(f"ELLE  {cekirdek} zaten vardı; şu tercihleri `## Kurallar` bölümüne ekle:\n" + degerler["TERCIH_KURALLARI"])
        else:
            rapor.append(f"KURAL {cekirdek} (anketteki tercihler)")
    if _kaydetme(profil):
        sinir = hedef / ".beyin/config/kaydetme.txt"
        rapor.append("YAZ   .beyin/config/kaydetme.txt (oturum özetine girmeyecek konular)")
        if not args.kuru and not sinir.exists():
            sinir.parent.mkdir(parents=True, exist_ok=True)
            sinir.write_text(_kaydetme(profil) + "\n", encoding="utf-8")

    for ad in araclar or ["antigravity"]:
        dosya = ".claude/settings.json" if ad == "claude" else ".agents/hooks.json"
        rapor.append(f"HOOK  {dosya} (beyin girdisi eklenir, diğerleri korunur)")
        if args.kuru:
            continue
        tamam, metin = baglayici(hedef, ad)
        rapor.append("      " + metin.replace("\n", "\n      "))
        if not tamam:
            print("\n".join(rapor))
            return 1

    print("\n".join(rapor))
    if atlanan:
        print(f"\nATLANAN ({len(atlanan)}; hedefte zaten var, dokunulmadı):")
        print("\n".join(f"  {a}" for a in atlanan))
    if not args.kuru:
        kalan = []
        for goreli in sablon_dosyalari():
            yol = hedef / goreli
            if goreli.as_posix() in atlanan or yol.suffix not in METIN_UZANTILARI:
                continue
            if YER_TUTUCU.search(yol.read_text(encoding="utf-8", errors="ignore")):
                kalan.append(goreli.as_posix())
        print("\nYER TUTUCU KONTROLÜ: " + ("temiz" if not kalan else "KALDI → " + ", ".join(kalan)))
        return 1 if kalan else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
