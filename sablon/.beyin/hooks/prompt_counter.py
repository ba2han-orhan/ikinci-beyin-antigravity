#!/usr/bin/env python3
"""Mesajları sayar, her 15. mesajda hafızayı hatırlatır, sondaki ` 000` notunu yakalar."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True

PROJECT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
SCRIPTS = PROJECT / ".beyin" / "scripts"
STATE = SCRIPTS / ".state"
sys.path.insert(0, str(SCRIPTS))


def capture(payload_text: str) -> str:
    """000 yakalama: boş dize = yakalanacak bir şey yok."""
    script = SCRIPTS / "capture-000.py"
    if not script.is_file():
        return "000 yakalama bileşeni kullanılamadı; not kaydı doğrulanamadı."
    descriptor, name = tempfile.mkstemp(dir=STATE, prefix="hookin-", suffix=".json")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(payload_text)
        result = subprocess.run(
            [sys.executable, str(script), "--hook-input", name, "--root", str(PROJECT)],
            text=True, encoding="utf-8", errors="replace", capture_output=True,
            timeout=4, check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "000 yakalama başarısız oldu; not dosyasına kaydedilmedi."
    finally:
        try:
            os.unlink(name)
        except OSError:
            pass
    out = result.stdout.strip()
    if out == "__CAPTURE_FAILED__":
        return "000 yakalama başarısız oldu; not dosyasına kaydedilmedi."
    return out


def bump(session_id: str) -> int:
    import _portalock
    key = hashlib.sha256(session_id.encode("utf-8")).hexdigest()
    counter = STATE / f"prompt_count.{key}"
    with (STATE / f"prompt_count.{key}.lock").open("a+b") as lock:
        with _portalock.exclusive(lock):
            try:
                count = int(counter.read_text(encoding="utf-8").splitlines()[0])
            except (OSError, ValueError, IndexError):
                count = 0
            count += 1
            counter.write_text(f"{count}\n", encoding="utf-8")
    return count


def emit(text: str) -> None:
    sys.stdout.buffer.write((json.dumps(
        {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}},
        ensure_ascii=False) + "\n").encode("utf-8"))
    sys.stdout.flush()


def main() -> int:
    if os.environ.get("BEYIN_INVOKED_BY"):
        return 0
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    payload_text = sys.stdin.read()
    STATE.mkdir(parents=True, exist_ok=True)
    captured = capture(payload_text)
    try:
        session_id = json.loads(payload_text).get("session_id")
    except (ValueError, AttributeError):
        session_id = None
    nudge = ""
    if isinstance(session_id, str) and session_id:
        try:
            count = bump(session_id)
        except OSError:
            count = 0
        if count and count % 15 == 0:
            nudge = (f"[Hafıza] {count}. mesaj. Oturum sonunda 850-hafiza/son-oturum-ozetleri.md "
                     "ve aktif-konu-takibi.md güncellemeyi unutma.")
    text = "\n\n".join(part for part in (nudge, captured) if part)
    if text:
        emit(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
