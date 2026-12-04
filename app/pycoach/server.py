"""本地 HTTP 服务：文件读写、运行、诊断、课程、AI。"""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import Body, FastAPI, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from . import __version__, config, course, paths, projects, sessions, stt
from .ai import client as ai_client
from .ai import context as ai_context
from .ai import prompts as ai_prompts
from .ai import protocol as ai_protocol
from .runner import check_syntax

app = FastAPI(title="PyCoach", docs_url=None, redoc_url=None)
paths.ensure_dirs()


class NoCacheStatic(StaticFiles):
    """本地应用，静态文件永远不缓存——否则改了代码浏览器还在跑旧的。"""

    async def get_response(self, path, scope):
        response = await super().get_response(path, scope)
        response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        return response


app.mount("/static", NoCacheStatic(directory=str(paths.STATIC_ROOT)), name="static")
app.mount("/vendor", StaticFiles(directory=str(paths.VENDOR_ROOT)), name="vendor")


def _rel(path: Path) -> str:
    return paths.relative(path)


def build_stamp() -> str:
    """前端静态文件的最新修改时间，用来判断浏览器里的版本是不是旧的。"""
    latest = 0.0
    for name in ("app.js", "style.css", "index.html"):
        target = paths.STATIC_ROOT / name
        if target.exists():
            latest = max(latest, target.stat().st_mtime)
    return str(int(latest))


@app.get("/")
def index() -> HTMLResponse:
    """返回页面，并把静态文件的地址钉上版本号。

    浏览器缓存很倔：光加 no-store 有时还是会拿旧的 app.js。
    把版本号写进 URL，文件一变地址就变，旧缓存永远不会被用上。
    """
    html = (paths.STATIC_ROOT / "index.html").read_text(encoding="utf-8")
    stamp = build_stamp()
    html = html.replace('src="/static/app.js"', f'src="/static/app.js?v={stamp}"')
    html = html.replace('href="/static/style.css"', f'href="/static/style.css?v={stamp}"')
    return HTMLResponse(
        html,
        headers={
            "Cache-Control": "no-store, no-cache, must-revalidate",
            "Pragma": "no-cache",
        },
    )


@app.get("/api/health")
def health() -> dict:
    return {
        "ok": True,
        "version": __version__,
        "build": build_stamp(),
        "project_root": str(paths.PROJECT_ROOT),
        "code_root": str(paths.CODE_ROOT),
    }


@app.get("/api/files")
def list_files() -> dict:
    files = []
    for path in sorted(paths.CODE_ROOT.rglob("*.py")):
        try:
            rel = _rel(path)
        except ValueError:
            continue
        stat = path.stat()
        parts = rel.split("/")
        files.append({
            "path": rel,
            "name": path.name,
            "group": parts[0] if len(parts) > 1 else "",
            "sub": "/".join(parts[1:-1]),
            "size": stat.st_size,
            "mtime": int(stat.st_mtime),
        })
    return {"files": files, "root": str(paths.CODE_ROOT)}


@app.get("/api/file")
def read_file(path: str) -> JSONResponse:
    try:
        target = paths.safe_path(path)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    if not target.exists():
        return JSONResponse({"error": "文件不存在"}, status_code=404)
    return JSONResponse({
        "path": _rel(target),
        "content": target.read_text(encoding="utf-8", errors="replace"),
        "mtime": int(target.stat().st_mtime),
    })


@app.post("/api/file")
def write_file(payload: dict = Body(...)) -> JSONResponse:
    try:
        target = paths.safe_path(payload.get("path", ""))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    content = payload.get("content", "")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8", newline="\n")
    return JSONResponse({"ok": True, "path": _rel(target), "mtime": int(target.stat().st_mtime)})


@app.post("/api/file/new")
def new_file(payload: dict = Body(...)) -> JSONResponse:
    try:
        target = paths.safe_path(payload.get("path", ""))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    if target.exists():
        return JSONResponse({"error": "同名文件已经存在了"}, status_code=409)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(payload.get("content", ""), encoding="utf-8", newline="\n")
    return JSONResponse({"ok": True, "path": _rel(target)})


@app.post("/api/file/delete")
def delete_file(payload: dict = Body(...)) -> JSONResponse:
    try:
        target = paths.safe_path(payload.get("path", ""))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    if target.exists():
        target.unlink()
    return JSONResponse({"ok": True})


@app.post("/api/check")
def check(payload: dict = Body(...)) -> JSONResponse:
    try:
        target = paths.safe_path(payload.get("path", ""))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    if "content" in payload:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload["content"], encoding="utf-8", newline="\n")
    return JSONResponse(check_syntax(target))


@app.post("/api/run")
def run(payload: dict = Body(...)) -> JSONResponse:
    """启动一次交互式运行，立刻返回 session_id，输出靠轮询拿。"""
    try:
        target = paths.safe_path(payload.get("path", ""))
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)

    if "content" in payload:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(payload["content"], encoding="utf-8", newline="\n")

    try:
        timeout = float(payload.get("timeout", 30))
    except (TypeError, ValueError):
        timeout = 30.0
    timeout = max(10.0, min(timeout, 300.0))

    source = target.read_text(encoding="utf-8", errors="replace")
    session = sessions.start(target, source, timeout)
    return JSONResponse({"session_id": session.id, "path": _rel(target)})


