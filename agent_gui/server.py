"""Local FastAPI REST bridge for Agent_GUI (Eyes, Hands, Safety, Logs)."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel

from .config import ensure_runtime_dirs, load_config
from .eyes import Eyes
from .hands import Hands
from .safety import SafetyGuard

cfg = load_config()
ensure_runtime_dirs(cfg)
safety = SafetyGuard(cfg)
safety.start_kill_switch_listener()
eyes = Eyes(cfg)
hands = Hands(safety)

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


@app.post("/hands/move")
def move_mouse(req: MoveReq) -> dict[str, Any]:
    return hands.move_mouse(req.x, req.y, duration=req.duration)


@app.post("/hands/click")
def click(req: ClickReq) -> dict[str, Any]:
    return hands.click(x=req.x, y=req.y, button=req.button, clicks=req.clicks)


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
