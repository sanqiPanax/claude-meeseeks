# Claude Meeseeks Audio Hook 🎵

Voice clips that play when your AI agent starts working and when it finishes — like a digital butler or anime maid announcing each turn.

**One config, three platforms:**

| Platform | Hook Type | Status |
|----------|-----------|--------|
| **Hermes Agent** | Native shell hook (`config.yaml`) | ✅ Full support |
| **Claude Code** | Native hooks (`settings.json`) | ✅ Full support |
| **Codex CLI** | Bash wrapper function | ✅ Works via wrapper |

All share the same `audio/config.json` — switch clips once, effect everywhere.

---

## Quick Start

### 1. Install audio files

```bash
mkdir -p ~/.hermes/hooks/claude-meeseeks/audio/library

# Generate with edge-tts (free)
edge-tts --voice ja-JP-NanamiNeural --text "任務が始まりました、ご主人様" \
  --write-media ~/.hermes/hooks/claude-meeseeks/audio/library/nanami_start_jp.mp3

edge-tts --voice ja-JP-NanamiNeural --text "任務が完了しました、ご主人様" \
  --write-media ~/.hermes/hooks/claude-meeseeks/audio/library/nanami_done_jp.mp3
```

Or download from Myinstants, Freesound, etc. — any `.mp3` file works.

### 2. Configure

```bash
cp config.example.json ~/.hermes/hooks/claude-meeseeks/audio/config.json
```

Edit `config.json` to point to your clips:

```json
{
  "feedback": "library/nanami_start_jp.mp3",
  "done": "library/nanami_done_jp.mp3"
}
```

- `"feedback"` — plays when you submit a prompt (`pre_llm_call` / `UserPromptSubmit`)
- `"done"` — plays when the agent finishes (`on_session_end` / `Stop`)

### 3. Set up your platform

#### Hermes Agent

Copy the hook script:

```bash
cp hermes/meeseeks_hook.py ~/.hermes/hooks/claude-meeseeks/meeseeks_hook.py
```

Add to `~/.hermes/config.yaml`:

```yaml
hooks:
  on_session_end:
    - command: "python ~/.hermes/hooks/claude-meeseeks/meeseeks_hook.py"
  pre_llm_call:
    - command: "python ~/.hermes/hooks/claude-meeseeks/meeseeks_hook.py"
```

Set `hooks_auto_accept: true` in config.yaml, then restart Hermes.

#### Claude Code

Copy the hook script:

```bash
cp claude-code/meeseeks_hook.py ~/.hermes/hooks/claude-meeseeks/claude_code_hook.py
```

Add to `~/.claude/settings.json` (or `.claude/settings.json` in a project):

```json
{
  "hooks": {
    "UserPromptSubmit": [{
      "hooks": [{
        "type": "command",
        "command": "python ~/.hermes/hooks/claude-meeseeks/claude_code_hook.py start"
      }]
    }],
    "Stop": [{
      "hooks": [{
        "type": "command",
        "command": "python ~/.hermes/hooks/claude-meeseeks/claude_code_hook.py done"
      }]
    }]
  }
}
```

No restart needed — Claude Code picks up hook changes automatically.

#### Codex CLI

Add to `~/.bashrc`:

```bash
source ~/.hermes/hooks/claude-meeseeks/codex-wrapper.sh
```

The wrapper shadows the `codex` command. Use `\codex` to bypass.

---

## Managing Clips

All clips live in `~/.hermes/hooks/claude-meeseeks/audio/library/`.

Edit `config.json` to switch clips — **no restart needed** on any platform:

```json
{
  "feedback": "library/my_custom_start.mp3",
  "done": "library/my_custom_done.mp3"
}
```

### Getting clips

| Method | Command |
|--------|---------|
| **TTS (edge-tts)** | `edge-tts --voice ja-JP-NanamiNeural --text "..." --write-media library/xxx.mp3` |
| **Download URL** | `curl -L -o library/xxx.mp3 "URL"` |
| **From video** | `ffmpeg -i video.mp4 -ss 00:05 -t 3 -q:a 0 -map a library/xxx.mp3` |

### TTS Voices

| Voice | Language | Style |
|-------|----------|-------|
| `ja-JP-NanamiNeural` | Japanese | Friendly female (maid vibe) |
| `zh-CN-XiaoxiaoNeural` | Chinese | Warm female |
| `en-US-JennyNeural` | English | Friendly female |
| `ja-JP-AoiNeural` | Japanese | Young girl |

Full list: `edge-tts --list-voices`

---

## Requirements

- **ffplay** (part of ffmpeg) — for audio playback
- **Python 3.8+** — for the hook script
- **edge-tts** (`pip install edge-tts`) — for TTS clip generation (optional)

If `config.json` is missing or a clip path is invalid, the hook silently falls back to no audio — it never blocks or errors.

---

## How It Works

```
You type prompt → Event fires → Script reads config.json → ffplay plays clip
Agent finishes  → Event fires → Script reads config.json → ffplay plays clip
```

- **Hermes**: `pre_llm_call` / `on_session_end` shell hooks → stdin JSON
- **Claude Code**: `UserPromptSubmit` / `Stop` hooks → CLI argument
- **Codex CLI**: bash function wrapper intercepts `codex` command

All paths converge on the same Python script pattern: read `config.json` → resolve clip → `ffplay`.

---

## License

MIT — use it, fork it, add your own anime waifu voice pack.
