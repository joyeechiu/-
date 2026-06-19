import argparse
import os
from pathlib import Path

from streamlit.web import bootstrap


ROOT_DIR = Path(os.getenv("APP_ROOT", Path(__file__).resolve().parent))


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the AI support Streamlit frontend.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8501)
    parser.add_argument("--backend-port", type=int, default=8020)
    args = parser.parse_args()

    os.environ["APP_ROOT"] = str(ROOT_DIR)
    os.environ["API_URL"] = f"http://127.0.0.1:{args.backend_port}/chat"
    os.environ["STREAMLIT_BROWSER_GATHER_USAGE_STATS"] = "false"

    bootstrap.run(
        str(ROOT_DIR / "frontend" / "app.py"),
        False,
        [],
        {
            "server.address": args.host,
            "server.port": args.port,
            "server.headless": True,
            "browser.gatherUsageStats": False,
        },
    )


if __name__ == "__main__":
    main()
