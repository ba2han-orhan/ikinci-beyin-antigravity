#!/usr/bin/env python3
"""Claude Code hook olaylarını beyin motoruna bağlar (Windows 11, Linux, macOS; bash gerekmez).

`.claude/settings.json` bu dosyayı `python claude_hooks.py <olay>` olarak çağırır (`claude_kur.py` yazar).
Hiçbir hata Claude'u kilitlemez: sorun olursa sessizce çıkar, bekçi hatası sağlık uyarısına düşer.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
SCRIPTS = Path(__file__).resolve().parent
VAULT = SCRIPTS.parent.parent
HOOKS = VAULT / ".beyin" / "hooks"
STATE = SCRIPTS / ".state"
sys.path[:0] = [str(SCRIPTS), str(HOOKS)]
SINIR = 9_900  # Claude Code tek hook çıktısını 10.000 karakterle sınırlar


def ortam() -> dict[str, str]:
    return {**os.environ, "CLAUDE_PROJECT_DIR": str(VAULT), "BEYIN_MODEL_RUNNER": "claude", "PYTHONUTF8": "1"}


def bas(olay: str, metin: str) -> None:
    if metin:
        cikti = {"hookSpecificOutput": {"hookEventName": olay, "additionalContext": metin}}
        sys.stdout.buffer.write((json.dumps(cikti, ensure_ascii=False) + "\n").encode("utf-8"))
        sys.stdout.flush()


def kanca(ad: str, ham: str, sure: float = 8) -> str:
    """Alt hook'u çalıştırır, ürettiği bağlam metnini döndürür."""
    try:
        sonuc = subprocess.run([sys.executable, str(HOOKS / ad)], input=ham, text=True, encoding="utf-8",
                               errors="replace", capture_output=True, cwd=VAULT, env=ortam(), timeout=sure, check=False)
        return str(json.loads(sonuc.stdout)["hookSpecificOutput"]["additionalContext"] or "")
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired):
        return ""


def arka_plan(*arg: str) -> None:
    import _portalock
    bos = subprocess.DEVNULL
    subprocess.Popen([sys.executable, *arg], cwd=VAULT, env=ortam(), stdin=bos, stdout=bos, stderr=bos,
                     close_fds=True, **_portalock.detached_kwargs())


def ozetle(ham: str, *ek: str) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    tanitici, ad = tempfile.mkstemp(dir=STATE, prefix="hookin-", suffix=".json")
    with os.fdopen(tanitici, "w", encoding="utf-8") as f:
        f.write(ham)
    arka_plan(str(SCRIPTS / "flush.py"), "--hook-input", ad, *ek)


def acilis(bolum: str, ham: str) -> None:
    if bolum == "kurallar":
        import session_start
        kurallar = session_start.rules_block()
        if kurallar:
            bas("SessionStart", session_start.cap("[Hafıza: Kurallar]\n" + kurallar, SINIR, "kurallar"))
        return
    metin = kanca("session_start.py", ham, 14)
    # Kurallar ayrı hook çıktısıyla gelir; burada tekrar basılmaz ki ikisi de sınıra sığsın.
    bas_, ayrac, kalan = metin.partition("[Hafıza: Kurallar]\n")
    if ayrac:
        yerler = [kalan.find(f"\n\n[{b}") for b in ("Hafıza: Son Journal", "Bilgi Tabanı", "Bugünün Logu",
                                                       "Hata Defteri", "not: indeks", "Hafıza] ")]
        son = min((y for y in yerler if y >= 0), default=len(kalan))
        metin = bas_ + kalan[son + 2:]
    if len(metin) > SINIR:
        metin = metin[:SINIR - 60] + "\n[not: açılış bağlamı kırpıldı, beyin-doktor çalıştır]"
    bas("SessionStart", metin)
    if not os.environ.get("BEYIN_DENEME"):
        arka_plan(str(SCRIPTS / "flush_recovery.py"), "--yeniden-dene")


def bekci(veri: dict) -> None:
    girdi = veri.get("tool_input")
    komut = str(girdi.get("command") or "") if isinstance(girdi, dict) else ""
    if not komut:
        return
    try:
        import komut_bekcisi
        neden = komut_bekcisi.karar(komut, veri.get("cwd") if isinstance(veri.get("cwd"), str) else None)
    except Exception as hata:
        import flush
        flush.write_health(STATE, f"warn:komut-bekcisi:{hata.__class__.__name__}", warning=True)
        return
    if neden:
        sys.stdout.buffer.write((json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason":
                f"Yıkıcı komut bekçisi durdurdu: {neden}. Bu işlem geri alınamaz. Kullanıcıya neyi neden yapacağını "
                "söyle; onaylarsa komutu kendisi çalıştırır. Kancayı atlatmaya çalışma."}}, ensure_ascii=False) + "\n").encode("utf-8"))


def kapanis(veri: dict, ham: str) -> None:
    """Hafıza güncellenmeden biten uzun oturumu işaretler, özeti arka planda başlatır."""
    anahtar = hashlib.sha256(str(veri.get("session_id") or "").encode("utf-8")).hexdigest()
    basla, sayac = STATE / f"session_start_time.{anahtar}", STATE / f"prompt_count.{anahtar}"

    def sayi(yol: Path) -> int:
        try:
            return int(yol.read_text(encoding="utf-8").split()[0])
        except (OSError, ValueError, IndexError):
            return 0

    hafiza = VAULT / "850-hafiza" / "son-oturum-ozetleri.md"
    degisti = hafiza.is_file() and hafiza.stat().st_mtime > sayi(basla)
    if sayi(sayac) >= 5 and not degisti:
        (STATE / f"needs_reflection.{anahtar}").write_text(
            f"Oturum hafıza güncellemeden bitti. Prompt: {sayi(sayac)}. {time.strftime('%d.%m.%Y %H:%M')}\n", encoding="utf-8")
    for yol in (basla, sayac):
        yol.unlink(missing_ok=True)
    ozetle(ham)


def main() -> int:
    if os.environ.get("BEYIN_INVOKED_BY") or len(sys.argv) < 2:
        return 0
    os.environ.update({"CLAUDE_PROJECT_DIR": str(VAULT), "BEYIN_MODEL_RUNNER": "claude"})
    olay = sys.argv[1]
    ham = sys.stdin.buffer.read().decode("utf-8-sig", "replace")
    try:
        veri = json.loads(ham)
    except ValueError:
        veri = {}
    if not isinstance(veri, dict):
        veri = {}
    if olay in ("acilis-hafiza", "acilis-kurallar"):
        acilis(olay.split("-")[1], ham)
    elif olay == "istem":
        bas("UserPromptSubmit", "\n\n".join(filter(None, (
            kanca(ad, ham) for ad in ("prompt_counter.py", "hata-yakalayici.py", "baglam-bekcisi.py")))))
    elif olay == "komut":
        bekci(veri)
    elif olay == "arac":
        bas("PostToolUse", kanca("baglam-bekcisi.py", ham))
    elif olay == "arac-hatasi":
        kanca("hata-yakalayici.py", ham)
    elif olay == "sikistirma":
        ozetle(ham, "--reason", "precompact")
    elif olay == "kapanis":
        kapanis(veri, ham)
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        raise SystemExit(0)
