"""Start the local chat server (localhost only) and open the browser."""
import sys
import threading
import webbrowser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import uvicorn  # noqa: E402

if __name__ == "__main__":
    threading.Timer(2.5, lambda: webbrowser.open("http://127.0.0.1:8000")).start()
    uvicorn.run("backend.app.main:app", host="127.0.0.1", port=8000, log_level="info")
