#!/usr/bin/env python3
"""Beyin hook'larını Claude Code'a bağlar (<vault>/.claude/settings.json).

Hook'lar `args` biçimindedir: araya kabuk girmez, Git Bash ya da PowerShell fark etmez, boşluklu yol sorun olmaz.
Yollar mutlaktır; vault taşınırsa yeniden çalıştır. Dosyadaki diğer ayar ve hook'lar korunur, ilk değişiklikte
`settings.json.kurulum-oncesi` yedeği alınır.

  python .beyin/scripts/claude_kur.py            # yaz
  python .beyin/scripts/claude_kur.py --kuru     # yazmadan göster
  python .beyin/scripts/claude_kur.py --kaldir   # yalnız beyin girdilerini sil
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import shutil
import sys

VAULT = Path(__file__).resolve().parents[2]
ADAPTOR = "claude_hooks.py"
OLAYLAR = (("SessionStart", None, "acilis-hafiza", 20), ("SessionStart", None, "acilis-kurallar", 10),
           ("UserPromptSubmit", None, "istem", 20), ("PreToolUse", "Bash|PowerShell", "komut", 10),
           ("PostToolUse", None, "arac", 10), ("PostToolUseFailure", None, "arac-hatasi", 10),
           ("PreCompact", None, "sikistirma", 10), ("SessionEnd", None, "kapanis", 10))


def bizim(kanca: object) -> bool:
    return isinstance(kanca, dict) and any(Path(str(a).replace("\\", "/")).name == ADAPTOR for a in kanca.get("args") or [])


def olustur(ayar: dict, kaldir: bool) -> dict:
    hooks = ayar.get("hooks") or {}
    for olay in list(hooks):
        gruplar = []
        for grup in hooks[olay]:
            kalan = [k for k in grup.get("hooks", []) if not bizim(k)]
            if kalan or not grup.get("hooks"):
                gruplar.append({**grup, "hooks": kalan})
        if gruplar:
            hooks[olay] = gruplar
        else:
            del hooks[olay]
    if not kaldir:
        for olay, eslesme, eylem, sure in OLAYLAR:
            grup = {"matcher": eslesme} if eslesme else {}
            grup["hooks"] = [{"type": "command", "command": sys.executable,
                              "args": [str(VAULT / ".beyin" / "scripts" / ADAPTOR), eylem], "timeout": sure}]
            hooks.setdefault(olay, []).append(grup)
        ayar.setdefault("autoMemoryEnabled", False)
    ayar["hooks"] = hooks
    return ayar


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kuru", action="store_true")
    ap.add_argument("--kaldir", action="store_true")
    args = ap.parse_args()
    dosya = VAULT / ".claude" / "settings.json"
    try:
        eski = dosya.read_text(encoding="utf-8-sig")
        ayar = json.loads(eski)
    except FileNotFoundError:
        eski, ayar = "", {}
    except ValueError:
        raise SystemExit(f"{dosya} geçerli JSON değil; elle düzelt, sonra yeniden çalıştır.")
    if not isinstance(ayar, dict):
        raise SystemExit(f"{dosya} bir JSON nesnesi değil.")
    yeni = json.dumps(olustur(ayar, args.kaldir), indent=2, ensure_ascii=False) + "\n"
    if args.kuru:
        print(yeni)
        return 0
    dosya.parent.mkdir(parents=True, exist_ok=True)
    yedek = dosya.with_name("settings.json.kurulum-oncesi")
    if eski and not yedek.exists():
        shutil.copy2(dosya, yedek)
    gecici = dosya.with_name(".settings.json.tmp")
    gecici.write_text(yeni, encoding="utf-8")
    os.replace(gecici, dosya)
    if not args.kaldir:  # Windows'ta sembolik bağlantı izin ister; skill'ler kopyalanır
        for skill in sorted((VAULT / ".agents" / "skills").glob("*/SKILL.md")):
            hedef = VAULT / ".claude" / "skills" / skill.parent.name
            hedef.mkdir(parents=True, exist_ok=True)
            shutil.copy2(skill, hedef / "SKILL.md")
    print(f"{'Beyin girdileri silindi' if args.kaldir else 'Yazıldı'}: {dosya}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
