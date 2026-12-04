"""在独立进程里运行用户的 Python 文件，带超时和输入支持。"""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

from .diagnose import diagnose, timeout_result

DEFAULT_TIMEOUT = 5.0


def run_file(path: Path, stdin_text: str = "", timeout: float = DEFAULT_TIMEOUT) -> dict:
    """运行一个 .py 文件，返回结构化结果。"""
    if not path.exists():
        return {
            "ok": False,
            "duration_ms": 0,
            "stdout": "",
            "stderr": f"文件不存在：{path.name}",
            "diagnosis": {
                "kind": "missing",
                "line": None,
                "title": "文件不见了",
                "detail": "这个文件可能被删掉或者改名了。",
                "fix": "在左边重新新建一个文件。",
                "error_type": "",
                "raw": "",
                "snippet": "",
            },
        }

    source = path.read_text(encoding="utf-8", errors="replace")

    env = os.environ.copy()
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONSTARTUP", None)

    started = time.perf_counter()
    timed_out = False
    try:
        proc = subprocess.run(
            [sys.executable, "-X", "utf8", str(path)],
            input=(stdin_text or "").encode("utf-8"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            cwd=str(path.parent),
            env=env,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )
        stdout = proc.stdout.decode("utf-8", "replace")
        stderr = proc.stderr.decode("utf-8", "replace")
        returncode = proc.returncode
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        stdout = (exc.stdout or b"").decode("utf-8", "replace")
        stderr = (exc.stderr or b"").decode("utf-8", "replace")
        returncode = -9

    duration_ms = int((time.perf_counter() - started) * 1000)

    if timed_out:
        return {
            "ok": False,
            "duration_ms": duration_ms,
            "stdout": stdout,
            "stderr": stderr,
            "diagnosis": timeout_result(stdout),
        }

    diagnosis = None
    if returncode != 0:
        diagnosis = diagnose(stderr, path, source)

    return {
        "ok": returncode == 0,
        "duration_ms": duration_ms,
        "stdout": stdout,
        "stderr": stderr,
        "returncode": returncode,
        "diagnosis": diagnosis,
    }


def check_syntax(path: Path) -> dict:
    """只做语法检查，不执行用户代码。"""
    source = path.read_text(encoding="utf-8", errors="replace")
    try:
        compile(source, str(path), "exec")
    except SyntaxError as exc:
        return {"ok": False, "line": exc.lineno, "message": exc.msg, "text": (exc.text or "").strip()}
    return {"ok": True}
