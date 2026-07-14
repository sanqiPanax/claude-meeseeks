#!/usr/bin/env bash
# ───────────────────────────────────────────────────────────────────
# codex wrapper — plays start/done audio from the same config.json
# used by the Hermes claude-meeseeks hook.
#
# Shared config: ~/.hermes/hooks/claude-meseeks/audio/config.json
#
# Usage:  codex "prompt"
#         \codex ...      — bypass wrapper (raw codex)
#
# Install (already in ~/.bashrc):
#   source ~/.hermes/hooks/claude-meseeks/codex-wrapper.sh
#
# New terminal required after install.
# ───────────────────────────────────────────────────────────────────

_HOOK_DIR="$HOME/.hermes/hooks/claude-meseeks"
_CONFIG="$_HOOK_DIR/audio/config.json"

# Find ffplay (in PATH from Windows system or winget)
_FFPLAY=""
for _candidate in ffplay ffplay.exe; do
    if command -v "$_candidate" >/dev/null 2>&1; then
        _FFPLAY="$_candidate"
        break
    fi
done

# Find a working Python
_PYTHON=""
for _py in "E:/anaconda/python.exe" "python3" "python"; do
    if command -v "$_py" >/dev/null 2>&1 || [ -x "$_py" ]; then
        _PYTHON="$_py"
        break
    fi
done

_play() {
    local key="$1"
    local clip=""

    if [ -z "$_PYTHON" ]; then
        return  # no python → silent skip
    fi
    if [ -z "$_FFPLAY" ]; then
        return  # no ffplay → silent skip
    fi
    if [ ! -f "$_CONFIG" ]; then
        return  # no config → silent skip
    fi

    clip=$("$_PYTHON" -c "
import json, os, sys
try:
    with open('$_CONFIG', 'r', encoding='utf-8') as f:
        cfg = json.load(f)
    rel = cfg.get('$key', '')
    if rel:
        p = os.path.normpath(os.path.join('$_HOOK_DIR/audio', rel))
        if os.path.isfile(p):
            sys.stdout.write(p)
except: pass
" 2>/dev/null)

    if [ -n "$clip" ] && [ -f "$clip" ]; then
        "$_FFPLAY" -nodisp -autoexit -loglevel quiet "$clip" &
    fi
}

codex() {
    _play "feedback"
    command codex "$@"
    local _rc=$?
    _play "done"
    return $_rc
}
