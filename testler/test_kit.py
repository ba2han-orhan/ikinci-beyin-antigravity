"""Kitin uçtan uca denemesi: geçici vault, sahte `agy`. Kök dizinde: python -m unittest discover -s testler

Gerçek vault'a, gerçek agy'ye ve ağa dokunmaz. Sahte agy bir kabuk betiği olduğu için uçtan uca
sınıf Windows'ta atlanır; bekçi, maske ve arama testleri her yerde koşar.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

KOK = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
sys.path[:0] = [str(KOK / "sablon/.beyin/hooks"), str(KOK / "sablon/.beyin/scripts")]
import acilis_suzgeci
import komut_bekcisi
import maske

DEGERLER = {"VAULT_ADI": "Deneme", "ASISTAN_ADI": "Echo", "KULLANICI_ADI": "Ayşe", "KULLANICI_BAGLAM": "test",
            "ODAK_ALANLARI": "test", "TON": "direkt", "BUGUN": "01.01.2027"}
SAHTE_AGY = """#!{python}
import os, sys
istem = sys.argv[sys.argv.index("-p") + 1]
with open(os.environ["AGY_KAYIT"], "a", encoding="utf-8") as f:
    f.write(istem + "\\n=====\\n")
if "oturum parçasını" in istem:
    print("- Kararlar\\n  - parça notu")
else:
    print("## Bağlam\\nşifre: Kedi" + "2026!\\n## Önemli Konuşmalar\\n- a\\n## Alınan Kararlar\\n- b\\n"
          "## Öğrenilenler\\n- c\\n## Yapılacaklar\\n- d")
"""


SAHTE_CLAUDE = """import sys
sys.stdin.buffer.read()
sys.stdout.buffer.write(("## Bağlam\\nözet ğüşıöç, şifre: Kedi" + "2026!\\n## Önemli Konuşmalar\\n- a\\n## Alınan Kararlar\\n- b\\n"
    "## Öğrenilenler\\n- c\\n## Yapılacaklar\\n- d\\n").encode("utf-8"))
