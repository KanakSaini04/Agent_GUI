"""MCP stdio server exposing Agent_GUI Eyes, Hands, and Safety tools to AI agents."""

from __future__ import annotations

from typing import Any

try:
    from mcp.server.mcpserver import MCPServer
except ImportError:  # mcp < 2.0 fallback
    from mcp.server.fastmcp import FastMCP as MCPServer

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

mcp = MCPServer("Agent_GUI")


@mcp.tool()
def screen_capture(save: bool = True, return_base64: bool = False, max_width: int = 1280) -> dict[str, Any]:
    """Capture the Windows desktop screen."""
    return eyes.capture_screen(save=save, return_base64=return_base64, max_width=max_width)


@mcp.tool()
def get_active_window() -> dict[str, Any]:
    """Get title and bounds of the active window."""
    return eyes.get_active_window()


@mcp.tool()
def list_ui_elements(limit: int = 80) -> dict[str, Any]:
    """List clickable UI Automation elements in the active window."""
    return eyes.list_ui_elements(limit=limit)


@mcp.tool()
def read_screen_ocr(image_path: str | None = None) -> dict[str, Any]:
    """Read visible screen text using optional local Tesseract OCR."""
    return eyes.read_text_ocr(image_path=image_path)


@mcp.tool()
def mouse_move(x: int, y: int, duration: float = 0.2) -> dict[str, Any]:
    """Move mouse cursor to (x, y). Respects dry_run and kill switch."""
    return hands.move_mouse(x, y, duration=duration)


@mcp.tool()
def mouse_click(x: int | None = None, y: int | None = None, button: str = "left", clicks: int = 1) -> dict[str, Any]:
    """Click mouse at (x, y) or current cursor position."""
    return hands.click(x=x, y=y, button=button, clicks=clicks)


@mcp.tool()
def mouse_drag(x1: int, y1: int, x2: int, y2: int, duration: float = 0.4) -> dict[str, Any]:
    """Drag mouse from (x1, y1) to (x2, y2)."""
    return hands.drag(x1, y1, x2, y2, duration=duration)


@mcp.tool()
def mouse_scroll(clicks: int, x: int | None = None, y: int | None = None) -> dict[str, Any]:
    """Scroll vertically (positive=up, negative=down)."""
    return hands.scroll(clicks=clicks, x=x, y=y)


@mcp.tool()
def type_text(text: str, interval: float = 0.02) -> dict[str, Any]:
    """Type text using the keyboard."""
    return hands.type_text(text=text, interval=interval)


@mcp.tool()
def press_hotkey(keys: list[str]) -> dict[str, Any]:
    """Press a key or hotkey combination, e.g. ['ctrl', 'c']."""
    return hands.press_hotkey(keys=keys)


@mcp.tool()
def focus_window(title_contains: str) -> dict[str, Any]:
    """Bring a window matching title_contains to the front."""
    return hands.focus_window(title_contains=title_contains)


@mcp.tool()
def safety_status() -> dict[str, Any]:
    """Check dry_run, kill-switch status, and action log location."""
    return safety.status()


@mcp.tool()
def set_dry_run(enabled: bool) -> dict[str, Any]:
    """Enable or disable dry_run preview mode."""
    return safety.set_dry_run(enabled)


@mcp.tool()
def get_action_log(limit: int = 30) -> list[dict[str, Any]]:
    """Read recent logged GUI actions."""
    return safety.read_logs(limit=limit)


if __name__ == "__main__":
    mcp.run()
