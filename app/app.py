"""一周菜谱 Web 应用：只用 Python 标准库，无需安装依赖。

GET /              网页（static/index.html）
GET /api/recipes   全部 30 道菜谱（JSON，含中 / 英 / 德三种语言）
GET /api/info      当前处理请求的 Pod 名与版本（用来观察 k8s 负载均衡）
GET /healthz       健康检查
"""
import json
import os
import socket
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

BASE = Path(__file__).parent
PORT = int(os.environ.get("PORT", "8080"))
VERSION = os.environ.get("APP_VERSION", "v1")

RECIPES = json.loads((BASE / "recipes.json").read_text(encoding="utf-8"))
# 合并英文 / 德文翻译：每道菜多出 "en"、"de" 两个字段（name / ingredients / steps）
_TR = json.loads((BASE / "translations.json").read_text(encoding="utf-8"))
for _r in RECIPES:
    _r.update(_TR.get(str(_r["id"]), {}))
INDEX_HTML = (BASE / "static" / "index.html").read_bytes()


class Handler(BaseHTTPRequestHandler):
    def _send(self, code, body, content_type="application/json; charset=utf-8"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            self._send(200, INDEX_HTML, "text/html; charset=utf-8")
        elif path == "/api/recipes":
            self._send(200, RECIPES)
        elif path == "/api/info":
            self._send(200, {"pod": socket.gethostname(), "version": VERSION})
        elif path == "/healthz":
            self._send(200, {"status": "ok"})
        else:
            self._send(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        print(f"[{socket.gethostname()}] {fmt % args}", flush=True)


if __name__ == "__main__":
    print(f"recipe app listening on :{PORT}, version={VERSION}, recipes={len(RECIPES)}", flush=True)
    ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()
