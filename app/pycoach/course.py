"""课程逻辑（教学模式）。内容本身在 course_data.py。"""

from __future__ import annotations

from pathlib import Path

from . import paths
from .course_data import PROJECTS


def find_step(step_id: str) -> tuple[dict, dict] | None:
    for project in PROJECTS:
        for step in project["steps"]:
            if step["id"] == step_id:
                return project, step
    return None


def ensure_step_file(step: dict) -> Path:
    target = paths.CODE_ROOT / step["file"]
    if not target.exists():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(step["template"], encoding="utf-8")
    return target


def public_view() -> list[dict]:
    """给前端的课程结构（不含 template 正文，省流量）。"""
    out = []
    for project in PROJECTS:
        out.append({
            "id": project["id"],
            "title": project["title"],
            "subtitle": project["subtitle"],
            "why": project.get("why", ""),
            "steps": [
                {
                    "id": s["id"],
                    "title": s["title"],
                    "goal": s["goal"],
                    "hint": s["hint"],
                    "file": s["file"],
                    "exists": (paths.CODE_ROOT / s["file"]).exists(),
                }
                for s in project["steps"]
            ],
        })
    return out


def reset_project(project_id: str) -> int | None:
    """把某个项目的所有文件恢复成初始模板。返回恢复的步数。"""
    project = next((p for p in PROJECTS if p["id"] == project_id), None)
    if not project:
        return None
    count = 0
    for step in project["steps"]:
        target = paths.CODE_ROOT / step["file"]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(step["template"], encoding="utf-8")
        count += 1
    return count