"""


def kur(hedef, *ek):
    return subprocess.run([sys.executable, str(KOK / "araclar/kur.py"), "--hedef", str(hedef), *ek],
                          capture_output=True, text=True, encoding="utf-8")


class Bekci(unittest.TestCase):
    def karar(self, komut):
        ortam = {"USERPROFILE": r"C:\Users\ayse", "TEMP": r"C:\Users\ayse\AppData\Local\Temp"}
        try:
            komut_bekcisi.Bekci(r"C:\Users\ayse\Projects\demo", vault=r"C:\Users\ayse\Vault", ortam=ortam).denetle(komut)
        except komut_bekcisi.Red as red:
            return str(red)

    def test_durdurur(self):
        for komut in (r"Remove-Item -Recurse -Force C:\Users\ayse\Documents", r"rm -rf C:\Users\ayse",
                      r"rd /s /q C:\Users\ayse\Desktop", r"Remove-Item -Recurse C:\Users\ayse\Vault\850-hafiza",
                      r"Remove-Item C:\Users\ayse\Vault\*", "rm -rf .git", "format D: /q", "diskpart /s x.txt",
                      "bcdedit /delete {current}", "git reset --hard HEAD~1", "git push --force origin main",
                      r'powershell -Command "Remove-Item -Recurse C:\Users\ayse\Desktop"',
                      r'cmd /c "rd /s /q C:\Users\ayse\Desktop"', 'powershell -NoProfile -c "git reset --hard"',
                      r"Get-ChildItem C:\Users\ayse\Vault\850-hafiza | Remove-Item -Force",
                      r'Remove-Item -Recurse "C:\Program Files"', "reg delete HKLM\\SOFTWARE\\X /f"):
            self.assertIsNotNone(self.karar(komut), komut)

    def test_gecirir(self):
        for komut in ("dir", "git status", "git push origin main", "rm -rf ./build", "bcdedit /enum",
                      r"Remove-Item -Force C:\Users\ayse\Downloads\eski.zip", r"Remove-Item -Recurse $env:TEMP\x",
                      'git commit -m "fix format D: bug"', 'Write-Output "git reset --hard"',
                      "Get-Process | Sort-Object CPU", r"Get-ChildItem .\build | Remove-Item -Recurse"):
            self.assertIsNone(self.karar(komut), komut)


class Parcalar(unittest.TestCase):
    def test_maske(self):
        metin, adet = maske.sir_maskele("şifre: Kedi" + "2026! ve API_KEY=" + "abcd1234efgh5678")
        self.assertEqual(adet, 2)
        self.assertNotIn("Kedi2026", metin)
        self.assertEqual(maske.sir_maskele("Parola: değiştirilecek.")[1], 0)

    def test_suzgec(self):
        from datetime import date
        metin = "## Kurallar\n- eski [geçerli: 01.01.2020]\n- normal\n- acil [önem: yüksek]\n"
        cikti = acilis_suzgeci.suz(metin, date(2027, 1, 1))[0]
        self.assertNotIn("- eski", cikti)
        self.assertLess(cikti.index("acil"), cikti.index("normal"))


@unittest.skipIf(os.name == "nt", "sahte agy kabuk betiği")
class UctanUca(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.addCleanup(self.gecici.cleanup)
        g = Path(self.gecici.name)
        self.vault, self.kayit = g / "Vault Deneme", g / "agy.txt"
        (g / "bin").mkdir()
        agy = g / "bin/agy"
        agy.write_text(SAHTE_AGY.replace("{python}", sys.executable), encoding="utf-8")
        agy.chmod(0o755)
        self.ortam = {**os.environ, "PATH": f"{g / 'bin'}{os.pathsep}{os.environ['PATH']}", "HOME": str(g),
                      "AGY_KAYIT": str(self.kayit), "BEYIN_DENEME": "1", "BEYIN_ANTIGRAVITY_DEBOUNCE_SECONDS": "0"}
        for ad in ("BEYIN_INVOKED_BY", "CLAUDE_PROJECT_DIR", "BEYIN_MODEL_RUNNER", "PYTHONUTF8"):
            self.ortam.pop(ad, None)
        degerler = g / "d.json"
        degerler.write_text(json.dumps(DEGERLER), encoding="utf-8")
        sonuc = kur(self.vault, "--degerler", str(degerler))
        self.assertEqual(sonuc.returncode, 0, sonuc.stdout + sonuc.stderr)

    def kos(self, *arg, girdi=None):
        return subprocess.run([sys.executable, *map(str, arg)], cwd=self.vault, env=self.ortam, capture_output=True,
                              input=json.dumps(girdi) if girdi is not None else None, text=True, encoding="utf-8")

    def kanca(self, eylem, girdi):
        return json.loads(self.kos(".beyin/scripts/antigravity_hooks.py", eylem, girdi=girdi).stdout)

    def oturum(self, tur, boy):
        yol = Path(self.gecici.name) / "t.jsonl"
        satirlar = []
        for i in range(tur):
            satirlar.append({"type": "USER_INPUT", "step_index": 2 * i, "content": f"soru{i} " + "x " * boy})
            satirlar.append({"type": "PLANNER_RESPONSE", "step_index": 2 * i + 1, "content": f"cevap{i} " + "y " * boy})
        yol.write_text("\n".join(json.dumps(s, ensure_ascii=False) for s in satirlar), encoding="utf-8")
        girdi = Path(self.gecici.name) / "stop.json"
        girdi.write_text(json.dumps({"conversationId": "k1", "fullyIdle": True, "transcriptPath": str(yol)}), encoding="utf-8")
        self.kos(".beyin/scripts/antigravity_hooks.py", "worker", "--hook-input", girdi)
        gunluk = list((self.vault / "800-gunluk-oturum-kayitlari").glob("*.md"))
        self.assertEqual(len(gunluk), 1)
        return gunluk[0].read_text(encoding="utf-8"), self.kayit.read_text(encoding="utf-8")

    def test_acilis_bekci_ve_arama(self):
        baglam = self.kanca("session-start", {"conversationId": "a"})["injectSteps"][0]["systemMessage"]["systemMessage"]
        self.assertIn("Echo", baglam)
        self.assertIn("[Hafıza: Kurallar]", baglam)
        red = self.kanca("pre-tool-use", {"toolCall": {"name": "run_command", "args": {"CommandLine": "git reset --hard"}}})
        self.assertEqual(red["decision"], "deny")
        izin = self.kanca("pre-tool-use", {"toolCall": {"name": "view_file", "args": {}}})
        self.assertEqual(izin, {"decision": "allow"})
        olaylar = json.loads((self.vault / ".agents/hooks.json").read_text(encoding="utf-8"))["beyin"]
        self.assertEqual(olaylar["PreToolUse"][0]["matcher"], "run_command")
        (self.vault / "500-kalici-bilgi/kedi.md").write_text("# Kedi\n\nTekirin maması mavi kapta duruyor.\n", encoding="utf-8")
        arama = self.kos(".beyin/scripts/memory_lookup.py", "tekir maması", "--format", "text")
        self.assertIn("500-kalici-bilgi/kedi.md:", arama.stdout)
        doktor = self.kos(".beyin/scripts/beyin_doktor.py").stdout
        self.assertNotIn("HATA", doktor, doktor)

    def test_uzun_oturumun_basi_kaybolmaz(self):
        gunluk, istemler = self.oturum(60, 400)
        self.assertIn("soru0 ", istemler)
        self.assertGreater(istemler.count("====="), 2)
        self.assertIn("parça notu", istemler.split("=====")[-2])
        self.assertIn("[SIR]", gunluk)
        self.assertNotIn("Kedi2026", gunluk)
        self.assertEqual(gunluk.count("### Oturum"), 1)

    def test_guncelleme_hafizaya_dokunmaz(self):
        kural = self.vault / "850-hafiza/davranis-kurallari.md"
        kural.write_text(kural.read_text(encoding="utf-8") + "\nBENIM KURALIM\n", encoding="utf-8")
        (self.vault / ".beyin/scripts/maske.py").unlink()
        (self.vault / ".beyin-version").write_text("1.0.0\n", encoding="utf-8")
        self.assertEqual(kur(self.vault, "--guncelle").returncode, 0)
        self.assertEqual((self.vault / ".beyin-version").read_text(encoding="utf-8").strip(),
                         (KOK / "sablon/.beyin-version").read_text(encoding="utf-8").strip())
        self.assertIn("BENIM KURALIM", kural.read_text(encoding="utf-8"))
        self.assertTrue((self.vault / ".beyin/scripts/maske.py").is_file())


class ClaudeCode(unittest.TestCase):
    """Windows dahil her sistemde koşar; sahte `claude` komutu özet çağrısının yerine geçer."""

    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.gecici.cleanup)
        g = Path(self.gecici.name).resolve()
        self.vault = g / "Vault Deneme ç"
        (self.vault / ".claude").mkdir(parents=True)
        (self.vault / ".claude/settings.json").write_text(json.dumps({"model": "opus", "hooks": {"Stop": [
            {"hooks": [{"type": "command", "command": "benim"}]}]}}), encoding="utf-8")
        (g / "bin").mkdir()
        sahte = g / "bin/sahte.py"
        sahte.write_text(SAHTE_CLAUDE, encoding="utf-8")
        if os.name == "nt":
            (g / "bin/claude.cmd").write_text(f'@"{sys.executable}" "{sahte}" %*\r\n', encoding="mbcs")
        else:
            (g / "bin/claude").write_text(f'#!/bin/sh\nexec "{sys.executable}" "{sahte}" "$@"\n', encoding="utf-8")
            (g / "bin/claude").chmod(0o755)
        self.ortam = {**os.environ, "PATH": f"{g / 'bin'}{os.pathsep}{os.environ['PATH']}", "BEYIN_DENEME": "1"}
        for ad in ("BEYIN_INVOKED_BY", "CLAUDE_PROJECT_DIR", "BEYIN_MODEL_RUNNER", "PYTHONUTF8", "PYTHONIOENCODING"):
            self.ortam.pop(ad, None)
        (g / "d.json").write_text(json.dumps(DEGERLER), encoding="utf-8")
        sonuc = kur(self.vault, "--degerler", str(g / "d.json"), "--claude")
        self.assertEqual(sonuc.returncode, 0, sonuc.stdout + sonuc.stderr)
        self.ayar = json.loads((self.vault / ".claude/settings.json").read_text(encoding="utf-8"))

    def olay(self, ad, girdi, sira=0):
        """Ayar dosyasındaki komutu Claude Code gibi, kabuk olmadan çalıştırır."""
        k = [h for grup in self.ayar["hooks"][ad] for h in grup["hooks"] if "args" in h][sira]
        s = subprocess.run([k["command"], *k["args"]], input=json.dumps(girdi, ensure_ascii=False).encode("utf-8"),
                           cwd=self.vault, env=self.ortam, capture_output=True, timeout=k["timeout"] + 20)
        self.assertEqual(s.returncode, 0, s.stderr)
        self.assertNotIn(b"Traceback", s.stderr)
        return json.loads(s.stdout.decode("utf-8"))["hookSpecificOutput"] if s.stdout.strip() else {}

    def test_kurulum_ayari_ve_skiller(self):
        self.assertEqual(self.ayar["model"], "opus")
        self.assertEqual(self.ayar["hooks"]["Stop"][0]["hooks"][0]["command"], "benim")
        self.assertTrue((self.vault / ".claude/skills/dobra/SKILL.md").is_file())
        self.assertIn("@AGENTS.md", (self.vault / "CLAUDE.md").read_text(encoding="utf-8"))
        self.assertFalse((self.vault / ".agents/hooks.json").exists())
        self.assertEqual(kur(self.vault, "--guncelle").returncode, 0)
        self.assertEqual(json.loads((self.vault / ".claude/settings.json").read_text(encoding="utf-8")), self.ayar)
        self.assertFalse((self.vault / ".agents/hooks.json").exists())
        subprocess.run([sys.executable, str(self.vault / ".beyin/scripts/claude_kur.py"), "--kaldir"], check=True, capture_output=True)
        self.assertNotIn("claude_hooks", (self.vault / ".claude/settings.json").read_text(encoding="utf-8"))

    def test_acilis_iki_parca_ve_sinir(self):
        cekirdek = self.vault / "850-hafiza/calisma-cekirdegi.md"
        cekirdek.write_text(cekirdek.read_text(encoding="utf-8").replace("## Kurallar", "## Kurallar\n" + "- ğüşı kural\n" * 900, 1), encoding="utf-8")
        girdi = {"session_id": "s", "cwd": str(self.vault), "hook_event_name": "SessionStart"}
        hafiza, kurallar = (self.olay("SessionStart", girdi, i)["additionalContext"] for i in (0, 1))
        self.assertIn("[Hafıza: Son Oturum]", hafiza)
        self.assertIn("Süreklilik senin sorumluluğun", hafiza)
        self.assertNotIn("ğüşı kural", hafiza)
        self.assertTrue(kurallar.startswith("[Hafıza: Kurallar]"))
        self.assertLess(max(len(hafiza), len(kurallar)), 10_000)

    def test_bekci_ve_not_yakalama(self):
        red = self.olay("PreToolUse", {"tool_name": "Bash", "cwd": str(self.vault), "tool_input": {"command": "git reset --hard HEAD~3"}})
        self.assertEqual(red["permissionDecision"], "deny")
        self.assertEqual(self.olay("PreToolUse", {"tool_name": "PowerShell", "cwd": str(self.vault), "tool_input": {"command": "git status"}}), {})
        self.assertIn("kaydedildi", self.olay("UserPromptSubmit", {
            "session_id": "s", "cwd": str(self.vault), "hook_event_name": "UserPromptSubmit", "prompt": "çiçek fikri 000"})["additionalContext"])
        self.assertIn("çiçek fikri", (self.vault / "000-gelen-kutusu/hizli-not-yakalama.md").read_text(encoding="utf-8"))

    def test_kapanis_ozeti(self):
        kayit = Path(self.gecici.name) / "t.jsonl"
        kayit.write_text("\n".join(json.dumps({"type": r, "message": {"role": r, "content": f"{r} ğış {i} " + "x " * 60}}, ensure_ascii=False)
                                   for i in range(6) for r in ("user", "assistant")), encoding="utf-8")
        self.olay("SessionEnd", {"session_id": "s1", "transcript_path": str(kayit), "cwd": str(self.vault),
                                 "hook_event_name": "SessionEnd", "reason": "other"})
        gunluk = self.vault / "800-gunluk-oturum-kayitlari"
        for _ in range(120):
            metin = "".join(p.read_text(encoding="utf-8") for p in gunluk.glob("*.md"))
            if "beyin-flush" in metin:
                break
            time.sleep(0.25)
        self.assertIn("özet ğüşıöç", metin)
        self.assertNotIn("Kedi2026", metin)

    def test_doktor(self):
        s = subprocess.run([sys.executable, str(self.vault / ".beyin/scripts/beyin_doktor.py")], cwd=self.vault, env=self.ortam,
                           capture_output=True, text=True, encoding="utf-8")
        self.assertIn("7 olay bağlı", s.stdout, s.stderr)
        self.assertIn("karakter bağlam üretti", s.stdout)


class WindowsSiniri(unittest.TestCase):
    def test_istem_komut_satirina_sigar(self):
        kod = (
            "import flush\nflush.PARCA_MAX_CHARS=10_000\n"
            "turlar=[('user','x'*9000),('assistant','y'*9000)]*20\n"
            "p,_=flush._parcalara_bol(turlar,10_000)\n"
            "m,_=flush._birlestir(['n'*1800]*(len(p)-1),p[-1],22_000)\n"
            "print(max(len(flush.build_flush_prompt(m)),max(len(flush.build_parca_notu_prompt(c)) for c in p)))")
        cikti = subprocess.run([sys.executable, "-c", kod], cwd=KOK / "sablon/.beyin/scripts", capture_output=True,
                               text=True, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
        self.assertLess(int(cikti.stdout), 31_000, cikti.stderr)


if __name__ == "__main__":
    unittest.main()
