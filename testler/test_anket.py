"""Anket sözleşmesi: sayfadaki her davranış seçeneği kurulumda açılışta yüklenen bir kurala dönüşür."""
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

KOK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True


def modul(yol, ad):
    sys.path.insert(0, str(yol.parent))
    tanim = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(tanim)
    sys.modules[ad] = m
    tanim.loader.exec_module(m)
    return m


KUR = modul(KOK / "araclar/kur.py", "kit_kur")
PROFIL = {
    "surum": 2,
    "degerler": {"KULLANICI_ADI": "Deniz", "ASISTAN_ADI": "Echo", "KULLANICI_BAGLAM": "Backend", "ODAK_ALANLARI": "Kod yazma",
                 "TON": "kuru ve iş odaklı", "BUGUN": "28.12.2026"},
    "profil": {"bildigi": "Go", "ogreniyor": "Kubernetes", "projeler": ["Ödeme — v2"], "uzunluk": "kısa ve öz",
               "itiraz": "nazikçe alternatif önersin", "sinir_eden": "övgüyle\nbaşlaması", "belirsizlik": "önce sorsun",
               "yardim": "önce ipucu versin",
               "yetkiler": {"duzenleme": "kendi", "silme": "sor", "paket": "sor", "push": "yapma", "disari": "sor"},
               "kaydetme": ["sağlık bilgilerim", "maaş"], "tarihler": [], "hedef_3_ay": "", "hatirlatma": ""}}


class Anket(unittest.TestCase):
    def kur(self, profil):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        yol = Path(gecici.name) / "profil.json"
        yol.write_text(json.dumps(profil, ensure_ascii=False), encoding="utf-8")
        vault = Path(gecici.name) / "Vault"
        sonuc = subprocess.run([sys.executable, str(KOK / "araclar/kur.py"), "--hedef", str(vault), "--profil", str(yol)],
                               capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(sonuc.returncode, 0, sonuc.stdout + sonuc.stderr)
        return vault

    def test_sayfadaki_her_secenegin_kurali_var(self):
        sayfa = (KOK / "araclar/profil-anketi.html").read_text(encoding="utf-8")
        for alan, cumleler in KUR.TERCIH_CUMLELERI.items():
            secenekler = set(re.findall(rf'data-onizle-alan="{alan}" data-onizle-deger="([^"]+)"', sayfa))
            self.assertEqual(secenekler, set(cumleler), alan)
        self.assertEqual(set(re.findall(r'data-tek="yetki_(\w+)"', sayfa)), set(KUR.YETKI_ADLARI))

    def test_tercihler_acilista_yuklenen_bolume_girer(self):
        vault = self.kur(PROFIL)
        cekirdek = (vault / "850-hafiza/calisma-cekirdegi.md").read_text(encoding="utf-8")
        kurallar = cekirdek.split("## Kurallar")[1].split("## Nasıl büyür")[0]
        for parca in ("önce sor", "önce ipucu ver", "bırakacakların: GitHub'a göndermek", "temelini anlatma: Go", "örnekle anlat: Kubernetes",
                      "övgüyle başlaması", "özete yazma: sağlık bilgilerim, maaş",
                      "kurulumdan önceki notları izinsiz değiştirme"):
            self.assertIn(parca, kurallar)
        self.assertLess(len(cekirdek), 9900)
        self.assertIn("GitHub'a göndermek: yapma", (vault / "850-hafiza/kullanici-profili.md").read_text(encoding="utf-8"))

    def test_kaydetme_listesi_ozet_istemine_girer(self):
        flush = modul(self.kur(PROFIL) / ".beyin/scripts/flush.py", "kit_flush")
        for istem in (flush.build_flush_prompt("veri"), flush.build_parca_notu_prompt("veri")):
            self.assertIn("sağlık bilgilerim, maaş", istem)

    def test_bos_ve_eski_profil(self):
        eski = {**PROFIL, "surum": 1, "profil": {"uc_sey": "sade kod", "saatler": ["sabah"], "uzunluk": "ayrıntılı"}}
        vault = self.kur(eski)
        self.assertIn("sade kod", (vault / "850-hafiza/kullanici-profili.md").read_text(encoding="utf-8"))
        vault = self.kur({**PROFIL, "profil": {}})
        self.assertFalse((vault / ".beyin/config/kaydetme.txt").exists())
        self.assertNotIn("Kurulumda seçilen", (vault / "850-hafiza/calisma-cekirdegi.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
