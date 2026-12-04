"""路径与目录约定。

目录结构（项目根 `python学习，ai版`）：

    app/pycoach/          程序本体（不用管）
    我的代码/自由练习/     自由模式的文件
    我的代码/课程/         教学模式生成的文件
    docs/                 说明文档
"""

from __future__ import annotations

from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parents[1]          # app/pycoach -> app -> 项目根
WEB_ROOT = HERE / "web"
STATIC_ROOT = WEB_ROOT / "static"
VENDOR_ROOT = WEB_ROOT / "vendor"

CODE_ROOT = PROJECT_ROOT / "我的代码"
FREE_ROOT = CODE_ROOT / "自由练习"
COURSE_ROOT = CODE_ROOT / "课程"

ALLOWED_SUFFIXES = {".py", ".txt", ".md", ".json"}


def ensure_dirs() -> None:
    for directory in (CODE_ROOT, FREE_ROOT, COURSE_ROOT):
        directory.mkdir(parents=True, exist_ok=True)


def safe_path(relative: str) -> Path:
    """把前端传来的相对路径解析成绝对路径，并确保没有越界。"""
    cleaned = (relative or "").replace("\\", "/").strip().strip("/")
    if not cleaned:
        raise ValueError("路径不能为空")
    candidate = (CODE_ROOT / cleaned).resolve()
    root = CODE_ROOT.resolve()
    if candidate != root and root not in candidate.parents:
        raise ValueError("路径越界了")
    if candidate.suffix.lower() not in ALLOWED_SUFFIXES:
        raise ValueError(f"不支持的文件类型：{candidate.suffix}")
    return candidate


def relative(path: Path) -> str:
    return path.resolve().relative_to(CODE_ROOT.resolve()).as_posix()
