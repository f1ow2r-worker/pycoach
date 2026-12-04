"""本地配置：API key、模型、参数。

配置文件在项目根目录的 config.toml，不进版本库、不上传。
"""

from __future__ import annotations

import tomllib
from pathlib import Path
from typing import Any

from . import paths

CONFIG_PATH: Path = paths.PROJECT_ROOT / "config.toml"

DEFAULTS: dict[str, Any] = {
    "api": {
        "base_url": "https://api.deepseek.com",
        "model": "deepseek-chat",
        "api_key": "",
        "max_tokens": 1400,
        "temperature": 0.3,
    }
}


def _merge(base: dict, override: dict) -> dict:
    out = {k: (dict(v) if isinstance(v, dict) else v) for k, v in base.items()}
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key].update(value)
        else:
            out[key] = value
    return out


def load() -> dict:
    if not CONFIG_PATH.exists():
        return _merge(DEFAULTS, {})
    try:
        with open(CONFIG_PATH, "rb") as handle:
            data = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError):
        return _merge(DEFAULTS, {})
    return _merge(DEFAULTS, data)


def _dump(data: dict) -> str:
    lines = ["# PyCoach 本地配置。这个文件里有你的 API key，别发给别人。", ""]
    for section, values in data.items():
        lines.append(f"[{section}]")
        for key, value in values.items():
            if isinstance(value, bool):
                rendered = "true" if value else "false"
            elif isinstance(value, (int, float)):
                rendered = str(value)
            else:
                escaped = str(value).replace("\\", "\\\\").replace('"', '\\"')
                rendered = f'"{escaped}"'
            lines.append(f"{key} = {rendered}")
        lines.append("")
    return "\n".join(lines)


def save(data: dict) -> None:
    CONFIG_PATH.write_text(_dump(_merge(DEFAULTS, data)), encoding="utf-8")


def update_api(**kwargs: Any) -> dict:
    data = load()
    data["api"].update({k: v for k, v in kwargs.items() if v is not None})
    save(data)
    return data


def masked(key: str) -> str:
    if not key:
        return ""
    if len(key) <= 10:
        return "****"
    return f"{key[:6]}…{key[-4:]}"
