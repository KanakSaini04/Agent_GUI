"""Launch Agent_GUI local FastAPI server."""

from __future__ import annotations

import uvicorn

from agent_gui.config import load_config


def main() -> None:
    cfg = load_config()
    host = str(cfg.get("host", "127.0.0.1"))
    port = int(cfg.get("port", 8765))
    uvicorn.run("agent_gui.server:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    main()
