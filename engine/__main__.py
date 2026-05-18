from __future__ import annotations

import os
from pathlib import Path

import uvicorn

from engine.bootstrap import build_app_for_workspace


def main() -> None:
    workspace = Path(os.environ.get("RP_WORKSPACE", Path.cwd()))
    app = build_app_for_workspace(workspace=workspace)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")


if __name__ == "__main__":
    main()
