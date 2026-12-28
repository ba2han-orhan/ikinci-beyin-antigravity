#!/usr/bin/env python3
"""Antigravity hook olaylarını beyin motoruna çevirir (Windows 11 ve Linux/macOS)."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from typing import Any, Callable, Sequence

sys.dont_write_bytecode = True
import _portalock
import flush


SCRIPT_DIR = Path(__file__).resolve().parent
VAULT_ROOT = SCRIPT_DIR.parent.parent
STATE_DIR = SCRIPT_DIR / ".state"
DEBOUNCE_SECONDS = float(os.environ.get("BEYIN_ANTIGRAVITY_DEBOUNCE_SECONDS", "0"))


def _read_payload(stream: Any = sys.stdin) -> dict[str, Any]:
    payload = json.load(stream)
    if not isinstance(payload, dict):
        raise ValueError("hook-input-not-object")
    return payload


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        dir=path.parent, prefix=f".{path.name}.", suffix=".tmp"
    )
    temporary = Path(temporary_name)
    try:
        os.chmod(temporary, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False)
            handle.write("\n")
        os.replace(temporary, path)
    finally:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass


def _session_start_command() -> list[str]:
    return [sys.executable, str(VAULT_ROOT / ".beyin" / "hooks" / "session_start.py")]


def _start_state_path(conversation_id: str) -> Path:
    key = hashlib.sha256(conversation_id.encode("utf-8")).hexdigest()
    return STATE_DIR / f"antigravity-start-{key}.json"


def _prompt_state_path(conversation_id: str) -> Path:
    key = hashlib.sha256(conversation_id.encode("utf-8")).hexdigest()
    return STATE_DIR / f"antigravity-prompt-{key}.json"


def _sweep_stale_states(now: float | None = None) -> None:
    cutoff = (now if now is not None else time.time()) - (7 * 24 * 60 * 60)
    for pattern in ("antigravity-start-*.json", "antigravity-prompt-*.json", "antigravity-*.json"):
        for candidate in STATE_DIR.glob(pattern):
            try:
                if not candidate.is_symlink() and candidate.stat().st_mtime < cutoff:
                    candidate.unlink()
            except (FileNotFoundError, OSError):
                pass


def _run_session_start_context(
    conversation_id: str,
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> str | None:
    state_path = _start_state_path(conversation_id)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    _sweep_stale_states()
    lock_path = state_path.with_suffix(".lock")
    with lock_path.open("a+b") as lock_file:
        with _portalock.exclusive(lock_file):
            if state_path.is_file():
                return None

            translated = {
                "session_id": conversation_id,
                "cwd": str(VAULT_ROOT),
                "hook_event_name": "SessionStart",
                "source": "startup",
            }
            environment = os.environ.copy()
            environment["CLAUDE_PROJECT_DIR"] = str(VAULT_ROOT)
            environment["BEYIN_MODEL_RUNNER"] = "antigravity"
            environment["PYTHONUTF8"] = "1"
            try:
                result = runner(
                    _session_start_command(),
                    input=json.dumps(translated, ensure_ascii=False),
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    capture_output=True,
                    cwd=VAULT_ROOT,
                    env=environment,
                    timeout=12,
                    check=False,
                )
            except (OSError, subprocess.TimeoutExpired):
                return None
            if result.returncode != 0:
                return None
            try:
                emitted = json.loads(result.stdout)
                context = emitted["hookSpecificOutput"]["additionalContext"]
            except (KeyError, TypeError, ValueError, json.JSONDecodeError):
                return None
            if not isinstance(context, str) or not context:
                return None
            _atomic_write_json(state_path, {"ts": int(time.time())})
            return context


def session_start(
    payload: dict[str, Any],
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> dict[str, Any]:
    if os.environ.get("BEYIN_INVOKED_BY"):
        return {}
    conversation_id = payload.get("conversationId")
    if not isinstance(conversation_id, str) or not conversation_id:
        return {}
    context = _run_session_start_context(conversation_id, runner=runner)
    if not context:
        return {}
    # Belgelenen tek alan injectSteps; başka biçimi agy sessizce reddeder ve hafıza modele ulaşmaz.
    return {"injectSteps": [{"systemMessage": {"systemMessage": context}}]}


def _latest_user_prompt(transcript_path: Path) -> tuple[int | None, str | None]:
    """Return (step_index, clean_prompt) of the latest USER_INPUT in an AGY transcript."""
    try:
        if transcript_path.is_symlink() or not transcript_path.is_file():
            return None, None
        lines = transcript_path.read_text(encoding="utf-8", errors="replace").split("\n")
    except OSError:
        return None, None
    for raw_line in reversed(lines):
        if not raw_line.strip():
            continue
        try:
            record = json.loads(raw_line)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict) and record.get("type") == "USER_INPUT":
            content = flush._extract_agy_user_input(record.get("content"))
            text = flush._text_from_content(content).strip()
            step_idx = record.get("step_index")
            return (step_idx if isinstance(step_idx, int) else None), (text or None)
    return None, None


def _run_json_hook(
    script_path: Path,
    hook_payload: dict[str, Any],
    timeout: float = 5.0,
) -> str:
    if not script_path.is_file():
        return ""
    environment = os.environ.copy()
    environment["CLAUDE_PROJECT_DIR"] = str(VAULT_ROOT)
    environment["BEYIN_MODEL_RUNNER"] = "antigravity"
    environment["PYTHONUTF8"] = "1"
    command = [sys.executable, str(script_path)]
    try:
        result = subprocess.run(
            command,
            input=json.dumps(hook_payload, ensure_ascii=False),
            text=True,
            encoding="utf-8",
            errors="replace",
            capture_output=True,
            cwd=VAULT_ROOT,
            env=environment,
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    if result.returncode != 0 or not result.stdout.strip():
        return ""
    try:
        parsed = json.loads(result.stdout)
        return str(parsed.get("hookSpecificOutput", {}).get("additionalContext") or "").strip()
    except (ValueError, AttributeError, TypeError):
        return ""


def pre_invocation(
    payload: dict[str, Any],
    runner: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> dict[str, Any]:
    if os.environ.get("BEYIN_INVOKED_BY"):
        return {}
    conversation_id = payload.get("conversationId")
    if not isinstance(conversation_id, str) or not conversation_id:
        return {}

    messages: list[str] = []

    # 1. Fallback startup memory injection if SessionStart did not already run
    invocation_num = payload.get("invocationNum")
    if invocation_num in (0, 1, None):
        startup_context = _run_session_start_context(conversation_id, runner=runner)
        if startup_context:
            messages.append(startup_context)

    # 2. Per-turn prompt hooks (000 capture, 15-turn nudge, correction signal, context guard)
    transcript_value = payload.get("transcriptPath")
    if isinstance(transcript_value, str) and transcript_value.strip():
        transcript_path = Path(transcript_value).expanduser()
        step_idx, user_prompt = _latest_user_prompt(transcript_path)
        prompt_state = _prompt_state_path(conversation_id)
        try:
            prev_state = json.loads(prompt_state.read_text(encoding="utf-8"))
        except (OSError, ValueError, json.JSONDecodeError):
            prev_state = {}
        last_step = prev_state.get("last_step")
        if user_prompt and (step_idx is None or step_idx != last_step):
            _atomic_write_json(prompt_state, {"last_step": step_idx, "ts": int(time.time())})
            hook_input = {
                "session_id": conversation_id,
                "cwd": str(VAULT_ROOT),
                "hook_event_name": "UserPromptSubmit",
                "prompt": user_prompt,
                "transcript_path": str(transcript_path),
            }
            for script in (
                VAULT_ROOT / ".beyin" / "hooks" / "prompt_counter.py",
                VAULT_ROOT / ".beyin" / "hooks" / "hata-yakalayici.py",
                VAULT_ROOT / ".beyin" / "hooks" / "baglam-bekcisi.py",
            ):
                extra = _run_json_hook(script, hook_input)
                if extra:
                    messages.append(extra)

    if not messages:
        return {}
    return {"injectSteps": [{"ephemeralMessage": "\n\n".join(messages)}]}


def pre_tool_use(payload: dict[str, Any]) -> dict[str, Any]:
    """Geri alınamaz kabuk komutunu durdurur; bekçinin kendi hatası aracı kilitlemez."""
    if os.environ.get("BEYIN_INVOKED_BY"):
        return {"decision": "allow"}
    call = payload.get("toolCall")
    if isinstance(call, dict):
        name, args = call.get("name"), call.get("args")
    else:
        name, args = payload.get("toolName"), payload.get("toolInput")
    if str(name or "").strip().lower() != "run_command" or not isinstance(args, dict):
        return {"decision": "allow"}
    command = str(args.get("CommandLine") or args.get("command") or "")
    paths = payload.get("workspacePaths")
    cwd = args.get("Cwd") or (paths[0] if isinstance(paths, list) and paths else None)
    try:
        sys.path.insert(0, str(VAULT_ROOT / ".beyin" / "hooks"))
        import komut_bekcisi
        reason = komut_bekcisi.karar(command, cwd if isinstance(cwd, str) else None)
    except Exception as exc:
        flush.write_health(STATE_DIR, f"warn:komut-bekcisi:{exc.__class__.__name__}", warning=True)
        return {"decision": "allow"}
    if reason is None:
        return {"decision": "allow"}
    return {"decision": "deny", "reason": (
        f"Yıkıcı komut bekçisi durdurdu: {reason}. Bu işlem geri alınamaz. Kullanıcıya neyi neden "
        "yapacağını söyle; onaylarsa komutu kendisi çalıştırır. Kancayı atlatmaya çalışma.")}


def post_tool_use(payload: dict[str, Any]) -> dict[str, Any]:
    if os.environ.get("BEYIN_INVOKED_BY"):
        return {}
    conversation_id = payload.get("conversationId")
    if not isinstance(conversation_id, str) or not conversation_id:
        return {}
    transcript_value = payload.get("transcriptPath") or ""
    error_text = payload.get("error")
    if isinstance(error_text, str) and error_text.strip():
        hook_input = {
            "session_id": conversation_id,
            "cwd": str(VAULT_ROOT),
            "hook_event_name": "PostToolUseFailure",
            "tool_name": payload.get("toolName") or "bilinmiyor",
            "tool_input": payload.get("toolInput") or {},
            "error": error_text,
            "transcript_path": transcript_value,
        }
        _run_json_hook(VAULT_ROOT / ".beyin" / "hooks" / "hata-yakalayici.py", hook_input)

    if transcript_value:
        guard_input = {
            "session_id": conversation_id,
            "cwd": str(VAULT_ROOT),
            "hook_event_name": "PostToolUse",
            "transcript_path": transcript_value,
        }
        guard_msg = _run_json_hook(VAULT_ROOT / ".beyin" / "hooks" / "baglam-bekcisi.py", guard_input)
        if guard_msg:
            return {"injectSteps": [{"ephemeralMessage": guard_msg}]}
    return {}


def _latest_exchange(turns: list[tuple[str, str]]) -> list[tuple[str, str]]:
    for index in range(len(turns) - 1, -1, -1):
        if turns[index][0] == "user":
            return turns[index:]
    return []


def _turn_digest(turns: list[tuple[str, str]]) -> str:
    encoded = json.dumps(turns, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _conversation_state_path(conversation_id: str) -> Path:
    key = hashlib.sha256(conversation_id.encode("utf-8")).hexdigest()
    return STATE_DIR / f"antigravity-{key}.json"


def _flush_state_path(session_id: str) -> Path:
    key = hashlib.sha256(session_id.encode("utf-8")).hexdigest()
    return STATE_DIR / f"flush-{key}.json"


def _run_worker(payload: dict[str, Any]) -> None:
    conversation_id = payload.get("conversationId")
    transcript_value = payload.get("transcriptPath")
    if not isinstance(conversation_id, str) or not conversation_id:
        return
    if not isinstance(transcript_value, str) or not transcript_value:
        return
    transcript = Path(transcript_value).expanduser()

    state_path = _conversation_state_path(conversation_id)
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    request_ts = time.time()
    try:
        existing_state = json.loads(state_path.read_text(encoding="utf-8"))
        if not isinstance(existing_state, dict):
            existing_state = {}
    except (FileNotFoundError, OSError, ValueError, json.JSONDecodeError):
        existing_state = {}
    existing_state["pending_ts"] = request_ts
    _atomic_write_json(state_path, existing_state)

    if DEBOUNCE_SECONDS > 0:
        time.sleep(DEBOUNCE_SECONDS)
        try:
            latest_state = json.loads(state_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, OSError, ValueError, json.JSONDecodeError):
            latest_state = {}
        if isinstance(latest_state, dict) and latest_state.get("pending_ts", 0) > request_ts:
            # A newer Stop event arrived during the debounce window; let that worker flush.
            return

    try:
        if transcript.is_symlink() or not transcript.is_file():
            return
        turns = flush.read_transcript(transcript)
    except (OSError, ValueError, json.JSONDecodeError):
        return
    if not turns:
        return

    digest = _turn_digest(turns)
    session_id = f"antigravity:{conversation_id}"
    lock_path = state_path.with_suffix(".lock")
    with lock_path.open("a+b") as lock_file:
        with _portalock.exclusive(lock_file):
            try:
                state = json.loads(state_path.read_text(encoding="utf-8"))
            except (FileNotFoundError, OSError, ValueError, json.JSONDecodeError):
                state = {}
            if isinstance(state, dict) and state.get("last_turn_digest") == digest:
                return

            hook_fd, hook_name = tempfile.mkstemp(
                dir=STATE_DIR, prefix="hookin-antigravity-", suffix=".json"
            )
            os.close(hook_fd)
            hook_path = Path(hook_name)
            try:
                _atomic_write_json(
                    hook_path,
                    {
                        "session_id": session_id,
                        "transcript_path": str(transcript),
                        "hook_event_name": "SessionEnd",
                        "source": "antigravity-stop",
                    },
                )
                environment = os.environ.copy()
                environment.pop("BEYIN_INVOKED_BY", None)
                environment["BEYIN_MODEL_RUNNER"] = "antigravity"
                environment["PYTHONUTF8"] = "1"
                subprocess.run(
                    [
                        sys.executable,
                        str(SCRIPT_DIR / "flush.py"),
                        "--hook-input",
                        str(hook_path),
                        "--reason",
                        "sessionend",
                    ],
                    cwd=VAULT_ROOT,
                    env=environment,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=270,
                    check=False,
                )
                try:
                    flush_state = json.loads(
                        _flush_state_path(session_id).read_text(encoding="utf-8")
                    )
                except (FileNotFoundError, OSError, ValueError, json.JSONDecodeError):
                    flush_state = {}
                if isinstance(flush_state, dict) and flush_state.get("status") == "ok":
                    _atomic_write_json(
                        state_path,
                        {"last_turn_digest": digest, "ts": int(time.time())},
                    )
            except (OSError, subprocess.TimeoutExpired):
                pass
            finally:
                try:
                    hook_path.unlink()
                except FileNotFoundError:
                    pass


def _spawn_worker(payload: dict[str, Any]) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    descriptor, payload_name = tempfile.mkstemp(
        dir=STATE_DIR, prefix="antigravity-stop-", suffix=".json"
    )
    os.close(descriptor)
    payload_path = Path(payload_name)
    _atomic_write_json(payload_path, payload)
    command = [sys.executable, str(Path(__file__).resolve()), "worker", "--hook-input", str(payload_path)]
    kwargs = _portalock.detached_kwargs()
    environment = os.environ.copy()
    environment.setdefault("BEYIN_ANTIGRAVITY_DEBOUNCE_SECONDS", "180")
    try:
        subprocess.Popen(
            command,
            cwd=VAULT_ROOT,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            close_fds=True,
            **kwargs,
        )
    except OSError:
        try:
            payload_path.unlink()
        except FileNotFoundError:
            pass


def stop(payload: dict[str, Any]) -> dict[str, str]:
    if not os.environ.get("BEYIN_INVOKED_BY") and payload.get("fullyIdle") is True:
        _spawn_worker(payload)
    return {"decision": "stop"}


def _worker_from_path(path: Path) -> int:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            _run_worker(payload)
    except (OSError, ValueError, json.JSONDecodeError):
        pass
    finally:
        try:
            path.unlink()
        except FileNotFoundError:
            pass
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "action",
        choices=("session-start", "pre-invocation", "pre-tool-use", "post-tool-use", "stop", "worker"),
    )
    parser.add_argument("--hook-input", type=Path)
    args = parser.parse_args(argv)
    # Windows'ta konsol kodlaması cp1254/cp1252: Türkçe karakterler UTF-8 olarak okunup yazılsın.
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    if args.action == "worker":
        if args.hook_input is not None:
            return _worker_from_path(args.hook_input)
        return 0
    try:
        payload = _read_payload()
        if args.action == "session-start":
            output: dict[str, Any] = session_start(payload)
        elif args.action == "pre-invocation":
            output = pre_invocation(payload)
        elif args.action == "pre-tool-use":
            output = pre_tool_use(payload)
        elif args.action == "post-tool-use":
            output = post_tool_use(payload)
        else:
            output = stop(payload)
    except (OSError, ValueError, json.JSONDecodeError):
        output = {"stop": {"decision": "stop"}, "pre-tool-use": {"decision": "allow"}}.get(args.action, {})
    print(json.dumps(output, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
