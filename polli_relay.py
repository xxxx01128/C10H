#!/usr/bin/env python3
"""Pollinations 免费额度的本地中继（OpenAI 兼容）。

作用：把 Hermes 发往 /v1/chat/completions 的请求转发到
https://text.pollinations.ai/openai，并在本地处理两件免费额度带来的麻烦：

1. 免费层限制「每 45 秒 1 次回复」，因此所有上游请求串行排队，间隔 >=50s；
2. 同样的请求体命中本地缓存，重复调用不再消耗额度（重试/压缩用的
   summarizer 调用很容易重复）。

用法：
    python3 polli_relay.py --port 8787
    hermes chat --provider custom --base-url http://127.0.0.1:8787/v1
"""
import argparse
import hashlib
import json
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

UPSTREAM = os.environ.get("POLLI_UPSTREAM", "https://text.pollinations.ai/openai")
MIN_INTERVAL = float(os.environ.get("POLLI_MIN_INTERVAL", "52"))
MAX_WAIT = float(os.environ.get("POLLI_MAX_WAIT", "180"))

_lock = threading.Lock()
_last_call = 0.0
_cache = {}
_stats = {"upstream": 0, "cache_hit": 0, "throttled_s": 0.0, "errors": 0}


def _throttle() -> float:
    """阻塞到距上次上游调用 >= MIN_INTERVAL 秒，返回实际等待秒数。"""
    global _last_call
    waited = 0.0
    with _lock:
        now = time.time()
        gap = now - _last_call
        if gap < MIN_INTERVAL:
            waited = MIN_INTERVAL - gap
            time.sleep(waited)
        _last_call = time.time()
        _stats["throttled_s"] += waited
    return waited


def _upstream(body: bytes) -> bytes:
    req = urllib.request.Request(
        UPSTREAM,
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    deadline = time.time() + MAX_WAIT
    while True:
        _throttle()
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                _stats["upstream"] += 1
                return resp.read()
        except urllib.error.HTTPError as e:
            detail = e.read().decode("utf-8", "replace")
            # 402/429 = 免费额度排队中，等到下一窗口再试
            if e.code in (402, 429) and time.time() < deadline:
                time.sleep(8)
                continue
            _stats["errors"] += 1
            raise RuntimeError(f"HTTP {e.code}: {detail[:400]}") from None


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):  # 静默，避免污染 hermes 日志
        pass

    def _send(self, code: int, payload: dict):
        data = json.dumps(payload).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path.rstrip("/").endswith("/models"):
            self._send(200, {"object": "list", "data": [{"id": "openai", "object": "model"}, {"id": "gpt-oss-20b", "object": "model"}]})
            return
        if self.path.rstrip("/").endswith("/stats"):
            self._send(200, _stats)
            return
        self._send(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length)
        key = hashlib.sha256(body).hexdigest()
        if key in _cache:
            _stats["cache_hit"] += 1
            self._send(200, _cache[key])
            return
        try:
            raw = _upstream(body)
            payload = json.loads(raw)
        except Exception as exc:  # noqa: BLE001 - 中继把上游错误原样交给客户端
            self._send(502, {"error": {"message": str(exc), "type": "relay_error"}})
            return
        _cache[key] = payload
        self._send(200, payload)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8787)
    args = ap.parse_args()
    srv = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"relay listening on http://127.0.0.1:{args.port}/v1 (upstream={UPSTREAM}, gap={MIN_INTERVAL}s)", flush=True)
    srv.serve_forever()
