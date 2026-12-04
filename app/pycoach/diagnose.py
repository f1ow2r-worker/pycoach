"""把 Python 的 traceback 翻译成「第几行、什么错、怎么改」。"""

from __future__ import annotations

import re
from pathlib import Path

from .errors_db import match_rule

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
FRAME_RE = re.compile(r'^\s*File "(?P<file>[^"]+)", line (?P<line>\d+)(?:, in (?P<func>.*))?$')
EXC_RE = re.compile(
    r"^(?P<type>[A-Za-z_][A-Za-z0-9_\.]*(?:Error|Exception|Interrupt|Exit|Warning|Iteration))"
    r"(?::\s?(?P<msg>.*))?$"
)
CARET_RE = re.compile(r"^\s*(?P<caret>[\^~]+)")

CN_PUNCT = "，。：；（）【】“”‘’！？、《》"
BAD_ASSIGN_IN_COND = re.compile(r"\b(if|elif|while)\b(?:(?![=!<>]=).)*?[^=!<>]=(?!=)")


class _Safe(dict):
    """format_map 用：遇到没提供的占位符，原样保留，不要炸。"""

    def __missing__(self, key: str) -> str:
        return "{" + key + "}"


def _line_at(source: str, lineno: int) -> str:
    lines = source.splitlines()
    if 1 <= lineno <= len(lines):
        return lines[lineno - 1]
    return ""


def _special_syntax(line_text: str) -> tuple[str, str, str] | None:
    """语法错误里最常见的两个坑，先于规则库判断。"""
    hits = sorted({ch for ch in line_text if ch in CN_PUNCT})
    if hits:
        shown = "、".join(f"「{ch}」" for ch in hits)
        return (
            "这里用了中文标点",
            f"这一行里有 {shown}，这是中文输入法打出来的。Python 只认英文标点。",
            "把输入法切成英文，重新打这一行的标点（冒号、逗号、括号、引号都要英文的）",
        )
    if BAD_ASSIGN_IN_COND.search(line_text):
        return (
            "判断条件里用了 = ，应该是 ==",
            "一个等号 `=` 是「赋值」（把右边放进左边），两个等号 `==` 才是「判断相不相等」。",
            "把 `=` 改成 `==`",
        )
    return None


def _find_exception(lines: list[str]) -> tuple[str, str, int] | None:
    for idx in range(len(lines) - 1, -1, -1):
        m = EXC_RE.match(lines[idx].strip())
        if m:
            return m.group("type"), (m.group("msg") or "").strip(), idx
    return None


def diagnose(stderr: str, target: Path, source: str) -> dict:
    """返回结构化的诊断结果；识别不了就返回兜底信息。"""
    clean = ANSI_RE.sub("", stderr or "").strip()
    result = {
        "kind": "runtime",
        "line": None,
        "column": None,
        "title": "程序出错了",
        "detail": "",
        "fix": "",
        "error_type": "",
        "raw": clean[-1200:],
        "snippet": "",
    }
    if not clean:
        return result

    lines = clean.splitlines()
    found = _find_exception(lines)
    if found is None:
        result["title"] = "程序异常退出"
        result["detail"] = "没有拿到标准的报错信息，下面是原始输出。"
        return result

    exc_type, exc_msg, exc_idx = found
    result["error_type"] = exc_type
    is_syntax = exc_type in {"SyntaxError", "IndentationError", "TabError"}

    # 找出出错位置：优先取「属于当前文件」的最后一帧
    line_no = None
    frame_idx = None
    fallback_frame = None
    for idx, raw in enumerate(lines):
        m = FRAME_RE.match(raw)
        if not m:
            continue
        fallback_frame = (int(m.group("line")), idx, m.group("file"))
        if Path(m.group("file")).name == target.name:
            line_no, frame_idx = int(m.group("line")), idx
    if line_no is None and fallback_frame:
        line_no, frame_idx, _ = fallback_frame

    column = None
    if line_no is not None:
        result["line"] = line_no
        snippet = _line_at(source, line_no)
        result["snippet"] = snippet

        if frame_idx is not None:
            for nxt in lines[frame_idx + 1: frame_idx + 4]:
                m = CARET_RE.match(nxt)
                if m:
                    column = m.start("caret")
                    break
        if is_syntax and frame_idx is not None and not snippet:
            # 语法错误时 traceback 里自带源码行
            candidate = lines[frame_idx + 1] if frame_idx + 1 < len(lines) else ""
            result["snippet"] = candidate.strip()
            snippet = result["snippet"]
        result["column"] = column

    # 语法类错误先做专项检查
    if is_syntax:
        special = _special_syntax(result["snippet"] or "")
        if special:
            result["kind"] = "syntax"
            result["title"], result["detail"], result["fix"] = special
            return result

    rule = match_rule(exc_type, exc_msg, result["snippet"])
    if rule:
        mapping: dict[str, str] = {}
        m = re.search(rule.pattern, exc_msg)
        if m:
            mapping.update({k: (v or "") for k, v in m.groupdict().items()})
        result["kind"] = "syntax" if is_syntax else "runtime"
        result["title"] = rule.title.format_map(_Safe(mapping))
        result["detail"] = rule.detail.format_map(_Safe(mapping))
        result["fix"] = rule.fix.format_map(_Safe(mapping))
        return result

    # 规则库没命中：给一个仍能看懂的兜底
    result["kind"] = "syntax" if is_syntax else "runtime"
    result["title"] = "程序在这里停住了"
    result["detail"] = f"{exc_type}: {exc_msg}" if exc_msg else exc_type
    result["fix"] = "对照下面标出的这一行，看看变量是不是你以为的那个值（可以临时加一行 print 看看）"
    return result


def timeout_result(stdout: str) -> dict:
    return {
        "kind": "timeout",
        "line": None,
        "column": None,
        "title": "程序跑了 5 秒还没结束",
        "detail": "最常见的原因是循环没有出口：`while` 里的条件一直成立，或者 `for` 里做了太多事。",
        "fix": "检查 while 循环里有没有改变条件的那一步；如果程序本身就是要跑很久，可以调大超时时间。",
        "error_type": "Timeout",
        "raw": stdout[-1200:],
        "snippet": "",
    }
