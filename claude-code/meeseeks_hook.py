#!/usr/bin/env python3
"""
Claude Code Meeseeks Hook — plays voice clips at key lifecycle events.

Usage (configured in ~/.claude/settings.json or .claude/settings.json):
    "hooks": {
        "UserPromptSubmit": [{"hooks": [{
            "type": "command",
            "command": "python ~/.hermes/hooks/claude-meeseeks/claude_code_hook.py start"
        }]}],
        "Stop": [{"hooks": [{
            "type": "command",
            "command": "python ~/.hermes/hooks/claude-meeseeks/claude_code_hook.py done"
        }]}]
    }

Args:
    start  → play the "feedback" clip (Claude starts processing)
    done   → play the "done" clip (Claude finishes responding)

Shared config: ~/.hermes/hooks/claude-meeseeks/audio/config.json
  {"feedback": "library/xxx.mp3", "done": "library/yyy.mp3"}

If config.json is missing, falls back to silence (no Meeseeks clips bundled).
"""

import json
import os
import subprocess
import sys

# ── Paths ───────────────────────────────────────────────────────────
HOOK_DIR = os.path.join(os.path.expanduser("~"), ".hermes", "hooks", "claude-meeseeks")
AUDIO_DIR = os.path.join(HOOK_DIR, "audio")
CONFIG_PATH = os.path.join(AUDIO_DIR, "config.json")


def find_ffplay() -> str | None:
    """Locate ffplay binary."""
    candidates = [
        "ffplay",
        os.path.expanduser("~/scoop/apps/ffmpeg/current/bin/ffplay.exe"),
        "C:/ProgramData/chocolatey/bin/ffplay.exe",
        "C:/tools/ffmpeg/bin/ffplay.exe",
    ]
    for c in candidates:
        try:
            r = subprocess.run(
                [c, "-version"],
                capture_output=True, text=True, timeout=5,
            )
            if r.returncode == 0:
                return c
        except (FileNotFoundError, OSError, subprocess.TimeoutExpired):
            continue
    return None


def load_config() -> dict:
    """Load audio/config.json, return {} on failure."""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def resolve_clip(category: str) -> str | None:
    """Resolve a clip path from config.json."""
    cfg = load_config()
    rel = cfg.get(category)
    if not rel:
        return None
    path = os.path.normpath(os.path.join(AUDIO_DIR, rel))
    return path if os.path.isfile(path) else None


def play(path: str) -> None:
    """Play audio file non-blocking."""
    ffplay = find_ffplay()
    if not ffplay:
        return

    CREATE_NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
    subprocess.Popen(
        [ffplay, "-nodisp", "-autoexit", "-loglevel", "quiet", path],
        creationflags=CREATE_NO_WINDOW,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        stdin=subprocess.DEVNULL,
    )


def main():
    if len(sys.argv) < 2:
        return

    action = sys.argv[1]
    category = {"start": "feedback", "done": "done"}.get(action)
    if not category:
        return

    clip = resolve_clip(category)
    if clip:
        play(clip)


if __name__ == "__main__":
    main()
