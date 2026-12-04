"""解析 AI 的协议输出，并把引用/改动校验到具体行号。

核心思路：不相信模型给的行号，只相信它逐字引用的原文。
引用能对上 → 算出真实行号；对不上 → 这一块降级，不给点击。
"""

from __future__ import annotations

import re

START_RE = re.compile(r"^\s*@@([A-Z]+)\s*$")
END_RE = re.compile(r"^\s*@@END\s*$")
WHY_RE = re.compile(r"^\s*(?:WHY|WHY:|原因)\s*[:：]\s*(.*)$", re.IGNORECASE)


def _new_block(kind: str) -> dict:
    return {"type": kind.lower(), "text": "", "code": "", "ops": [], "why": "", "options": []}


def parse(text: str) -> list[dict]:
    """把模型输出切成块。模型不守规矩时尽量兜底，不返回空。"""
    blocks: list[dict] = []
    current: dict | None = None
    buffer: list[str] = []
    outside: list[str] = []

    def flush() -> None:
        nonlocal current, buffer
        if current is None:
            return
        kind = current["type"]
        body = "\n".join(buffer).strip("\n")
        if kind == "text":
            current["text"] = body.strip()
        elif kind == "code":
            current["code"] = body.strip("\n")
        elif kind == "ref":
            current["code"] = body.rstrip()
        elif kind == "choice":
            raw = body.replace("／", "/").strip()
            current["options"] = [p.strip(" -•·\t") for p in re.split(r"[/\n]", raw) if p.strip(" -•·\t")]
        elif kind == "patch":
            ops = []
            why = ""
            for line in buffer:
                m = WHY_RE.match(line)
                if m:
                    why = m.group(1).strip()
                    continue
                if not line.strip():
                    continue
                marker = line[0]
                if marker == "+":
                    ops.append({"op": "+", "text": line[1:]})
                elif marker == "-":
                    ops.append({"op": "-", "text": line[1:]})
                elif marker == " ":
                    ops.append({"op": " ", "text": line[1:]})
                else:
                    ops.append({"op": " ", "text": line})
            current["ops"] = ops
            current["why"] = why
        if kind == "text" and not current["text"]:
            pass
        else:
            blocks.append(current)
        current = None
        buffer = []

    for raw_line in text.splitlines():
        line = raw_line.rstrip("\r")
        start = START_RE.match(line)
        if start and start.group(1).upper() != "END":
            flush()
            current = _new_block(start.group(1).upper())
            continue
        if END_RE.match(line):
            flush()
            continue
        if current is None:
            why = WHY_RE.match(line)
            if why and blocks and blocks[-1]["type"] == "patch" and not blocks[-1]["why"]:
                blocks[-1]["why"] = why.group(1).strip()
                continue
            outside.append(line)
        else:
            buffer.append(line)

    flush()

    stray = "\n".join(outside).strip()
    if stray:
        stray = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", stray).strip()
        if stray:
            blocks.insert(0, {"type": "text", "text": stray, "code": "", "ops": [], "why": "", "options": []})

    if not blocks and (text or "").strip():
        cleaned = re.sub(r"^```[a-zA-Z]*\s*|\s*```$", "", text.strip()).strip()
        blocks = [{"type": "text", "text": cleaned, "code": "", "ops": [], "why": "", "options": []}]

    return blocks


def _normalize(line: str) -> str:
    return line.rstrip()


def _normalize_loose(line: str) -> str:
    return line.strip()


def find_span(file_lines: list[str], quote_lines: list[str]) -> list[int]:
    """返回引用在文件里所有匹配的起始行号（0 基）。"""
    quote = [_normalize(q) for q in quote_lines if q.strip()]
    if not quote:
        return []
    exact: list[int] = []
    loose: list[int] = []
    n, m = len(file_lines), len(quote)
    for i in range(n - m + 1):
        window = file_lines[i:i + m]
        if all(_normalize(window[j]) == quote[j] for j in range(m)):
            exact.append(i)
        elif all(_normalize_loose(window[j]) == _normalize_loose(quote[j]) for j in range(m)):
            loose.append(i)
    return exact or loose


def _pick(spans: list[int], near: int) -> int:
    return min(spans, key=lambda start: abs(start - near))


def resolve_ref(block: dict, file_lines: list[str], cursor: int) -> dict:
    quote = block.get("code", "").splitlines()
    spans = find_span(file_lines, quote)
    if not spans:
        block.update({"ok": False, "start": None, "end": None, "count": 0})
        return block
    start = _pick(spans, cursor)
    block.update({
        "ok": True,
        "start": start + 1,
        "end": start + len([q for q in quote if q.strip()]),
        "count": len(spans),
    })
    return block


def resolve_patch(block: dict, file_lines: list[str], cursor: int) -> dict:
    ops = block.get("ops") or []
    anchor = [item for item in ops if item["op"] in (" ", "-")]
    if not anchor:
        block.update({"ok": False, "start": None, "end": None, "reason": "没有上下文行，无法定位"})
        return block

    anchor_lines = [item["text"] for item in anchor]
    spans = find_span(file_lines, anchor_lines)
    if not spans:
        block.update({"ok": False, "start": None, "end": None, "reason": "上下文和你的代码对不上（可能代码又改过了）"})
        return block

    start = _pick(spans, cursor)
    old_lines = file_lines[start:start + len(anchor)]

    new_lines: list[str] = []
    seen = 0
    for item in ops:
        if item["op"] == " ":
            source = old_lines[seen] if seen < len(old_lines) else item["text"]
            new_lines.append(source)
            seen += 1
        elif item["op"] == "-":
            seen += 1
        else:
            new_lines.append(item["text"])

    if new_lines == old_lines:
        block.update({"ok": False, "start": None, "end": None, "reason": "这段改动没有实际变化"})
        return block

    display: list[dict] = []
    seen_again = 0
    for item in ops:
        if item["op"] in (" ", "-"):
            source = old_lines[seen_again] if seen_again < len(old_lines) else item["text"]
            display.append({"op": item["op"], "text": source})
            seen_again += 1
        else:
            display.append({"op": "+", "text": item["text"]})

    block.update({
        "ok": True,
        "start": start + 1,
        "end": start + len(old_lines),
        "old_lines": old_lines,
        "new_lines": new_lines,
        "display": display,
        "count": len(spans),
    })
    return block


def resolve(blocks: list[dict], source: str, cursor_line: int) -> list[dict]:
    file_lines = source.splitlines()
    cursor = max(0, min(cursor_line - 1, max(len(file_lines) - 1, 0)))
    for block in blocks:
        if block["type"] == "ref":
            resolve_ref(block, file_lines, cursor)
        elif block["type"] == "patch":
            resolve_patch(block, file_lines, cursor)
    return blocks
