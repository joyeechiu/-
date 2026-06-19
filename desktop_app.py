import atexit
import os
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request
import webbrowser
from pathlib import Path


APP_NAME = "跨境电商 AI 客服助手"
CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent

    return Path(__file__).resolve().parent


def find_free_port(preferred: int) -> int:
    for port in range(preferred, preferred + 100):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port

    raise RuntimeError("没有找到可用端口")


def executable_command(root: Path, exe_name: str, script_name: str) -> list[str]:
    exe_path = root / exe_name
    if exe_path.exists():
        return [str(exe_path)]

    return [sys.executable, str(root / script_name)]


def wait_for_url(url: str, timeout: float = 45) -> None:
    deadline = time.time() + timeout
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.5) as response:
                if response.status < 500:
                    return
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
        time.sleep(0.5)

    raise RuntimeError(f"服务启动超时：{url}；最后错误：{last_error}")


def terminate_processes(processes: list[subprocess.Popen]) -> None:
    for process in processes:
        if process.poll() is None:
            process.terminate()

    deadline = time.time() + 6
    for process in processes:
        if process.poll() is not None:
            continue
        try:
            process.wait(timeout=max(0.1, deadline - time.time()))
        except subprocess.TimeoutExpired:
            process.kill()


def start_process(command: list[str], root: Path, env: dict[str, str]) -> subprocess.Popen:
    return subprocess.Popen(
        command,
        cwd=root,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=CREATE_NO_WINDOW,
    )


def main() -> int:
    root = app_root()
    backend_port = find_free_port(8020)
    app_url = f"http://127.0.0.1:{backend_port}"

    env = {
        **os.environ,
        "APP_ROOT": str(root),
        "STREAMLIT_BROWSER_GATHER_USAGE_STATS": "false",
    }

    processes: list[subprocess.Popen] = []
    atexit.register(lambda: terminate_processes(processes))

    try:
        processes.append(
            start_process(
                executable_command(root, "backend_server.exe", "backend_server.py")
                + ["--port", str(backend_port)],
                root,
                env,
            )
        )
        wait_for_url(f"{app_url}/health", timeout=30)

        try:
            import webview

            window = webview.create_window(APP_NAME, app_url, width=1280, height=820)
            webview.start()
            _ = window
        except Exception:
            webbrowser.open(app_url)
            while True:
                time.sleep(1)
    finally:
        terminate_processes(processes)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
