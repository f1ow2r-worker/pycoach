"""本地语音识别：faster-whisper，完全离线，音频不出电脑。"""

from __future__ import annotations

import os
import tempfile
import threading
from pathlib import Path

from . import paths

MODEL_DIR = paths.PROJECT_ROOT / "app" / "models"
MODEL_SIZE = "small"

_model = None
_lock = threading.Lock()


def available() -> bool:
    try:
        import faster_whisper  # noqa: F401
        return True
    except Exception:  # noqa: BLE001
        return False


def get_model():
    """第一次调用会加载模型（约 10 秒），之后常驻内存。"""
    global _model
    with _lock:
        if _model is None:
            os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
            os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
            from faster_whisper import WhisperModel

            MODEL_DIR.mkdir(parents=True, exist_ok=True)
            _model = WhisperModel(
                MODEL_SIZE,
                device="cpu",
                compute_type="int8",
                download_root=str(MODEL_DIR),
            )
        return _model


def transcribe(data: bytes, suffix: str = ".webm") -> str:
    """把一段音频转成中文文字。"""
    model = get_model()

    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as handle:
        handle.write(data)
        name = handle.name

    try:
        segments, _info = model.transcribe(
            name,
            language="zh",
            vad_filter=True,
            initial_prompt="以下是普通话的句子，请加上标点。",
            beam_size=5,
        )
        return "".join(segment.text for segment in segments).strip()
    finally:
        try:
            os.unlink(name)
        except OSError:
            pass


def model_ready() -> bool:
    """模型文件是否已经在本地（避免第一次用的时候让用户干等）。"""
    return MODEL_DIR.exists() and any(MODEL_DIR.rglob("model.bin"))
