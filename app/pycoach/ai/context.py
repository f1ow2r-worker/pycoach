"""把「学生现在看到的东西」打包成给模型的上下文。

原则：让 AI 准确知道你在写什么，同时别把整个文件无脑塞进去。
超长时只发相关片段，并且明确告诉界面「这次只看了哪几行」。
"""

from __future__ import annotations

import re

CODE_BUDGET_TOKENS = 6000
HEAD_LINES = 30
WINDOW = 50


def estimate_tokens(text: str) -> int:
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    words = len(re.findall(r"[A-Za-z0-9_]{2,}", text))
    return cjk + words * 2 // 3 + 1


def _number(lines: list[str], offset: int = 0) -> str:
    return "\n".join(f"{offset + i + 1}| {line}" for i, line in enumerate(lines))


def build_code_block(content: str, anchor_line: int | None) -> tuple[str, dict]:
    lines = content.splitlines() or [""]
    total = len(lines)
    full = _number(lines)
    if estimate_tokens(full) <= CODE_BUDGET_TOKENS:
        return full, {"lines": f"1-{total}", "truncated": False, "total": total}

    anchor = max(1, min(anchor_line or 1, total)) - 1
    keep: set[int] = set(range(0, min(HEAD_LINES, total)))
    start = max(0, anchor - WINDOW)
    end = min(total, anchor + WINDOW)
    keep.update(range(start, end))

    pieces: list[str] = []
    shown: list[tuple[int, int]] = []
    previous = None
    for index in sorted(keep):
        if previous is not None and index != previous + 1:
            pieces.append("…（中间省略）")
        if previous is None or index != previous + 1:
            shown.append((index + 1, index + 1))
        else:
            shown[-1] = (shown[-1][0], index + 1)
        pieces.append(f"{index + 1}| {lines[index]}")
        previous = index

    spans = ", ".join(f"{a}-{b}" for a, b in shown)
    return "\n".join(pieces), {"lines": spans, "truncated": True, "total": total}


def build_context(
    *,
    path: str,
    content: str,
    cursor_line: int,
    mode: str,
    step_title: str,
    last_error: dict | None,
) -> tuple[str, dict]:
    anchor = cursor_line
    if last_error and last_error.get("line"):
        anchor = int(last_error["line"])
    code_text, meta = build_code_block(content, anchor)

    parts = [
        f"当前文件：{path}（共 {meta['total']} 行）",
        f"模式：{'教学模式' if mode == 'learn' else '自由模式'}" + (f" · 练习：{step_title}" if step_title else ""),
        f"光标在第 {cursor_line} 行",
        "",
        "--- 文件内容（左边的数字是行号，只是给你看的，引用时不要带）---",
        code_text,
        "--- 文件内容结束 ---",
    ]

    if last_error:
        parts.extend([
            "",
            f"他刚才运行时出错了，在第 {last_error.get('line') or '?'} 行：{last_error.get('title') or ''}",
        ])
        raw = (last_error.get("raw") or "").strip()
        if raw:
            parts.append("原始报错：")
            parts.append(raw[-800:])

    return "\n".join(parts), meta


def build_messages(system: str, context_text: str, history: list[dict], question: str) -> list[dict]:
    messages = [{"role": "system", "content": system}]
    for item in (history or [])[-6:]:
        role = item.get("role")
        text = (item.get("content") or "").strip()
        if role in ("user", "assistant") and text:
            messages.append({"role": role, "content": text[:1500]})
    messages.append({
        "role": "user",
        "content": f"{context_text}\n\n---\n\n我的问题：{question.strip() or '看看我这段代码，有什么问题或者可以改进的地方？'}",
    })
    return messages
