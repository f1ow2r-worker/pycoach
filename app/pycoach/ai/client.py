"""DeepSeek 的流式调用。"""

from __future__ import annotations

import json

import httpx


class AIError(RuntimeError):
    """把各种失败翻译成给人看的一句话。"""


def _explain(status: int, body: str) -> str:
    snippet = body[:300]
    if status == 401:
        return "API key 不对或已失效。到设置里重新填一个。"
    if status == 402:
        return "余额不足了。去 platform.deepseek.com 充一点，几块钱能用很久。"
    if status == 429:
        return "请求太频繁了，等几秒再问。"
    if status >= 500:
        return f"DeepSeek 服务器那边出问题了（{status}），过一会儿再试。"
    return f"请求失败（{status}）：{snippet}"


async def stream_chat(api: dict, messages: list[dict]):
    """异步生成器，逐块吐出文本。"""
    key = (api.get("api_key") or "").strip()
    if not key:
        raise AIError("还没有填 API key。点右上角「AI 助教」里的设置填一个。")

    base = (api.get("base_url") or "https://api.deepseek.com").rstrip("/")
    payload = {
        "model": api.get("model") or "deepseek-chat",
        "messages": messages,
        "stream": True,
        "temperature": float(api.get("temperature", 0.3)),
        "max_tokens": int(api.get("max_tokens", 1400)),
    }
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
    }

    timeout = httpx.Timeout(120.0, connect=20.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("POST", f"{base}/chat/completions", headers=headers, json=payload) as response:
                if response.status_code != 200:
                    body = (await response.aread()).decode("utf-8", "replace")
                    raise AIError(_explain(response.status_code, body))

                async for line in response.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                    except json.JSONDecodeError:
                        continue
                    choices = chunk.get("choices") or []
                    if not choices:
                        continue
                    delta = choices[0].get("delta") or {}
                    piece = delta.get("content")
                    if piece:
                        yield piece
    except httpx.ConnectError as exc:
        raise AIError("连不上 DeepSeek。检查一下网络。") from exc
    except httpx.TimeoutException as exc:
        raise AIError("等太久了，DeepSeek 没响应。再试一次？") from exc
