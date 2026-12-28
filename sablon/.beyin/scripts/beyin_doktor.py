#!/usr/bin/env python3
"""Beynin sağlık kontrolü: vault notlarına yazmaz, işletim sisteminden bağımsız (Windows dahil).

Kullanım (vault kökünde): python .beyin/scripts/beyin_doktor.py
Her satır: durum (OK / UYARI / HATA), kontrol, bulgu. Çıkış kodu: HATA varsa 1.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

VAULT = Path(__file__).resolve().parents[2]
STATE = VAULT / ".beyin" / "scripts" / ".state"
SATIRLAR: list[tuple[str, str, str]] = []


def kayit(durum: str, kontrol: str, bulgu: str) -> None:
    SATIRLAR.append((durum, kontrol, bulgu))


def saat_once(yol: Path) -> float:
    return (time.time() - yol.stat().st_mtime) / 3600


def json_oku(yol: Path):
    try:
        return json.loads(yol.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def dosyalar() -> None:
    gerekli = [".beyin/hooks/session_start.py", ".beyin/hooks/prompt_counter.py",
               ".beyin/hooks/baglam-bekcisi.py", ".beyin/hooks/hata-yakalayici.py",
               ".beyin/scripts/antigravity_hooks.py", ".beyin/scripts/flush.py",
               ".beyin/scripts/compile.py", "AGENTS.md"]
    eksik = [g for g in gerekli if not (VAULT / g).is_file()]
    kayit("HATA" if eksik else "OK", "Dosyalar", ("eksik: " + ", ".join(eksik)) if eksik else "hepsi yerinde")


def claude_ayari() -> str:
    """Claude Code bağlıysa ayar metni, değilse boş."""
    try:
        metin = (VAULT / ".claude" / "settings.json").read_text(encoding="utf-8")
    except OSError:
        return ""
    return metin.replace("\\\\", "\\") if "claude_hooks.py" in metin else ""


def hook_kaydi() -> None:
    claude = claude_ayari()
    if claude:
        tamam = str(VAULT / ".beyin") in claude and all(
            o in claude for o in ("acilis-hafiza", "acilis-kurallar", "istem", "komut", "arac-hatasi", "sikistirma", "kapanis"))
        kayit("OK" if tamam else "HATA", "Claude Code hook kaydı", "7 olay bağlı, yol bu vault'u gösteriyor" if tamam
              else "eksik ya da vault taşınmış → python .beyin/scripts/claude_kur.py")
        if not (VAULT / ".agents" / "hooks.json").is_file():
            return
    veri = json_oku(VAULT / ".agents" / "hooks.json")
    girdi = veri.get("beyin") if isinstance(veri, dict) else None
    if not girdi:
        kayit("HATA", "Hook kaydı", ".agents/hooks.json içinde 'beyin' yok → python .beyin/scripts/antigravity_kur.py")
        return
    eksik = [o for o in ("SessionStart", "PreInvocation", "PostToolUse", "Stop") if o not in girdi]
    komutlar = json.dumps(girdi, ensure_ascii=False).replace("\\\\", "\\")
    tasinmis = str(VAULT / ".beyin") not in komutlar
    if eksik or tasinmis:
        kayit("HATA", "Hook kaydı", ("olay eksik: " + ", ".join(eksik)) if eksik
              else "yol başka bir klasörü gösteriyor (vault taşınmış) → antigravity_kur.py'yi yeniden çalıştır")
    else:
        kayit("OK", "Hook kaydı", "4 olay bağlı, yol bu vault'u gösteriyor")


def canli_deneme() -> None:
    """Adaptörü gerçek bir SessionStart girdisiyle çalıştırır."""
    claude = bool(claude_ayari())
    adaptor = VAULT / ".beyin" / "scripts" / ("claude_hooks.py" if claude else "antigravity_hooks.py")
    if not adaptor.is_file():
        return
    ortam = {**os.environ, "PYTHONUTF8": "1", "BEYIN_DENEME": "1"}
    ortam.pop("BEYIN_INVOKED_BY", None)
    try:
        sonuc = subprocess.run([sys.executable, str(adaptor), "acilis-hafiza" if claude else "session-start"], cwd=VAULT, env=ortam,
                               input=json.dumps({"conversationId" if not claude else "session_id": f"doktor-{int(time.time())}"}),
                               text=True, encoding="utf-8", capture_output=True, timeout=20, check=False)
        cikti = json.loads(sonuc.stdout)
        baglam = cikti["hookSpecificOutput"]["additionalContext"] if claude else cikti["injectSteps"][0]["systemMessage"]["systemMessage"]
        kayit("OK", "Canlı deneme", f"SessionStart {len(baglam)} karakter bağlam üretti")
    except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.TimeoutExpired):
        kayit("HATA", "Canlı deneme", "SessionStart bağlam üretmedi (hafıza dosyaları ya da Python yolu bozuk)")


def ortam() -> None:
    surum = sys.version_info
    kayit("OK" if surum >= (3, 10) else "HATA", "Python", f"{surum.major}.{surum.minor}.{surum.micro}"
          + ("" if surum >= (3, 10) else " (3.10+ gerekli)"))
    ad, aciklama = ("claude", "claude (Claude Code)") if claude_ayari() else ("agy", "agy (Antigravity CLI)")
    cli = shutil.which(ad)
    kayit("OK" if cli else "UYARI", aciklama,
          cli or "PATH'te yok: oturum özetleyici ve derleyici çalışmaz")


def gunluk_log() -> None:
    kayitlar = sorted((VAULT / "800-gunluk-oturum-kayitlari").glob("*.md"), key=lambda p: p.stat().st_mtime)
    if not kayitlar:
        kayit("UYARI", "Günlük log", "henüz log yok (yeni vault için normal)")
        return
    saat = saat_once(kayitlar[-1])
    kayit("OK" if saat < 48 else "UYARI" if saat < 96 else "HATA", "Günlük log", f"{kayitlar[-1].name}, {saat:.0f} saat önce")


def derleme() -> None:
    if (VAULT / ".beyin" / "derleme-kapali").is_file():
        kayit("OK", "Derleme", "bilerek kapalı (.beyin/derleme-kapali)")
        return
    veri = json_oku(STATE / "compile-state.json")
    if not isinstance(veri, dict):
        kayit("UYARI", "Derleme", "henüz hiç derleme çalışmadı (akşam 18:00 sonrası ilk oturumda başlar)")
        return
    durum = str(veri.get("last_status", "yok"))
    kayit("HATA" if durum.startswith("fail") else "OK", "Derleme", f"last_run {veri.get('last_run', 'yok')}, last_status {durum}")


def saglik() -> None:
    uyari = STATE / "saglik-uyari.txt"
    if uyari.is_file():
        kayit("HATA", "Yedek uyarısı", uyari.read_text(encoding="utf-8").strip()[:200])
    elif (STATE / "health.json").is_file() and saat_once(STATE / "health.json") < 48:
        kayit("UYARI", "Sağlık kaydı", "son 48 saatte hata kaydı var → .beyin/scripts/.state/health.json")
    else:
        kayit("OK", "Sağlık kaydı", "temiz")


def git_ve_surum() -> None:
    sonuc = subprocess.run(["git", "status", "--porcelain"], cwd=VAULT, text=True, encoding="utf-8",
                           errors="replace", capture_output=True, check=False) if shutil.which("git") else None
    if sonuc is None or sonuc.returncode != 0:
        kayit("UYARI", "Git", "depo yok ya da git kurulu değil: hafızanın geri alınabilir geçmişi yok")
    else:
        adet = len(sonuc.stdout.splitlines())
        kayit("OK" if adet < 50 else "UYARI", "Git", f"{adet} kaydedilmemiş dosya")
    surum = VAULT / ".beyin-version"
    kayit("OK" if surum.is_file() else "UYARI", "Sürüm", surum.read_text(encoding="utf-8").strip() if surum.is_file() else "dosya yok")


def sirlar() -> None:
    bulunan = [p for desen in ("*.yedek", "*.yedek-*", "*.bak", "*.orig") for p in VAULT.rglob(desen)
               if ".git" not in p.parts][:5]
    kayit("HATA" if bulunan else "OK", "Sır artığı", ("yedek dosyası var: " + ", ".join(str(p.relative_to(VAULT)) for p in bulunan)) if bulunan else "temiz")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    for kontrol in (dosyalar, hook_kaydi, canli_deneme, ortam, gunluk_log, derleme, saglik, git_ve_surum, sirlar):
        kontrol()
    for durum, ad, bulgu in SATIRLAR:
        print(f"{durum:<6} {ad:<22} {bulgu}")
    return 1 if any(d == "HATA" for d, _, _ in SATIRLAR) else 0


if __name__ == "__main__":
    raise SystemExit(main())
