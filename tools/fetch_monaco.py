"""下载 Monaco 编辑器的 AMD 版本到 web/vendor/monaco。

只取 npm 包里的 min/vs 目录，其余全部丢弃。
用法: python tools/fetch_monaco.py [版本号]
"""
from __future__ import annotations

import io
import json
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEST = ROOT / "app" / "pycoach" / "web" / "vendor" / "monaco"


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "pycoach/0.1"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def main() -> int:
    version = sys.argv[1] if len(sys.argv) > 1 else None
    if version is None:
        meta = fetch_json("https://registry.npmjs.org/monaco-editor/latest")
        version = meta["version"]
    else:
        meta = fetch_json(f"https://registry.npmjs.org/monaco-editor/{version}")

    tarball = meta["dist"]["tarball"]
    print(f"[1/3] monaco-editor {version}")
    print(f"      {tarball}")

    req = urllib.request.Request(tarball, headers={"User-Agent": "pycoach/0.1"})
    with urllib.request.urlopen(req, timeout=300) as r:
        blob = r.read()
    print(f"[2/3] 下载完成 {len(blob) / 1_048_576:.1f} MB")

    DEST.mkdir(parents=True, exist_ok=True)
    extracted = 0
    has_loader = False
    with tarfile.open(fileobj=io.BytesIO(blob), mode="r:gz") as tf:
        for member in tf.getmembers():
            if not member.isfile():
                continue
            name = member.name
            prefix = "package/min/vs/"
            if not name.startswith(prefix):
                continue
            rel = name[len(prefix):]
            if rel == "loader.js":
                has_loader = True
            target = DEST / "vs" / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            with tf.extractfile(member) as src, open(target, "wb") as out:
                out.write(src.read())
            extracted += 1

    print(f"[3/3] 解出 {extracted} 个文件 -> {DEST / 'vs'}")
    if not has_loader:
        print("!! 警告: 该版本没有 min/vs/loader.js，AMD 构建可能已移除")
        return 2
    print("OK: loader.js 存在，AMD 构建可用")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
