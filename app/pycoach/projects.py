"""项目库：完整可运行的小程序，按段标注。

分段规则来自源码里的注释行：
    # ─── 1. 先约好规则 ───
紧接着的注释行是这一段的说明。
"""

from __future__ import annotations

import re

from . import paths
from .projects_data import PROJECTS

SEG_RE = re.compile(r"^#\s*─+\s*(\d+)\.\s*(.+?)\s*─+\s*$")


def parse_segments(source: str) -> list[dict]:
    lines = source.splitlines()
    segments: list[dict] = []

    for index, line in enumerate(lines):
        match = SEG_RE.match(line)
        if not match:
            continue
        segments.append({
            "num": int(match.group(1)),
            "title": match.group(2).strip(),
            "start": index + 1,
            "end": len(lines),
            "note": "",
        })

    for order, segment in enumerate(segments):
        notes: list[str] = []
        cursor = segment["start"]          # 0 基，正好是标记行的下一行
        while cursor < len(lines):
            line = lines[cursor]
            if line.startswith("#") and not SEG_RE.match(line):
                notes.append(line.lstrip("#").strip())
                cursor += 1
            else:
                break
        segment["note"] = " ".join(part for part in notes if part)
        if order > 0:
            segments[order - 1]["end"] = segment["start"] - 1

    return segments


def find(project_id: str) -> dict | None:
    for project in PROJECTS:
        if project["id"] == project_id:
            return project
    return None


def ensure_file(project: dict):
    target = paths.CODE_ROOT / project["file"]
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(project["template"], encoding="utf-8")
    return target


def public_list() -> list[dict]:
    return [
        {
            "id": p["id"],
            "title": p["title"],
            "tagline": p["tagline"],
            "level": p["level"],
            "teaches": p["teaches"],
            "file": p["file"],
            "exists": (paths.CODE_ROOT / p["file"]).exists(),
        }
        for p in PROJECTS
    ]


def open_project(project_id: str) -> dict | None:
    project = find(project_id)
    if not project:
        return None
    target = ensure_file(project)
    source = target.read_text(encoding="utf-8")
    return {
        "id": project["id"],
        "title": project["title"],
        "tagline": project["tagline"],
        "teaches": project["teaches"],
        "path": paths.relative(target),
        "segments": parse_segments(source),
    }
