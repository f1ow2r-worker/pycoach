"""交互式运行：程序边跑边出输出，用户可以随时往 stdin 打字。

和之前一次性喂 stdin 的区别：
- 用 `python -u` 启动，输出不缓冲，print 完立刻能看到
- 开子线程读 stdout/stderr，前端轮询拿增量
- 用户按回车 → 写进进程的 stdin → 程序里的 input() 就拿到了
- 有硬超时，也可以手动停
"""

from __future__ import annotations

import codecs
import os
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

from .diagnose import diagnose, timeout_result

DEFAULT_TIMEOUT = 30.0
_sessions: dict[str, "Session"] = {}
_lock = threading.Lock()


class Session:
    def __init__(self, path: Path, source: str, timeout: float = DEFAULT_TIMEOUT):
        self.id = uuid.uuid4().hex[:12]
        self.path = path
        self.source = source
        self.timeout = timeout
        self.started = time.time()
        self.last_input = time.time()
        self.out: list[str] = []
        self.err: list[str] = []
        self.lock = threading.Lock()
        self.timed_out = False
        self._diagnosis = None
        self._done_at = None

        env = os.environ.copy()
        env["PYTHONIOENCODING"] = "utf-8"
        env["PYTHONUTF8"] = "1"
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env.pop("PYTHONPATH", None)
        env.pop("PYTHONSTARTUP", None)

        self.proc = subprocess.Popen(
            [sys.executable, "-u", "-X", "utf8", str(path)],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            cwd=str(path.parent),
            env=env,
            bufsize=0,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
        )

        threading.Thread(target=self._pump, args=(self.proc.stdout, self.out), daemon=True).start()
        threading.Thread(target=self._pump, args=(self.proc.stderr, self.err), daemon=True).start()
        threading.Thread(target=self._watch, daemon=True).start()

    # ------------------------------------------------------------------ 内部

    def _pump(self, stream, sink: list[str]) -> None:
        """按块读，不等换行——否则 input("提示") 的提示文字要等用户输完才出现。"""
        decoder = codecs.getincrementaldecoder("utf-8")("replace")
        try:
            while True:
                try:
                    chunk = stream.read1(65536)
                except AttributeError:
                    chunk = stream.read(65536)
                if not chunk:
                    break
                text = decoder.decode(chunk)
                if text:
                    with self.lock:
                        sink.append(text)
            tail = decoder.decode(b"", True)
            if tail:
                with self.lock:
                    sink.append(tail)
        except (ValueError, OSError):
            pass
        finally:
            try:
                stream.close()
            except Exception:  # noqa: BLE001
                pass

    def _watch(self) -> None:
        while True:
            if self.proc.poll() is not None:
                break
            now = time.time()
            deadline = max(self.started + self.timeout, self.last_input + self.timeout)
            if now > deadline:
                self.timed_out = True
                kill_tree(self.proc.pid)
                try:
                    self.proc.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    pass
                break
            time.sleep(0.2)
        self._done_at = time.time()

    def _snapshot_text(self) -> tuple[str, str]:
        with self.lock:
            return "".join(self.out), "".join(self.err)

    # ------------------------------------------------------------------ 对外

    @property
    def running(self) -> bool:
        return self.proc.poll() is None

    def send(self, text: str) -> bool:
        if not self.running:
            return False
        try:
            if self.proc.stdin is None:
                return False
            self.proc.stdin.write((text + "\n").encode("utf-8"))
            self.proc.stdin.flush()
            self.last_input = time.time()
            return True
        except (BrokenPipeError, ValueError, OSError):
            return False

    def stop(self) -> None:
        kill_tree(self.proc.pid)

    def snapshot(self) -> dict:
        stdout, stderr = self._snapshot_text()
        running = self.running
        data = {
            "session_id": self.id,
            "running": running,
            "stdout": stdout,
            "stderr": stderr,
            "timed_out": self.timed_out,
            "duration_ms": int((time.time() - self.started) * 1000),
            "returncode": None if running else self.proc.returncode,
            "waiting_input": running and not stdout.endswith("\n") and bool(stdout.strip()[-80:]),
        }

        if running:
            return data

        if self.timed_out:
            data["diagnosis"] = timeout_result(stdout)
            return data

        code = self.proc.returncode
        data["ok"] = code == 0
        if code != 0:
            if self._diagnosis is None:
                self._diagnosis = diagnose(stderr, self.path, self.source)
            data["diagnosis"] = self._diagnosis
        return data


def kill_tree(pid: int) -> None:
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(pid)],
                capture_output=True,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        else:
            os.kill(pid, 9)
    except Exception:  # noqa: BLE001
        pass


def start(path: Path, source: str, timeout: float = DEFAULT_TIMEOUT) -> Session:
    session = Session(path, source, timeout)
    with _lock:
        _sessions[session.id] = session
        _cleanup()
    return session


def get(session_id: str) -> Session | None:
    with _lock:
        return _sessions.get(session_id)


def _cleanup() -> None:
    """已经结束超过 5 分钟的会话，从内存里清掉。"""
    now = time.time()
    for key, session in list(_sessions.items()):
        if session._done_at and now - session._done_at > 300:
            _sessions.pop(key, None)
