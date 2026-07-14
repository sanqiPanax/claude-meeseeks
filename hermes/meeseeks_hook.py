#!/usr/bin/env python3
"""
Hermes Audio Hook — plays voice clips at key lifecycle events.

Config: audio/config.json
  {"feedback": "library/xxx.mp3", "done": "library/yyy.mp3"}

  - "feedback": played on pre_llm_call (user submits a prompt)
  - "done":     played on on_session_end + completed (agent finishes)

  Paths are relative to the audio/ directory.
  If config.json is missing or a clip doesn't exist, falls back to
  random Meeseeks clips from audio/done/ and audio/feedback/.

Events:
    on_session_end + completed=True   → "done" clip
    on_session_end + interrupted=True → silence
    pre_llm_call                      → "feedback" clip
    Anything else                     → silence

Management:
    Use the claude-meeseeks skill to list, preview, download, and
    switch clips via the agent during conversation.
"""

import json
import os
import random
import subprocess
import sys
import time

# Force UTF-8 for stdin/stdout on Windows — the parent process sends
# UTF-8 bytes via subprocess.run(encoding="utf-8"), but Python on Windows
# defaults to the system locale encoding (GBK on Chinese Windows).
if sys.platform == "win32":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")

# ── Debug log ────────────────────────────────────────────────────────
_DEBUG_LOG = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "meeseeks_hook.log"
)


def _debug(msg: str) -> None:
    try:
        with open(_DEBUG_LOG, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%H:%M:%S')} {msg}\n")
    except Exception:
        pass


_debug(f"Script started. argv={sys.argv}")

# ── Paths ────────────────────────────────────────────────────────────
HOOK_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIO_DIR = os.path.join(HOOK_DIR, "audio")
CONFIG_PATH = os.path.join(AUDIO_DIR, "config.json")
LIBRARY_DIR = os.path.join(AUDIO_DIR, "library")

CATEGORIES = {
    "done":     os.path.join(AUDIO_DIR, "done"),
    "asking":   os.path.join(AUDIO_DIR, "asking"),
    "feedback": os.path.join(AUDIO_DIR, "feedback"),
}


def _load_config() -> dict:
    """Load audio/config.json, return {} if missing or invalid."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        if isinstance(cfg, dict):
            return cfg
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return {}


_CONFIG = _load_config()
_debug(f"Config loaded: {_CONFIG}")


def _resolve_clip(category: str) -> str | None:
    """Resolve a clip path: config first, then meeseeks fallback."""
    # 1) Try config.json
    rel = _CONFIG.get(category)
    if rel:
        path = os.path.join(AUDIO_DIR, rel)
        if os.path.isfile(path):
            _debug(f"resolve: config → {path}")
            return path
        _debug(f"resolve: config clip missing: {path}")

    # 2) Fall back to random Meeseeks clip
    folder = CATEGORIES.get(category)
    if not folder or not os.path.isdir(folder):
        return None
    clips = [
        os.path.join(folder, f)
        for f in os.listdir(folder)
        if f.lower().endswith(".mp3") and os.path.isfile(os.path.join(folder, f))
    ]
    if clips:
        chosen = random.choice(clips)
        _debug(f"resolve: meeseeks → {chosen}")
        return chosen
    return None


# ── Player detection ────────────────────────────────────────────────
_CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0

_FFPLAY_CANDIDATES = [
    "ffplay",
    os.path.expanduser("~/scoop/apps/ffmpeg/current/bin/ffplay.exe"),
    "C:/ProgramData/chocolatey/bin/ffplay.exe",
    "C:/tools/ffmpeg/bin/ffplay.exe",
]


def _find_ffplay() -> str | None:
    for candidate in _FFPLAY_CANDIDATES:
        try:
            r = subprocess.run(
                [candidate, "-version"],
                capture_output=True, text=True, timeout=5,
            )
            if r.returncode == 0:
                return candidate
        except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
            continue
    return None


_FFPLAY_PATH = _find_ffplay()
_debug(f"ffplay path: {_FFPLAY_PATH}")


def play_audio(path: str) -> None:
    if not os.path.isfile(path):
        _debug(f"play_audio: file not found: {path}")
        return

    _debug(f"play_audio: playing {path}")

    if _FFPLAY_PATH:
        subprocess.Popen(
            [_FFPLAY_PATH, "-nodisp", "-autoexit", "-loglevel", "quiet", path],
            creationflags=_CREATE_NO_WINDOW,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
        _debug("play_audio: ffplay spawned")
    elif sys.platform == "win32":
        ps_cmd = f'(New-Object Media.SoundPlayer("{path}")).PlaySync()'
        subprocess.Popen(
            ["powershell", "-NoProfile", "-Command", ps_cmd],
            creationflags=_CREATE_NO_WINDOW,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
        _debug("play_audio: powershell fallback spawned")


# ── Main ─────────────────────────────────────────────────────────────
def main():
    raw = sys.stdin.read()
    _debug(f"main: received stdin ({len(raw)} chars): {raw[:200]}")

    try:
        payload = json.loads(raw)
    except (json.JSONDecodeError, Exception) as e:
        _debug(f"main: json parse error: {e}")
        return

    event = payload.get("hook_event_name", "")
    extra = payload.get("extra", {})

    _debug(f"main: event={event} extra_keys={list(extra.keys())}")

    category = None

    if event == "on_session_end":
        completed = extra.get("completed", False)
        interrupted = extra.get("interrupted", False)
        _debug(f"main: on_session_end completed={completed} interrupted={interrupted}")
        if completed and not interrupted:
            category = "done"

    elif event == "pre_llm_call":
        category = "feedback"

    if category:
        clip = _resolve_clip(category)
        if clip:
            play_audio(clip)
        else:
            _debug(f"main: no clip found for category={category}")


if __name__ == "__main__":
    main()
    _debug("main: exited")
