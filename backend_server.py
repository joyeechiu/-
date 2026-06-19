import argparse
import os
from pathlib import Path

import uvicorn

from backend.main import app


ROOT_DIR = Path(os.getenv("APP_ROOT", Path(__file__).resolve().parent))


def main() -> None:
    parser = argparse.ArgumentParser(description="Start the AI support backend service.")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8020)
    args = parser.parse_args()

    os.environ["APP_ROOT"] = str(ROOT_DIR)
    uvicorn.run(app, host=args.host, port=args.port, log_level="info")


if __name__ == "__main__":
    main()
