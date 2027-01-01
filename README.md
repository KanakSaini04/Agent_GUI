# Agent_GUI

Local-first **Eyes + Hands + Safety + FastAPI/MCP Bridge** for Windows 11 AI agents.
Built by **Kanak** — zero-cost, open-source, runs completely on your PC.

## Modules
- **Eyes (`agent_gui/eyes.py`)**: Fast screenshots (`mss`), active window info, Windows UI Automation element tree (`pywinauto`), and optional local OCR (`pytesseract`).
- **Hands (`agent_gui/hands.py`)**: Mouse move/click/double-click/right-click/drag/scroll, keyboard typing, hotkeys, and window focus (`pyautogui`).
- **Safety (`agent_gui/safety.py`)**: `dry_run` preview mode (ON by default), PyAutoGUI top-left corner fail-safe, `F12` kill-switch hotkey, screen bounds check, and JSONL action log (`logs/actions.jsonl`).
- **Bridge**:
  - **FastAPI REST Server (`run_server.py`)** at `127.0.0.1:8765`
  - **MCP Server (`agent_gui/mcp_server.py`)** over stdio for MCP-compatible AI agents.

## Setup (Windows PowerShell)
```powershell
cd C:\Users\kanak\Music\Agent_GUI
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## Run
```powershell
# Quick CLI test (safe dry-run by default)
.\.venv\Scripts\python.exe cli.py eyes window
.\.venv\Scripts\python.exe cli.py eyes elements --limit 20
.\.venv\Scripts\python.exe cli.py eyes capture

# Start local FastAPI server (open 127.0.0.1:8765/docs)
.\.venv\Scripts\python.exe run_server.py

# Start MCP stdio server
.\.venv\Scripts\python.exe -m agent_gui.mcp_server
```

## Safety
- `dry_run` starts **`true`** in `config.json`. Actions are validated and logged without touching your mouse or keyboard.
- Flip live control via `POST /safety/dry-run` (`{"enabled": false}`) or edit `config.json`.
- Press **`F12`** (or slam mouse to top-left corner `(0, 0)`) to trigger the emergency stop anytime.
