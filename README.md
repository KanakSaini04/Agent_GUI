# Agent_GUI

Local-first, zero-cost Windows 11 **Eyes + Hands + Terminal + Media + Browser + LocalBrain + Safety** toolkit for AI agents. Built by **Kanak Saini**.

Agent_GUI exposes **65 actions** via a **File-Queue Bridge** (zero HTTP URLs needed), a **FastAPI REST server** with a live web dashboard, and **61 MCP tools** for local AI clients (Claude Code, Cline, etc.).

## Features

- **Eyes (`agent_gui/eyes.py`)** — Fast `mss` screenshots, active window & window list (`pygetwindow`), Windows UI Automation tree (`pywinauto`), built-in offline **Windows 11 OCR** (`Windows.Media.Ocr.OcrEngine`) returning word & line bounding boxes, and `find_text()` desktop coordinate lookup.
- **Hands (`agent_gui/hands.py`)** — Mouse move/click/drag/scroll, `find_and_click(text)`, typing, hotkeys, and window focusing, all gated by `SafetyGuard`.
- **Terminal (`agent_gui/terminal.py`)** — Guarded PowerShell and CMD command execution (UTF-8, timeouts, 16k char output cap) plus visible interactive console spawning.
- **Media (`agent_gui/media.py`)** — Local `ffprobe`/`ffmpeg` video & audio metadata, keyframe PNG extraction, and `volumedetect` mean/peak dB stats.
- **Browser (`agent_gui/browser.py`)** — Priority browser launcher (**Brave → Chrome → Edge → Firefox**) plus zero-dependency Chromium DevTools (CDP HTTP + WebSocket) bridge (`127.0.0.1:9222`) for status, tabs, open/close, `eval_js`, `read_text`, and `click_selector`.
- **LocalBrain (`agent_gui/local_brain.py`)** — Auto-started local **Ollama** client (`phi4-mini:3.8b` default, `127.0.0.1:11434`) for offline OCR target selection and zero-cloud-token prompts.
- **System Tools (`agent_gui/system_tools.py`)** — Clipboard read/write, multi-monitor list, exact RGB/Hex pixel picker, screenshot diff verification, process list/kill, system stats, Windows Event Log reader, git status helper, and offline Windows TTS (`System.Speech`).
- **Safety (`agent_gui/safety.py`)** — `dry_run: true` by default, top-left PyAutoGUI fail-safe, global **`F12` kill switch**, and persistent JSONL audit log (`logs/actions.jsonl`).
- **High-DPI Awareness (`agent_gui/config.py`)** — Declares `PROCESS_PER_MONITOR_DPI_AWARE` at startup so screenshot pixels and click coordinates align 1:1 on scaled displays.
- **Live Dashboard (`GET /dashboard`)** — Built-in web UI with live screen preview, `DRY RUN` / `LIVE` / `KILLED` badge, Dry-Run toggle, emergency Kill/Reset buttons, and live action log stream.
- **File-Queue Bridge (`agent_gui/bridge.py`)** — Pull `Agent_GUI` into any project folder and start `run_server.py` once: any agent with file access can send commands via `work/queue/inbox/*.json` and read responses from `work/queue/outbox/*.json`.

## Quick Start

```powershell
cd C:\Users\kanak\Music\Agent_GUI
.\.venv\Scripts\python.exe run_server.py
```

- **FastAPI server:** local host `127.0.0.1`, port `8765`
- **Live dashboard:** path `/dashboard` on the running server
- **File-Queue Bridge:** `work/queue/inbox/` → `work/queue/outbox/` (heartbeat: `work/queue/status.json`)
- **MCP server (stdio):** `.\.venv\Scripts\python.exe -m agent_gui.mcp_server`

## Documentation

- [User Manual](docs/USER_MANUAL.md) — Step-by-step setup, daily operation, pulling into any project, browser remote debugging, and troubleshooting.
- [API Reference](docs/API_REFERENCE.md) — Complete catalog of all **65 File-Queue actions**, **FastAPI endpoints**, and **61 MCP tools**.
- [Security Policy](SECURITY.md) — Threat model, safety guarantees, local-only binding, and responsible disclosure.
- [Contributing Guide](CONTRIBUTING.md) — Development workflow, architecture conventions, and test instructions.
- [Changelog](CHANGELOG.md) — Release history.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Project Layout

```text
Agent_GUI/
├── agent_gui/
│   ├── bridge.py        # File-Queue Bridge (inbox/outbox JSON watcher)
│   ├── browser.py       # Browser priority launcher + Chromium CDP bridge
│   ├── config.py        # Config loader, runtime dirs, High-DPI awareness
│   ├── eyes.py          # Screenshots, windows, UIA, offline Windows 11 OCR
│   ├── hands.py         # Guarded mouse, keyboard, and window focus
│   ├── local_brain.py   # Auto-started local Ollama client (offline LLM)
│   ├── macro.py         # Zero-dep JSON macro save, list, and replay engine
│   ├── mcp_server.py    # MCP stdio server (61 tools)
│   ├── media.py         # ffmpeg/ffprobe video & audio analysis
│   ├── safety.py        # dry_run, F12 kill switch, JSONL audit log
│   ├── server.py        # FastAPI server + /dashboard live UI
│   ├── system_tools.py  # Clipboard, monitors, pixel, diff, processes, TTS, git
│   └── terminal.py      # Guarded PowerShell & CMD execution
├── docs/
│   ├── API_REFERENCE.md
│   └── USER_MANUAL.md
├── tests/
│   └── test_agent_gui.py
├── cli.py               # Quick local CLI helper
├── config.json          # Host, port, safety, eyes, and optional overrides
├── run_server.py        # Main desktop server launcher
├── CHANGELOG.md
├── CONTRIBUTING.md
└── SECURITY.md
```

## Requirements

- Windows 11 (64-bit)
- Python 3.10+ (tested on Python 3.12.10)
- Virtual environment with `requirements.txt` installed
- Optional: `ffmpeg` / `ffprobe` on `PATH` for `agent_gui/media.py`
- Optional: Brave/Chrome/Edge launched with `--remote-debugging-port=9222` for `agent_gui/browser.py`

## License

Copyright (c) 2027 **Kanak Saini**. Licensed for **personal and educational (non-commercial) use only** — see [LICENSE](LICENSE) for details.
