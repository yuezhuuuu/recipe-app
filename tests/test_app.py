"""菜谱应用的单元测试：只用 Python 标准库（unittest），CI 里不需要安装任何依赖。

本地运行（在 recipe-app 目录下）：
    python3 -m unittest discover -s tests -v
"""
import json
import sys
import threading
import unittest
import urllib.request
from collections import Counter
from http.server import ThreadingHTTPServer
from pathlib import Path

# 让测试可以 import app/app.py
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
import app  # noqa: E402

CUISINES = {"中餐", "韩餐", "法餐", "越南菜", "日本菜", "意大利菜"}
LEVELS = {"简单", "中等", "较难"}


class RecipeDataTest(unittest.TestCase):
    """数据检查：菜谱和翻译文件有没有写错。"""

    def test_has_30_recipes_with_unique_ids(self):
        ids = [r["id"] for r in app.RECIPES]
        self.assertEqual(len(ids), 30)
        self.assertEqual(len(set(ids)), 30, "id 不能重复")

    def test_five_recipes_per_cuisine(self):
        counts = Counter(r["cuisine"] for r in app.RECIPES)
        self.assertEqual(set(counts), CUISINES)
        for cuisine, n in counts.items():
            self.assertEqual(n, 5, f"{cuisine} 应该有 5 道菜")

    def test_required_fields(self):
        for r in app.RECIPES:
            with self.subTest(id=r["id"]):
                for field in ("name", "origin", "emoji", "time", "difficulty"):
                    self.assertTrue(r.get(field), f"缺少字段 {field}")
                self.assertIn(r["difficulty"], LEVELS)
                self.assertGreater(len(r["ingredients"]), 0)
                self.assertGreater(len(r["steps"]), 0)

    def test_translations_complete(self):
        """英文 / 德文翻译：每道菜都要有，并且食材、步骤条数和中文一致。"""
        for r in app.RECIPES:
            for lang in ("en", "de"):
                with self.subTest(id=r["id"], lang=lang):
                    tr = r.get(lang)
                    self.assertIsNotNone(tr, f"缺少 {lang} 翻译")
                    self.assertTrue(tr["name"])
                    self.assertEqual(len(tr["ingredients"]), len(r["ingredients"]))
                    self.assertEqual(len(tr["steps"]), len(r["steps"]))


class ApiTest(unittest.TestCase):
    """接口检查：在随机端口上真的启动服务器，再用 HTTP 请求它。"""

    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), app.Handler)  # 端口 0 = 让系统随便分一个空闲端口
        cls.base = f"http://127.0.0.1:{cls.server.server_address[1]}"
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def get(self, path):
        try:
            with urllib.request.urlopen(self.base + path, timeout=5) as resp:
                return resp.status, resp.headers.get("Content-Type", ""), resp.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers.get("Content-Type", ""), e.read()

    def test_healthz(self):
        status, _, body = self.get("/healthz")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body), {"status": "ok"})

    def test_index_page(self):
        status, ctype, body = self.get("/")
        self.assertEqual(status, 200)
        self.assertIn("text/html", ctype)
        self.assertIn(b"<html", body.lower())

    def test_recipes_api(self):
        status, ctype, body = self.get("/api/recipes")
        self.assertEqual(status, 200)
        self.assertIn("application/json", ctype)
        data = json.loads(body)
        self.assertEqual(len(data), 30)
        self.assertIn("en", data[0])
        self.assertIn("de", data[0])

    def test_info_api(self):
        status, _, body = self.get("/api/info")
        self.assertEqual(status, 200)
        info = json.loads(body)
        self.assertIn("pod", info)
        self.assertIn("version", info)

    def test_unknown_path_404(self):
        status, _, _ = self.get("/does-not-exist")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
