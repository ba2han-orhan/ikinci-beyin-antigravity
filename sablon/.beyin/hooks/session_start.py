#!/usr/bin/env python3
"""Oturum başında ilişkisel hafızayı, kuralları ve bilgi indeksini bağlama koyar.

Windows'ta bash yok; bu dosya hook'un tek uygulamasıdır. Çıktı:
{"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": "..."}}
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

sys.dont_write_bytecode = True

PROJECT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
SCRIPTS = PROJECT / ".beyin" / "scripts"
STATE = SCRIPTS / ".state"
MEMORY = PROJECT / "850-hafiza"
sys.path.insert(0, str(SCRIPTS))

BUDGET = 23000
CLOSING = (
    "[Hafıza] Süreklilik senin sorumluluğun. Bu kullanıcı için kim olduğunu anlamak üzere "
    "850-hafiza/kimlik-cekirdegi.md dosyasını oku.\nHafıza protokolü zorunludur."
)


def read_lines(path: Path) -> list[str]:
    try:
        return path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []


def cap(value: str, limit: int, label: str) -> str:
    if len(value) <= limit:
        return value
    note = f"[not: {label} {limit:,} karakterde kırpıldı, beyin-doktor çalıştır]".replace(",", ".")
    return value[: max(limit - len(note) - 1, 0)] + "\n" + note


def rules_block() -> str:
    path = MEMORY / "davranis-kurallari.md"
    if (MEMORY / "calisma-cekirdegi.md").is_file():
        path = MEMORY / "calisma-cekirdegi.md"
    out, active = [], False
    for line in read_lines(path):
        if line.startswith("## Nasıl büyür"):
            break
        if line.startswith("## Kurallar"):
            active = True
        if active:
            out.append(line)
    text = "\n".join(out).rstrip("\n")
    try:  # [geçerli: ...], [önem: ...] etiketleri; süzgeç yoksa ya da bozulursa kurallar aynen gelir
        from datetime import date
        import acilis_suzgeci
        return acilis_suzgeci.suz(text, date.today(), 9900)[0].rstrip("\n")
    except Exception:
        return text


def last_session() -> str:
    """Yalnız en yeni oturum tam; sonraki beşi başlıkla."""
    body, titles, count = [], [], 0
    for line in read_lines(MEMORY / "son-oturum-ozetleri.md"):
        if line.startswith("## Previous"):
            break
        if line.startswith("## Session:"):
            count += 1
            if count > 1:
                if count <= 6:
                    titles.append("- " + line[12:])
                continue
        if count == 1:
            body.append(line)
    text = "\n".join(body)
    if titles:
        text += "\nÖnceki oturumlar (tamamı 850-hafiza/son-oturum-ozetleri.md):\n" + "\n".join(titles)
    return "\n".join(text.split("\n")[:60])


def threads(payload_text: str) -> tuple[str, int, int, str]:
    source = MEMORY / "aktif-konu-takibi.md"
    selector = SCRIPTS / "select_threads.py"
    if not source.is_file():
        return "", 0, 0, "priority"
    if selector.is_file():
        try:
            result = subprocess.run(
                [sys.executable, str(selector), "--source", str(source), "--cwd", os.getcwd(),
                 "--payload", "--format", "hook"],
                input=payload_text, text=True, encoding="utf-8", errors="replace",
                capture_output=True, timeout=10, check=False,
            )
            if result.returncode == 0:
                head, _, rest = result.stdout.partition("\n")
                total, omitted, mode = head.split()[:3]
                return rest, int(total), int(omitted), mode
        except (OSError, ValueError, subprocess.TimeoutExpired):
            pass
    total = sum(1 for line in "\n".join(read_lines(source)).split("## Closed")[0].splitlines()
                if line.startswith("### "))
    return "Aktif konu seçicisi çalışmadı. [[aktif-konu-takibi|Konuları kaynaktan oku]].", total, total, "unavailable"


def journal() -> str:
    best, text, count, active = "", "", 0, False
    for line in read_lines(MEMORY / "gunluk-gozlemleri.md"):
        if line.startswith("## "):
            active = False
            parts = line.split()
            if len(parts) > 1 and re.fullmatch(r"\d\d\.\d\d\.\d{4}", parts[1]):
                d, m, y = parts[1].split(".")
                stamp = y + m + d
                if stamp > best:
                    best, text, count, active = stamp, line, 1, True
            continue
        if active and count < 10:
            text += "\n" + line
            count += 1
    return text


def index_pointer() -> str:
    path = PROJECT / "550-derlenmis-bilgi-tabani" / "bilgi-tabani-indeksi.md"
    if not path.is_file():
        return ""
    count = sum(1 for line in read_lines(path) if line.startswith("| [["))
    return (f"{count} makale. Görevle ilgili bilgiyi 550-derlenmis-bilgi-tabani/bilgi-tabani-indeksi.md "
            "içinde ara; yalnız eşleşen concepts/ notlarını oku.")


def daily_pointer() -> str:
    logs = PROJECT / "800-gunluk-oturum-kayitlari"
    today = time.strftime("%d.%m.%Y")
    yesterday = time.strftime("%d.%m.%Y", time.localtime(time.time() - 86400))
    for name in (today, yesterday):
        path = logs / f"{name}.md"
        if path.is_file():
            sessions = [ln for ln in read_lines(path) if ln.startswith("### Oturum")]
            last = f", sonuncusu {sessions[-1][4:]}" if sessions else ""
            return f"800-gunluk-oturum-kayitlari/{name}.md: {len(sessions)} oturum kaydı{last}. Gerekirse oku."
    return ""


def first_line(path: Path) -> str:
    lines = read_lines(path)
    return lines[0][:400] if lines else ""


def reflection() -> str:
    notes = []
    for path in sorted(STATE.glob("needs_reflection*")):
        if not path.is_file():
            continue
        detail = first_line(path)
        if detail:
            notes.append(f"⚠️ Önceki oturum hafıza güncellemeden bitti: {detail}. "
                         "Anlamlı bir şey olduysa 850-hafiza dosyalarını güncelle.")
        try:
            path.unlink()
        except OSError:
            pass
    return "\n".join(notes)


def clean_old_state() -> None:
    cutoff = time.time() - 7 * 86400
    for pattern in ("session_start_time.*", "prompt_count.*", "needs_reflection.*", "hookin-*.json"):
        for path in STATE.glob(pattern):
            try:
                if path.is_file() and path.stat().st_mtime < cutoff:
                    path.unlink()
            except OSError:
                pass


def build(parts: dict[str, str], truncated: bool) -> str:
    blocks = []
    if parts["health"]:
        blocks.append(f"[Sağlık] ⚠️ {parts['health']} kullanıcıya ilk yanıtta söyle.")
    if parts["reflection"]:
        blocks.append(parts["reflection"])
    for key, title in (("last", "Hafıza: Son Oturum"), ("threads", "Hafıza: Aktif Konular"),
                       ("rules", "Hafıza: Kurallar"), ("journal", "Hafıza: Son Journal"),
                       ("index", "Bilgi Tabanı: İndeks"), ("daily", "Bugünün Logu"),
                       ("errors", "Hata Defteri")):
        if parts[key]:
            blocks.append(f"[{title}]\n{parts[key]}")
    if truncated:
        blocks.append("[not: indeks kırpıldı, beyin-doktor çalıştır]")
    blocks.append(CLOSING)
    return "\n\n".join(blocks)


def main() -> int:
    if os.environ.get("BEYIN_INVOKED_BY"):
        return 0
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    payload_text = sys.stdin.read()
    STATE.mkdir(parents=True, exist_ok=True)
    clean_old_state()
    try:
        session_id = json.loads(payload_text).get("session_id")
    except (ValueError, AttributeError):
        session_id = None
    if isinstance(session_id, str) and session_id:
        key = hashlib.sha256(session_id.encode("utf-8")).hexdigest()
        for name, value in (("session_start_time", str(int(time.time()))), ("prompt_count", "0")):
            target = STATE / f"{name}.{key}"
            if not target.exists():
                target.write_text(value + "\n", encoding="utf-8")

    thread_text, _, _, _ = threads(payload_text)
    parts = {
        "health": first_line(STATE / "saglik-uyari.txt"),
        "reflection": cap(reflection(), 1000, "hafıza uyarıları"),
        "last": cap(last_session(), 4500, "son oturum"),
        "threads": cap(thread_text, 2000, "aktif konular"),
        "rules": cap(rules_block(), 10000, "kurallar"),
        "journal": cap(journal(), 1500, "son Journal"),
        "index": index_pointer(),
        "daily": daily_pointer(),
        "errors": first_line(STATE / "hata-defteri-ozet.txt"),
    }
    truncated = False
    context = build(parts, truncated)
    if len(context) > BUDGET:
        truncated = True
        for key in ("index", "daily", "journal", "reflection"):
            over = len(context) - BUDGET
            if over <= 0:
                break
            value = parts[key]
            parts[key] = "" if over >= len(value) else value[: len(value) - over]
            context = build(parts, truncated)
    if len(context) > BUDGET:
        context = (f"Beyin uyarısı: Oturum başlangıç bağlamı {BUDGET} karakter sınırına sığmadı. "
                   "Bölüm limitlerini kontrol etmek için beyin-doktor çalıştır.")

    sys.stdout.buffer.write((json.dumps(
        {"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": context}},
        ensure_ascii=False) + "\n").encode("utf-8"))
    sys.stdout.flush()

    # Akşam derlemesi SessionEnd'e bağlı olmasın: 18:00'den önce biten günün logu derlenmeden
    # kalır. Bağlam yazıldıktan sonra, kopuk süreçte yakalama turu başlat; ne gerektiğine
    # flush.py karar verir, gerekmiyorsa çağrı ucuzdur.
    if os.environ.get("BEYIN_DENEME"):  # beyin_doktor.py canlı denemesi derleme başlatmasın
        return 0
    try:
        import _portalock
        subprocess.Popen(
            [sys.executable, str(SCRIPTS / "flush.py"), "--maybe-compile"],
            cwd=PROJECT, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, close_fds=True, **_portalock.detached_kwargs(),
        )
    except OSError:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
