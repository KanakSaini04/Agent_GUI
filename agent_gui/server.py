"""Local FastAPI REST bridge for Agent_GUI (Eyes, Hands, Safety, Logs)."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

from .bridge import FileQueueBridge
from .config import ensure_runtime_dirs, load_config
from .eyes import Eyes
from .hands import Hands
from .safety import SafetyGuard
from .terminal import TerminalTool

cfg = load_config()
ensure_runtime_dirs(cfg)
safety = SafetyGuard(cfg)
safety.start_kill_switch_listener()
eyes = Eyes(cfg)
hands = Hands(safety)
terminal = TerminalTool(safety)
bridge = FileQueueBridge(cfg, safety, eyes, hands, terminal)
bridge.start()

app = FastAPI(title="Agent_GUI Local Server", version="0.1.0")


class MoveReq(BaseModel):
    x: int
    y: int
    duration: float = 0.2


class ClickReq(BaseModel):
    x: int | None = None
    y: int | None = None
    button: str = "left"
    clicks: int = 1


class DragReq(BaseModel):
    x1: int
    y1: int
    x2: int
    y2: int
    duration: float = 0.4
    button: str = "left"


class ScrollReq(BaseModel):
    clicks: int
    x: int | None = None
    y: int | None = None


class TypeReq(BaseModel):
    text: str
    interval: float = 0.02


class HotkeyReq(BaseModel):
    keys: list[str]


class FocusReq(BaseModel):
    title_contains: str


class DryRunReq(BaseModel):
    enabled: bool


class FindClickReq(BaseModel):
    text: str
    button: str = "left"
    clicks: int = 1
    exact: bool = False
    match_index: int = 0


class TerminalRunReq(BaseModel):
    command: str
    shell: str = "powershell"
    cwd: str | None = None
    timeout: int = 30


class TerminalOpenReq(BaseModel):
    shell: str = "powershell"
    cwd: str | None = None
    command: str | None = None


@app.get("/health")
def health() -> dict[str, Any]:
    return {"ok": True, "project": "Agent_GUI", "safety": safety.status()}


@app.get("/eyes/screen-size")
def screen_size() -> dict[str, int]:
    return eyes.get_screen_size()


@app.get("/eyes/capture")
def capture(save: bool = True, base64: bool = False, max_width: int = 1280) -> dict[str, Any]:
    return eyes.capture_screen(save=save, return_base64=base64, max_width=max_width)


@app.get("/eyes/window")
def active_window() -> dict[str, Any]:
    return eyes.get_active_window()


@app.get("/eyes/windows")
def list_windows(limit: int = 30) -> list[dict[str, Any]]:
    return eyes.list_windows(limit=limit)


@app.get("/eyes/elements")
def ui_elements(limit: int = 80) -> dict[str, Any]:
    return eyes.list_ui_elements(limit=limit)


@app.get("/eyes/ocr")
def ocr(image_path: str | None = None) -> dict[str, Any]:
    return eyes.read_text_ocr(image_path=image_path)


@app.get("/eyes/find-text")
def find_text(query: str, image_path: str | None = None, exact: bool = False) -> dict[str, Any]:
    return eyes.find_text(query=query, image_path=image_path, exact=exact)


@app.post("/hands/move")
def move_mouse(req: MoveReq) -> dict[str, Any]:
    return hands.move_mouse(req.x, req.y, duration=req.duration)


@app.post("/hands/click")
def click(req: ClickReq) -> dict[str, Any]:
    return hands.click(x=req.x, y=req.y, button=req.button, clicks=req.clicks)


@app.post("/hands/find-and-click")
def find_and_click(req: FindClickReq) -> dict[str, Any]:
    found = eyes.find_text(query=req.text, exact=req.exact)
    if not found.get("ok"):
        return {"executed": False, "status": "ocr_error", "query": req.text, "error": found.get("error")}
    matches = found.get("matches", [])
    if not matches:
        return {"executed": False, "status": "not_found", "query": req.text, "match_count": 0}
    idx = max(0, min(req.match_index, len(matches) - 1))
    target = matches[idx]
    click_res = hands.click(x=target["center_x"], y=target["center_y"], button=req.button, clicks=req.clicks)
    return {
        **click_res,
        "query": req.text,
        "match_count": len(matches),
        "match_index": idx,
        "target": target,
    }


@app.post("/hands/drag")
def drag(req: DragReq) -> dict[str, Any]:
    return hands.drag(req.x1, req.y1, req.x2, req.y2, duration=req.duration, button=req.button)


@app.post("/hands/scroll")
def scroll(req: ScrollReq) -> dict[str, Any]:
    return hands.scroll(clicks=req.clicks, x=req.x, y=req.y)


@app.post("/hands/type")
def type_text(req: TypeReq) -> dict[str, Any]:
    return hands.type_text(text=req.text, interval=req.interval)


@app.post("/hands/hotkey")
def hotkey(req: HotkeyReq) -> dict[str, Any]:
    return hands.press_hotkey(keys=req.keys)


@app.post("/hands/focus")
def focus(req: FocusReq) -> dict[str, Any]:
    return hands.focus_window(title_contains=req.title_contains)


@app.post("/terminal/run")
def terminal_run(req: TerminalRunReq) -> dict[str, Any]:
    return terminal.run_command(req.command, shell=req.shell, cwd=req.cwd, timeout=req.timeout)


@app.post("/terminal/open")
def terminal_open(req: TerminalOpenReq) -> dict[str, Any]:
    return terminal.open_terminal(shell=req.shell, cwd=req.cwd, command=req.command)


@app.get("/safety/status")
def safety_status() -> dict[str, Any]:
    return safety.status()


@app.post("/safety/dry-run")
def set_dry_run(req: DryRunReq) -> dict[str, Any]:
    return safety.set_dry_run(req.enabled)


@app.post("/safety/kill")
def trigger_kill() -> dict[str, Any]:
    return safety.trigger_kill(reason="api")


@app.post("/safety/reset")
def reset_kill() -> dict[str, Any]:
    return safety.reset_kill()


@app.get("/logs")
def get_logs(limit: int = 50) -> list[dict[str, Any]]:
    return safety.read_logs(limit=limit)
