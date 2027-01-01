# Agent_GUI User Manual

## 1. Prerequisites

- Windows 11 with a normal desktop user session.
- Python 3.10+ installed with `.venv` created in the repo folder.
- Dependencies installed:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

- Optional tools:
  - **FFmpeg & FFprobe** on `PATH` (for video info, frame extraction, and audio dB stats).
  - **Chromium browser** (Brave/Chrome/Edge) launched with `--remote-debugging-port=9222` (for browser tab control).

## 2. Starting Agent_GUI

Always launch `run_server.py` from your **real desktop PowerShell** (not a sandboxed or background shell), so Windows grants full access to screen capture, window lists, mouse, and keyboard:

```powershell
cd C:\Users\kanak\Music\Agent_GUI
.\.venv\Scripts\python.exe run_server.py
```

On startup you will see Uvicorn listening on loopback `127.0.0.1` port `8765`.

Startup automatically initializes:
1. Per-monitor High-DPI awareness.
2. Runtime directories (`logs/`, `work/captures/`, `work/media/`, `work/queue/inbox/`, `work/queue/outbox/`).
3. `SafetyGuard` with `dry_run: true` and global **`F12` kill switch**.
4. `FileQueueBridge` background watcher writing `work/queue/status.json`.
5. FastAPI REST server + live web dashboard at path `/dashboard` on `127.0.0.1:8765`.

## 3. Safety Workflow

Every mutating action (clicks, typing, hotkeys, terminal runs, clipboard writes, process kills, TTS speech, browser open/close) is gated by `SafetyGuard`.

- **Default mode (`dry_run: true`)**: Actions are logged to `logs/actions.jsonl` and return `executed: false, status: "dry_run"` without touching your desktop.
- **Enabling live mode**: Toggle **Toggle Dry-Run** on `/dashboard`, send `POST /safety/dry-run` with `{"enabled": false}`, or drop a `safety.set_dry_run` job into `work/queue/inbox/`.
- **Emergency stop (`F12`)**: Press **`F12`** anywhere on Windows to lock all mutating actions immediately (`status: "blocked_killed"`). Reset from `/dashboard` or `safety.reset`.
- **Corner fail-safe**: Moving the mouse to the top-left corner `(0, 0)` aborts active PyAutoGUI operations.
- **Audit trail**: Inspect every action in `logs/actions.jsonl` or via `/logs`.

## 4. Pulling Agent_GUI Into Any Project Folder

To give any file-access AI agent full desktop Eyes, Hands, OCR, Terminal, Media, Browser, and System control inside another project (for example, `Yt_Clipping`):

1. Clone or copy `Agent_GUI` into that workspace (or keep one copy and point the agent to its folder).
2. Run `.\.venv\Scripts\python.exe run_server.py` once in your normal desktop PowerShell.
3. The agent checks `work/queue/status.json` to confirm `"running": true`.
4. The agent writes a JSON file to `work/queue/inbox/<id>.json`:

```json
{
  "id": "win_01",
  "action": "eyes.windows",
  "params": { "limit": 20 }
}
```

5. `Agent_GUI` executes it inside your real desktop, deletes the inbox request file, and writes the result to `work/queue/outbox/win_01.json`.

No localhost URLs or open firewall ports are required for the File-Queue Bridge.

## 5. Using the Live Dashboard

Open path `/dashboard` on `127.0.0.1:8765` in your browser to:
- View a live auto-refreshing screenshot preview.
- Confirm current safety state (`DRY RUN`, `LIVE`, or `KILLED`).
- Toggle `dry_run`, trigger **Emergency Kill**, or **Reset Kill** with one click.
- Stream the latest 40 actions from `logs/actions.jsonl`.

## 6. Using Built-In Offline OCR & Click-by-Text

`Agent_GUI` uses Windows 11's native `Windows.Media.Ocr.OcrEngine` via PowerShell WinRT — no Tesseract install required.

- Read full text + word/line bounding boxes: `GET /eyes/ocr` or action `eyes.ocr`.
- Find screen coordinates for any word or phrase: `GET /eyes/find-text?query=Save` or action `eyes.find_text`.
- Click a matched label safely: `POST /hands/find-and-click` with `{"text": "Save"}` or action `hands.find_and_click`.

## 7. Enabling Local Browser Control (CDP)

Launch Brave, Chrome, or Edge with remote debugging enabled on loopback:

```powershell
& "C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe" --remote-debugging-port=9222
```

Then check connectivity via `GET /browser/status` or action `browser.status`.

## 8. Connecting to an MCP Client

Configure your local MCP client (e.g. Claude Code, Cline) to run:

```json
{
  "mcpServers": {
    "agent_gui": {
      "command": "C:\\Users\\kanak\\Music\\Agent_GUI\\.venv\\Scripts\\python.exe",
      "args": ["-m", "agent_gui.mcp_server"],
      "cwd": "C:\\Users\\kanak\\Music\\Agent_GUI"
    }
  }
}
```

## 9. Troubleshooting

| Issue | Cause | Fix |
|---|---|---|
| `[Errno 10048]` on port `8765` | Another `run_server.py` is already running | Close the old terminal, or find PID with `Get-NetTCPConnection -LocalPort 8765` and stop it |
| `eyes.windows` returns `[]` or mouse doesn't move | Started inside a background/sandboxed shell | Launch `run_server.py` from your normal desktop PowerShell |
| `Unable to connect to the remote server` | `run_server.py` is stopped | Start `run_server.py` in Tab 1 before calling `127.0.0.1:8765` |
| `browser.status` returns `connected: false` | Browser not launched with debug port | Start Brave/Chrome/Edge with `--remote-debugging-port=9222` |
| `media.*` reports `ffmpeg not found` | FFmpeg missing from `PATH` | Install FFmpeg (`winget install Gyan.FFmpeg`) and restart terminal |
| `dry_run` blocks actions | Safety default is active | Intentionally toggle `dry_run` to `false` only when ready for live actions |
