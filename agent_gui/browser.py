"""Local Browser Bridge for Agent_GUI (Chrome / Edge / Brave via DevTools HTTP API).

Zero-dependency stdlib client for listing tabs, opening URLs, and closing tabs on a
locally running Chromium browser started with `--remote-debugging-port=9222`.
Respects SafetyGuard for mutating browser actions (open/close).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from .safety import SafetyGuard

_BROWSER_CANDIDATES: dict[str, list[str]] = {
    "brave": [
        r"%ProgramFiles%\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"%ProgramFiles(x86)%\BraveSoftware\Brave-Browser\Application\brave.exe",
        r"%LocalAppData%\BraveSoftware\Brave-Browser\Application\brave.exe",
        "brave",
    ],
    "chrome": [
        r"%ProgramFiles%\Google\Chrome\Application\chrome.exe",
        r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe",
        r"%LocalAppData%\Google\Chrome\Application\chrome.exe",
        "chrome",
    ],
    "edge": [
        r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe",
        r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe",
        "msedge",
    ],
    "firefox": [
        r"%ProgramFiles%\Mozilla Firefox\firefox.exe",
        r"%ProgramFiles(x86)%\Mozilla Firefox\firefox.exe",
        "firefox",
    ],
}


class BrowserBridge:
    """Connects Agent_GUI to a local Chromium browser's remote debugging port."""

    def __init__(self, cfg: dict[str, Any], safety: SafetyGuard) -> None:
        b_cfg = cfg.get("browser", {})
        self.debug_host: str = str(b_cfg.get("debug_host", "127.0.0.1"))
        self.debug_port: int = int(b_cfg.get("debug_port", 9222))
        self.timeout_sec: float = float(b_cfg.get("timeout_sec", 5.0))
        self.priority: list[str] = [str(x).lower() for x in b_cfg.get("priority", ["brave", "chrome", "edge", "firefox"])]
        self.safety = safety

    def find_preferred_browser(self) -> tuple[str | None, str | None]:
        """Return (browser_name, executable_path) following configured priority."""
        for name in self.priority:
            for candidate in _BROWSER_CANDIDATES.get(name, [name]):
                expanded = os.path.expandvars(candidate)
                if Path(expanded).is_file():
                    return name, expanded
                found = shutil.which(expanded)
                if found:
                    return name, found
        return None, None

    def launch_browser(self, url: str | None = None, remote_debugging: bool = False) -> dict[str, Any]:
        """Launch the highest-priority installed browser (Brave -> Chrome -> Edge -> Firefox)."""
        name, exe = self.find_preferred_browser()
        if not name or not exe:
            return {"executed": False, "status": "error", "error": f"No supported browser found in priority: {self.priority}"}
        target = (url or "").strip() or None
        if target and not target.startswith(("http://", "https://")):
            return {"executed": False, "status": "error", "error": "URL must start with http:// or https://"}
        params = {"browser": name, "url": target, "remote_debugging": bool(remote_debugging)}
        allowed, status = self.safety.check_allowed("browser_launch", params)
        if not allowed:
            return {"executed": False, "status": status, "params": params}
        args = [exe]
        if remote_debugging and name in ("brave", "chrome", "edge"):
            args.append(f"--remote-debugging-port={self.debug_port}")
        if target:
            args.append(target)
        try:
            proc = subprocess.Popen(args)
            self.safety.log_action("browser_launch", params, executed=True, status="ok", result={"pid": proc.pid, "exe": exe})
            return {"executed": True, "status": "ok", "browser": name, "exe": exe, "pid": proc.pid}
        except Exception as exc:
            self.safety.log_action("browser_launch", params, executed=False, status="error", result={"error": str(exc)})
            return {"executed": False, "status": "error", "error": str(exc)}

    @property
    def base_url(self) -> str:
        return f"http://{self.debug_host}:{self.debug_port}"

    def _request_json(self, path: str, method: str = "GET") -> Any:
        url = f"{self.base_url}{path}"
        req = urllib.request.Request(url, method=method)
        with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        return json.loads(raw) if raw.strip() else {}

    def _request_text(self, path: str, method: str = "GET") -> str:
        url = f"{self.base_url}{path}"
        req = urllib.request.Request(url, method=method)
        with urllib.request.urlopen(req, timeout=self.timeout_sec) as resp:
            return resp.read().decode("utf-8", errors="replace")

    def status(self) -> dict[str, Any]:
        """Check whether a local Chromium browser remote-debugging endpoint is reachable."""
        try:
            info = self._request_json("/json/version")
            return {
                "ok": True,
                "connected": True,
                "endpoint": self.base_url,
                "browser": info.get("Browser"),
                "protocol_version": info.get("Protocol-Version"),
            }
        except Exception as exc:
            return {
                "ok": False,
                "connected": False,
                "endpoint": self.base_url,
                "error": str(exc),
                "hint": f"Start Brave/Chrome/Edge with --remote-debugging-port={self.debug_port}",
            }

    def list_tabs(self) -> dict[str, Any]:
        """List open page tabs with id, title, url, and type."""
        try:
            items = self._request_json("/json/list")
            tabs = [
                {
                    "id": t.get("id"),
                    "title": t.get("title"),
                    "url": t.get("url"),
                    "type": t.get("type"),
                }
                for t in (items or [])
                if t.get("type") == "page"
            ]
            return {"ok": True, "count": len(tabs), "tabs": tabs}
        except Exception as exc:
            return {
                "ok": False,
                "count": 0,
                "tabs": [],
                "error": str(exc),
                "hint": f"Start Brave/Chrome/Edge with --remote-debugging-port={self.debug_port}",
            }

    def open_url(self, url: str) -> dict[str, Any]:
        """Open a new browser tab at url (gated by SafetyGuard)."""
        target = (url or "").strip()
        if not target.startswith(("http://", "https://")):
            return {"executed": False, "status": "error", "error": "URL must start with http:// or https://"}
        params = {"url": target}
        allowed, status = self.safety.check_allowed("browser_open", params)
        if not allowed:
            return {"executed": False, "status": status, "params": params}
        try:
            encoded = urllib.parse.quote(target, safe="")
            data = self._request_json(f"/json/new?{encoded}", method="PUT")
            self.safety.log_action("browser_open", params, executed=True, status="ok", result={"id": data.get("id")})
            return {
                "executed": True,
                "status": "ok",
                "tab": {"id": data.get("id"), "title": data.get("title"), "url": data.get("url")},
            }
        except Exception as exc:
            self.safety.log_action("browser_open", params, executed=False, status="error", result={"error": str(exc)})
            return {"executed": False, "status": "error", "error": str(exc)}

    def close_tab(self, tab_id: str) -> dict[str, Any]:
        """Close an open browser tab by ID (gated by SafetyGuard)."""
        tid = (tab_id or "").strip()
        if not tid:
            return {"executed": False, "status": "error", "error": "tab_id cannot be empty."}
        params = {"tab_id": tid}
        allowed, status = self.safety.check_allowed("browser_close", params)
        if not allowed:
            return {"executed": False, "status": status, "params": params}
        try:
            encoded = urllib.parse.quote(tid, safe="")
            msg = self._request_text(f"/json/close/{encoded}", method="GET").strip()
            self.safety.log_action("browser_close", params, executed=True, status="ok", result={"response": msg})
            return {"executed": True, "status": "ok", "tab_id": tid, "response": msg}
        except Exception as exc:
            self.safety.log_action("browser_close", params, executed=False, status="error", result={"error": str(exc)})
            return {"executed": False, "status": "error", "error": str(exc)}
