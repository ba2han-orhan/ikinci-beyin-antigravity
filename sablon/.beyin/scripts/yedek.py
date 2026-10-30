#!/usr/bin/env python3
"""Vault'u git ile yedekler: değişiklik varsa commit, remote varsa push.

Elle ya da zamanlayıcıdan çalışır (Windows: Görev Zamanlayıcı, bkz. KURULUM.md). Hata olursa
.beyin/scripts/.state/saglik-uyari.txt yazar; session_start bunu ilk yanıtta gösterir.
"""

from __future__ import annotations

import os
from pathlib import Path
import re
import subprocess
import sys
import time

VAULT = Path(__file__).resolve().parents[2]
UYARI = VAULT / ".beyin" / "scripts" / ".state" / "saglik-uyari.txt"
SIR = re.compile(r"settings\.local\.json|\.yedek|\.bak$|(^|/)\.env$")


def git(*args: str, **kw) -> subprocess.CompletedProcess:
    env = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
    return subprocess.run(["git", *args], cwd=VAULT, text=True, encoding="utf-8",
                          errors="replace", capture_output=True, env=env, check=False, **kw)


def dur(mesaj: str) -> int:
    UYARI.parent.mkdir(parents=True, exist_ok=True)
    UYARI.write_text(mesaj + "\n", encoding="utf-8")
    return 1


def main() -> int:
    if git("rev-parse", "--is-inside-work-tree").returncode != 0:
        return dur("Yedek: vault bir git deposu değil.")
    git("add", "-A")
    sahnelenen = git("diff", "--cached", "--name-only").stdout.splitlines()
    if any(SIR.search(ad) for ad in sahnelenen):
        git("reset", "-q")
        return dur("Yedek durdu: sır taşıyabilecek dosya sahnelendi, .gitignore'u kontrol et.")
    if sahnelenen:
        ad = git("config", "user.name").stdout.strip() or "beyin"
        eposta = git("config", "user.email").stdout.strip() or "beyin@localhost"
        zaman = time.strftime("%d.%m.%Y %H:%M")
        sonuc = git("-c", f"user.name={ad}", "-c", f"user.email={eposta}", "commit", "-q", "-m",
                    f"Otomatik yedek: {zaman} — {len(sahnelenen)} dosya")
        if sonuc.returncode != 0:
            return dur("Yedek: commit başarısız.")
    if git("remote").stdout.strip():
        if git("push", "-q").returncode != 0:
            return dur(f"Yedek: push başarısız ({time.strftime('%d.%m.%Y %H:%M')}). "
                       "Ağ ya da kimlik bilgisini kontrol et.")
    try:
        UYARI.unlink()
    except FileNotFoundError:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
