#!/usr/bin/env python3
"""Beyin hook'larını Antigravity'ye bağlar (<vault>/.agents/hooks.json).

Antigravity hook dosyasını çalışma klasöründen okur; global ayar gerekmez. Komutlar mutlak
yol taşır (vault taşınırsa bu script'i yeniden çalıştır). Yalnız bu script'in yazdığı
"beyin" girdisi değişir; dosyadaki diğer hook'lar korunur.

Kullanım (vault kökünde):
  python .beyin/scripts/antigravity_kur.py            # yaz
  python .beyin/scripts/antigravity_kur.py --kuru     # yazmadan göster
  python .beyin/scripts/antigravity_kur.py --kaldir   # yalnız beyin girdisini sil
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shlex
import sys
import tempfile

VAULT = Path(__file__).resolve().parents[2]
ANAHTAR = "beyin"
OLAYLAR = (("SessionStart", "session-start", 15), ("PreInvocation", "pre-invocation", 15),
           ("PostToolUse", "post-tool-use", 10), ("Stop", "stop", 5))


def alinti(deger: str) -> str:
    """Boşluk ya da özel karakter yoksa çıplak bırak (cmd ve PowerShell'in ikisinde de çalışır)."""
    if re.fullmatch(r"[A-Za-z0-9_:\\/.\-]+", deger):
        return deger
    if os.name == "nt":
        return '"' + deger.replace('"', '\\"') + '"'
    return shlex.quote(deger)


def komut(eylem: str) -> str:
    adaptor = VAULT / ".beyin" / "scripts" / "antigravity_hooks.py"
    return " ".join(alinti(str(p)) for p in (Path(sys.executable), adaptor)) + " " + eylem


def olustur(dosya: Path, kaldir: bool) -> dict:
    try:
        mevcut = json.loads(dosya.read_text(encoding="utf-8"))
    except FileNotFoundError:
        mevcut = {}
    if not isinstance(mevcut, dict):
        raise SystemExit(f"{dosya} bir JSON nesnesi değil; elle düzelt, sonra yeniden çalıştır.")
    if kaldir:
        mevcut.pop(ANAHTAR, None)
    else:
        mevcut[ANAHTAR] = {olay: [{"type": "command", "command": komut(eylem), "timeout": sure}]
                           for olay, eylem, sure in OLAYLAR}
        if (VAULT / ".beyin" / "hooks" / "komut_bekcisi.py").is_file():
            mevcut[ANAHTAR]["PreToolUse"] = [{"matcher": "run_command", "hooks": [
                {"type": "command", "command": komut("pre-tool-use"), "timeout": 10}]}]
    return mevcut


def yaz(dosya: Path, veri: dict) -> None:
    dosya.parent.mkdir(parents=True, exist_ok=True)
    fd, gecici = tempfile.mkstemp(dir=dosya.parent, prefix=".hooks.", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(veri, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        os.replace(gecici, dosya)
    finally:
        try:
            os.unlink(gecici)
        except FileNotFoundError:
            pass


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kuru", action="store_true", help="yazmadan göster")
    ap.add_argument("--kaldir", action="store_true", help="yalnız beyin girdisini sil")
    args = ap.parse_args()
    dosya = VAULT / ".agents" / "hooks.json"
    veri = olustur(dosya, args.kaldir)
    if args.kuru:
        print(json.dumps(veri, indent=2, ensure_ascii=False))
        return 0
    yaz(dosya, veri)
    print(f"{'Beyin girdisi silindi' if args.kaldir else 'Yazıldı'}: {dosya}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
