"""用 Chrome DevTools Protocol 驱动真实浏览器，验证前端交互链路。"""

import base64
import json
import subprocess
import tempfile
import time
import urllib.request

import websocket

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
APP_URL = "http://127.0.0.1:8765/"
PORT = 9222
SHOT = r"C:\Users\XIANG\Documents\deepseek-harness\default-workspace\_e2e.png"
REPORT = r"C:\Users\XIANG\Documents\deepseek-harness\default-workspace\_e2e_report.txt"

profile = tempfile.mkdtemp(prefix="pycoach-e2e-")
proc = subprocess.Popen(
    [CHROME, "--headless=new", "--disable-gpu", f"--remote-debugging-port={PORT}",
     "--window-size=1440,900", f"--user-data-dir={profile}", "about:blank"],
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
)


def wait_devtools(timeout=25):
    for _ in range(timeout * 10):
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json/version", timeout=1) as r:
                json.loads(r.read())
                return
        except Exception:
            time.sleep(0.2)
    raise RuntimeError("devtools 没起来")


wait_devtools()
tabs = json.load(urllib.request.urlopen(f"http://127.0.0.1:{PORT}/json"))
page = next(t for t in tabs if t["type"] == "page")
ws = websocket.create_connection(page["webSocketDebuggerUrl"], timeout=40)

counter = 0
events = []


def cdp(method, **params):
    global counter
    counter += 1
    ws.send(json.dumps({"id": counter, "method": method, "params": params}))
    while True:
        msg = json.loads(ws.recv())
        if msg.get("id") == counter:
            if "error" in msg:
                raise RuntimeError(msg["error"])
            return msg.get("result", {})
        if msg.get("method") in ("Runtime.exceptionThrown", "Log.entryAdded"):
            events.append(msg)


def js(expr):
    result = cdp("Runtime.evaluate", expression=expr, returnByValue=True, awaitPromise=True)
    return result.get("result", {}).get("value")


log = []
cdp("Page.enable")
cdp("Runtime.enable")
cdp("Log.enable")
cdp("Page.navigate", url=APP_URL)

for _ in range(120):
    if js("document.readyState === 'complete' && !!window.monaco"):
        break
    time.sleep(0.25)

time.sleep(0.8)
log.append(f"monaco mounted: {js('!!window.monaco && !!document.querySelector(\".monaco-editor\")')}")

# 顶栏那块可疑的小横条到底是什么
log.append("---- elements at (800,22) ----")
log.append(str(js(
    """
    (function(){
      return document.elementsFromPoint(800,22).map(function(e){
        var r = e.getBoundingClientRect();
        return e.tagName + '.' + (e.className || '') + ' [' + Math.round(r.left) + ',' + Math.round(r.top) + ' ' + Math.round(r.width) + 'x' + Math.round(r.height) + ']';
      }).join('\\n');
    })()
    """
)))

# 点第一个课程步骤，检查讲课条
js("document.querySelector('.step').click(); true")
time.sleep(1.2)
log.append("lesson-bar visible: " + str(js("!document.getElementById('lesson-bar').hidden")))
log.append("lesson-bar text: " + str(js("document.getElementById('lesson-bar').innerText")))

# 写入一段多行的、会报 TypeError 的代码
code = (
    'name = input("你叫什么？")\n'
    'age = 12\n'
    '\n'
    'print("你好，" + name)\n'
    'print("你明年 " + age + 1 + " 岁")\n'
)
js("monaco.editor.getModels()[0].setValue(" + json.dumps(code) + "); true")
time.sleep(0.5)
js('document.getElementById("stdin").value = "小明"; true')
js('document.getElementById("btn-run").click(); true')

diag_text = ""
for _ in range(80):
    diag_text = js('document.getElementById("diag").innerText')
    if diag_text:
        break
    time.sleep(0.25)

log.append("---- diag card ----")
log.append(diag_text or "(empty)")
log.append("---- meta ---- " + str(js('document.getElementById("output-meta").innerText')))
log.append("---- stdout ----")
log.append(str(js('document.getElementById("out-stdout").innerText')))

# 点“跳到第 N 行”，看编辑器光标落点
js("(function(){var b=document.querySelector('[data-jump]'); if(b) b.click(); return !!b;})()")
time.sleep(0.5)
log.append("cursor after jump: " + str(js(
    "JSON.stringify(monaco.editor.getEditors()[0].getPosition())"
)))

shot = cdp("Page.captureScreenshot", format="png")
with open(SHOT, "wb") as f:
    f.write(base64.b64decode(shot["data"]))

log.append("---- console events ----")
for ev in events[-10:]:
    log.append(json.dumps(ev, ensure_ascii=False)[:400])

with open(REPORT, "w", encoding="utf-8") as f:
    f.write("\n".join(str(x) for x in log))

ws.close()
proc.terminate()
print("done")
