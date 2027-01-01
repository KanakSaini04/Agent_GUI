"""System utilities for Agent_GUI: clipboard, color picker, monitors, processes, stats, event logs, git, TTS, and screen diff."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path
from typing import Any

from .safety import SafetyGuard


def _run_ps(script: str, timeout: int = 20, env_extra: dict[str, str] | None = None) -> tuple[bool, str, str]:
    env = os.environ.copy()
    if env_extra:
        env.update(env_extra)
    wrapped = "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; " + script
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", wrapped],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
    )
    return proc.returncode == 0, proc.stdout or "", proc.stderr or ""


class SystemTools:
    """Zero-dependency Windows 11 desktop tools extending Eyes and Hands."""

    def __init__(self, safety: SafetyGuard) -> None:
        self.safety = safety

    # --- Clipboard ---
    def clipboard_get(self) -> dict[str, Any]:
        try:
            ok, out, err = _run_ps("Get-Clipboard -Raw")
            if not ok:
                return {"ok": False, "text": "", "error": err.strip()}
            return {"ok": True, "text": out}
        except Exception as exc:
            return {"ok": False, "text": "", "error": str(exc)}

    def clipboard_set(self, text: str) -> dict[str, Any]:
        params = {"length": len(text or "")}
        allowed, status = self.safety.check_allowed("clipboard_set", params)
        if not allowed:
            return {"executed": False, "status": status, "params": params}
        try:
            ok, _, err = _run_ps("Set-Clipboard -Value $env:AGENT_GUI_CLIP", env_extra={"AGENT_GUI_CLIP": text or ""})
            if not ok:
                self.safety.log_action("clipboard_set", params, executed=False, status="error", result={"error": err.strip()})
                return {"executed": False, "status": "error", "error": err.strip()}
            self.safety.log_action("clipboard_set", params, executed=True, status="ok")
            return {"executed": True, "status": "ok", "length": len(text or "")}
        except Exception as exc:
            return {"executed": False, "status": "error", "error": str(exc)}

    # --- Multi-Monitor & Pixel Inspector ---
    def list_monitors(self) -> dict[str, Any]:
        try:
            import mss

            with mss.mss() as sct:
                mons = []
                for idx, m in enumerate(sct.monitors):
                    mons.append(
                        {
                            "index": idx,
                            "is_virtual_all": idx == 0,
                            "left": int(m["left"]),
                            "top": int(m["top"]),
                            "width": int(m["width"]),
                            "height": int(m["height"]),
                        }
                    )
            return {"ok": True, "count": len(mons), "monitors": mons}
        except Exception as exc:
            return {"ok": False, "monitors": [], "error": str(exc)}

    def sample_pixel(self, x: int, y: int) -> dict[str, Any]:
        try:
            import mss

            xi, yi = int(x), int(y)
            with mss.mss() as sct:
                raw = sct.grab({"left": xi, "top": yi, "width": 1, "height": 1})
                b, g, r = raw.bgra[0], raw.bgra[1], raw.bgra[2]
            return {
                "ok": True,
                "x": xi,
                "y": yi,
                "rgb": [int(r), int(g), int(b)],
                "hex": f"#{int(r):02X}{int(g):02X}{int(b):02X}",
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    # --- Screen Diff ---
    def screen_diff(self, before_path: str, after_path: str) -> dict[str, Any]:
        try:
            from PIL import Image, ImageChops, ImageStat

            p1, p2 = Path(before_path), Path(after_path)
            if not p1.exists() or not p2.exists():
                return {"ok": False, "error": "One or both image files do not exist."}
            img1 = Image.open(p1).convert("RGB")
            img2 = Image.open(p2).convert("RGB")
            if img1.size != img2.size:
                img2 = img2.resize(img1.size)
            diff = ImageChops.difference(img1, img2)
            stat = ImageStat.Stat(diff)
            mean_diff = sum(stat.mean) / 3.0
            return {
                "ok": True,
                "mean_diff": round(mean_diff, 3),
                "changed": mean_diff > 0.5,
                "size": list(img1.size),
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    # --- Process & System Stats ---
    def list_processes(self, limit: int = 25, name_filter: str | None = None) -> dict[str, Any]:
        cap = max(1, min(int(limit), 100))
        flt = (name_filter or "").strip()
        ps = (
            "$procs = Get-Process | Sort-Object WorkingSet64 -Descending; "
            "if ($env:AGENT_GUI_PROC_FILTER) { $procs = $procs | Where-Object { $_.ProcessName -like ('*' + $env:AGENT_GUI_PROC_FILTER + '*') } }; "
            f"$procs | Select-Object -First {cap} Id, ProcessName, @{{N='MemoryMB';E={{[Math]::Round($_.WorkingSet64/1MB,1)}}}}, MainWindowTitle | ConvertTo-Json -Compress"
        )
        try:
            ok, out, err = _run_ps(ps, env_extra={"AGENT_GUI_PROC_FILTER": flt})
            if not ok:
                return {"ok": False, "processes": [], "error": err.strip()}
            raw = out.strip()
            items = json.loads(raw) if raw else []
            if isinstance(items, dict):
                items = [items]
            return {"ok": True, "count": len(items), "processes": items}
        except Exception as exc:
            return {"ok": False, "processes": [], "error": str(exc)}

    def kill_process(self, pid: int) -> dict[str, Any]:
        pid_i = int(pid)
        params = {"pid": pid_i}
        allowed, status = self.safety.check_allowed("kill_process", params)
        if not allowed:
            return {"executed": False, "status": status, "params": params}
        try:
            ok, _, err = _run_ps(f"Stop-Process -Id {pid_i} -Force -ErrorAction Stop")
            if not ok:
                self.safety.log_action("kill_process", params, executed=False, status="error", result={"error": err.strip()})
                return {"executed": False, "status": "error", "error": err.strip()}
            self.safety.log_action("kill_process", params, executed=True, status="ok")
            return {"executed": True, "status": "ok", "pid": pid_i}
        except Exception as exc:
            return {"executed": False, "status": "error", "error": str(exc)}

    def system_stats(self) -> dict[str, Any]:
        ps = (
            "$os = Get-CimInstance Win32_OperatingSystem; "
            "$cpu = (Get-CimInstance Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average; "
            "$total = [Math]::Round($os.TotalVisibleMemorySize / 1MB, 2); "
            "$free = [Math]::Round($os.FreePhysicalMemory / 1MB, 2); "
            "@{ cpu_percent = $cpu; ram_total_gb = $total; ram_used_gb = [Math]::Round($total - $free, 2); ram_free_gb = $free } | ConvertTo-Json -Compress"
        )
        try:
            ok, out, err = _run_ps(ps)
            if not ok:
                return {"ok": False, "error": err.strip()}
            return {"ok": True, **json.loads(out)}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    # --- Windows Event Logs ---
    def read_event_logs(self, log_name: str = "Application", level: str = "Error", limit: int = 15) -> dict[str, Any]:
        cap = max(1, min(int(limit), 50))
        lvl_map = {"critical": 1, "error": 2, "warning": 3, "information": 4}
        lvl_num = lvl_map.get((level or "error").strip().lower(), 2)
        safe_log = (log_name or "Application").strip()
        if safe_log not in ("Application", "System", "Setup"):
            return {"ok": False, "events": [], "error": "log_name must be Application, System, or Setup."}
        ps = (
            f"Get-WinEvent -FilterHashtable @{{LogName='{safe_log}'; Level={lvl_num}}} -MaxEvents {cap} -ErrorAction SilentlyContinue | "
            "Select-Object @{N='time';E={$_.TimeCreated.ToString('o')}}, Id, ProviderName, @{N='message';E={($_.Message -replace '\\s+',' ').Substring(0, [Math]::Min(240, $_.Message.Length))}} | "
            "ConvertTo-Json -Compress"
        )
        try:
            ok, out, err = _run_ps(ps)
            if not ok and err.strip():
                return {"ok": False, "events": [], "error": err.strip()}
            raw = out.strip()
            events = json.loads(raw) if raw else []
            if isinstance(events, dict):
                events = [events]
            return {"ok": True, "log_name": safe_log, "count": len(events), "events": events}
        except Exception as exc:
            return {"ok": False, "events": [], "error": str(exc)}

    # --- Read-Only Git Helper ---
    def git_status(self, repo_dir: str) -> dict[str, Any]:
        p = Path(repo_dir).expanduser().resolve()
        if not p.exists() or not p.is_dir():
            return {"ok": False, "error": f"Directory not found: {repo_dir}"}
        try:
            proc = subprocess.run(["git", "status", "-sb"], cwd=str(p), capture_output=True, text=True, timeout=15)
            if proc.returncode != 0:
                return {"ok": False, "error": (proc.stderr or proc.stdout).strip()}
            return {"ok": True, "repo": str(p), "status": proc.stdout.strip()}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    # --- Offline Windows TTS ---
    def speak(self, text: str) -> dict[str, Any]:
        msg = (text or "").strip()
        if not msg:
            return {"executed": False, "status": "error", "error": "Text cannot be empty."}
        params = {"length": len(msg)}
        allowed, status = self.safety.check_allowed("speak", params)
        if not allowed:
            return {"executed": False, "status": status, "params": params}
        ps = "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Speak($env:AGENT_GUI_SPEAK)"
        try:
            ok, _, err = _run_ps(ps, timeout=30, env_extra={"AGENT_GUI_SPEAK": msg[:500]})
            if not ok:
                return {"executed": False, "status": "error", "error": err.strip()}
            self.safety.log_action("speak", params, executed=True, status="ok")
            return {"executed": True, "status": "ok", "length": len(msg)}
        except Exception as exc:
            return {"executed": False, "status": "error", "error": str(exc)}