@app.get("/api/run/{session_id}")
def run_status(session_id: str) -> JSONResponse:
    session = sessions.get(session_id)
    if not session:
        return JSONResponse({"error": "这次运行已经不在了"}, status_code=404)
    return JSONResponse(session.snapshot())


@app.post("/api/run/{session_id}/input")
def run_input(session_id: str, payload: dict = Body(...)) -> JSONResponse:
    session = sessions.get(session_id)
    if not session:
        return JSONResponse({"error": "这次运行已经不在了"}, status_code=404)
    ok = session.send(str(payload.get("text", "")))
    return JSONResponse({"ok": ok})


@app.post("/api/run/{session_id}/stop")
def run_stop(session_id: str) -> JSONResponse:
    session = sessions.get(session_id)
    if not session:
        return JSONResponse({"error": "这次运行已经不在了"}, status_code=404)
    session.stop()
    return JSONResponse({"ok": True})


@app.get("/api/course")
def get_course() -> dict:
    return {"projects": course.public_view()}


@app.post("/api/course/reset")
def reset_course_project(payload: dict = Body(...)) -> JSONResponse:
    count = course.reset_project(payload.get("project_id", ""))
    if count is None:
        return JSONResponse({"error": "没有这个项目"}, status_code=404)
    return JSONResponse({"ok": True, "count": count})


@app.post("/api/course/open")
def open_step(payload: dict = Body(...)) -> JSONResponse:
    found = course.find_step(payload.get("step_id", ""))
    if not found:
        return JSONResponse({"error": "没有这一步"}, status_code=404)
    project, step = found
    target = course.ensure_step_file(step)
    return JSONResponse({
        "ok": True,
        "path": _rel(target),
        "step": {
            "id": step["id"],
            "title": step["title"],
            "goal": step["goal"],
            "hint": step["hint"],
            "project": project["title"],
        },
    })


# ---------------------------------------------------------------- 项目库


@app.get("/api/projects")
def list_projects() -> dict:
    return {"projects": projects.public_list()}


@app.post("/api/project/open")
def open_project(payload: dict = Body(...)) -> JSONResponse:
    data = projects.open_project(payload.get("id", ""))
    if not data:
        return JSONResponse({"error": "没有这个项目"}, status_code=404)
    return JSONResponse(data)


# ---------------------------------------------------------------- 语音


@app.get("/api/stt/status")
def stt_status() -> dict:
    return {
        "available": stt.available(),
        "model_ready": stt.model_ready(),
        "model_dir": str(stt.MODEL_DIR),
    }


@app.post("/api/stt")
async def stt_transcribe(request: Request) -> JSONResponse:
    data = await request.body()
    if len(data) < 1200:
        return JSONResponse({"error": "录音太短了，多说两个字"}, status_code=400)

    content_type = (request.headers.get("content-type") or "").lower()
    suffix = ".wav" if "wav" in content_type else ".webm"

    try:
        text = await run_in_threadpool(stt.transcribe, data, suffix)
    except Exception as exc:  # noqa: BLE001
        return JSONResponse({"error": f"识别失败了：{exc}"}, status_code=500)
    return JSONResponse({"text": text, "ok": True})


# ---------------------------------------------------------------- AI


@app.get("/api/settings")
def get_settings() -> dict:
    api = config.load()["api"]
    return {
        "api": {
            "base_url": api["base_url"],
            "model": api["model"],
            "has_key": bool(api["api_key"]),
            "key_masked": config.masked(api["api_key"]),
            "max_tokens": api["max_tokens"],
            "temperature": api["temperature"],
        }
    }


@app.post("/api/settings")
def set_settings(payload: dict = Body(...)) -> dict:
    api = payload.get("api") or {}
    allowed = {k: v for k, v in api.items() if k in {"base_url", "model", "api_key", "max_tokens", "temperature"}}
    config.update_api(**allowed)
    return get_settings()


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


@app.post("/api/chat")
async def chat(payload: dict = Body(...)) -> StreamingResponse:
    async def generator():
        try:
            content = payload.get("content") or ""
            cursor = int(payload.get("cursor") or 1)
            mode = payload.get("mode") or "learn"
            step_title = payload.get("step_title") or ""
            hint_level = int(payload.get("hint_level") or 1)
            question = payload.get("message") or ""
            history = payload.get("history") or []
            last_error = payload.get("last_error")

            context_text, meta = ai_context.build_context(
                path=payload.get("path") or "未命名.py",
                content=content,
                cursor_line=cursor,
                mode=mode,
                step_title=step_title,
                last_error=last_error,
            )
            messages = ai_context.build_messages(
                ai_prompts.build_system(mode, hint_level, step_title),
                context_text,
                history,
                question,
            )
            yield _sse("meta", {"context": meta})

            collected: list[str] = []
            async for piece in ai_client.stream_chat(config.load()["api"], messages):
                collected.append(piece)
                yield _sse("delta", {"text": piece})

            full = "".join(collected)
            blocks = ai_protocol.resolve(ai_protocol.parse(full), content, cursor)
            usage = {
                "prompt": ai_context.estimate_tokens(json.dumps(messages, ensure_ascii=False)),
                "completion": ai_context.estimate_tokens(full),
            }
            yield _sse("done", {"blocks": blocks, "raw": full, "usage": usage})
        except ai_client.AIError as exc:
            yield _sse("error", {"message": str(exc)})
        except Exception as exc:  # noqa: BLE001
            yield _sse("error", {"message": f"AI 调用出错了：{exc}"})

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
