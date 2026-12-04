"""启动器：双击 启动.bat 之后真正干活的地方。

放在这里而不是写在 .bat 里，是因为 .bat 存中文会被命令行的编码搞坏；
Python 打印中文没问题。
"""

from __future__ import annotations

import os
import subprocess
import sys
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.chdir(HERE)
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))


def ensure_dependencies() -> None:
    try:
        import fastapi  # noqa: F401
        import uvicorn  # noqa: F401
        return
    except ImportError:
        pass

    print("第一次启动，需要先装两个依赖，大概十几秒，请稍等……")
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "fastapi", "uvicorn"],
        check=False,
    )


def main() -> int:
    ensure_dependencies()
    try:
        from pycoach.__main__ import main as run_app
        run_app()
    except KeyboardInterrupt:
        print("\n已停止。")
    except SystemExit:
        raise
    except Exception as exc:  # noqa: BLE001
        print("\n启动失败了，下面是具体的错误信息：\n")
        traceback.print_exc()
        print(f"\n错误：{exc}")
        try:
            input("\n按回车键关掉这个窗口……")
        except EOFError:
            pass
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
