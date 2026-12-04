"""启动入口：`python -m pycoach`"""

from __future__ import annotations

import argparse
import socket
import threading
import time
import webbrowser

import uvicorn

from . import __version__, paths
from .server import app, build_stamp

BANNER = """
  ┌─────────────────────────────────────────────────┐
  │  PyCoach · 本地 Python 学习台                   │
  ├─────────────────────────────────────────────────┤
  │  网址   {url}
  │  代码   {root}
  │  版本   {version}
  │                                                 │
  │  关掉这个黑窗口，网站就停了。                   │
  └─────────────────────────────────────────────────┘
"""


def free_port(start: int = 8756) -> int:
    for port in range(start, start + 80):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                sock.bind(("127.0.0.1", port))
            except OSError:
                continue
            return port
    raise SystemExit("从 8756 开始找了 80 个端口都被占用了，请用 --port 指定一个。")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="pycoach", description="PyCoach 本地 Python 学习台")
    parser.add_argument("--port", type=int, default=0, help="指定端口，默认自动找一个空闲的")
    parser.add_argument("--no-browser", action="store_true", help="不要自动打开浏览器")
    args = parser.parse_args(argv)

    paths.ensure_dirs()
    port = args.port or free_port()
    url = f"http://127.0.0.1:{port}"

    print(BANNER.format(url=url, root=paths.CODE_ROOT, version=__version__))

    if not args.no_browser:
        # 带一个时间戳，强制浏览器开新页面，不会复用那个还在跑旧脚本的标签
        open_url = f"{url}/?t={build_stamp()}-{int(time.time())}"
        threading.Timer(1.2, lambda: webbrowser.open(open_url)).start()

    uvicorn.run(app, host="127.0.0.1", port=port, log_level="warning", access_log=False)


if __name__ == "__main__":
    main()
