# Security Policy

## Local-Only Design

Agent_GUI is designed strictly for **local, single-user Windows 11 desktop automation**:

- FastAPI binds to `127.0.0.1` by default — **do not** expose port `8765` to the public internet without adding authentication and TLS.
- Browser debugging (`127.0.0.1:9222`) must remain loopback-only.
- No cloud telemetry, analytics, or external uploads are performed by Agent_GUI.

## Defense-in-Depth Safety Controls

1. **`dry_run: true` by default** — Mutating actions (mouse, keyboard, terminal, clipboard write, process termination, TTS, browser open/close) are blocked until explicitly enabled.
2. **Global kill switch (`F12`)** — Immediately sets `killed = true` and blocks all further mutating actions across FastAPI, MCP, and the File-Queue Bridge.
3. **PyAutoGUI fail-safe** — Slamming the mouse to the top-left corner `(0, 0)` aborts cursor control.
4. **Input validation** — Explicit validation on shells (`powershell` / `cmd`), event log names (`Application` / `System` / `Setup`), URL schemes (`http://` / `https://`), and file paths.
5. **No shell interpolation for user text** — OCR paths, clipboard values, and TTS messages are passed via environment variables rather than interpolated into PowerShell strings.
6. **Audit trail** — All actions are appended as structured JSONL records to `logs/actions.jsonl`.

## Safe Operating Rules

- Keep `dry_run: true` when testing new scripts or connecting a new AI agent.
- Review terminal commands carefully before running in live mode.
- Never store API keys, passwords, or tokens in `config.json`, `logs/`, or `work/queue/`.
- Use `terminal.run` only in trusted project folders.

## Reporting a Vulnerability

If you find a security issue, open a private report with the repository maintainer (**Kanak Saini**) including reproduction steps and affected file/line details rather than posting exploit details publicly.
