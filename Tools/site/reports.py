#!/usr/bin/env python3
"""Wildworks bug reports for playmint.tr/game: takes reports from the game, lists them for the admin.
Listens on localhost only; nginx puts basic auth in front of /game/admin."""
import html, json, os, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

FILE = os.environ.get("WW_REPORTS", "/var/lib/playmint-game/reports.jsonl")
MAX_BODY, PER_IP_PER_HOUR = 200_000, 20
recent = {}  # ip -> times of its reports in the last hour


def clean(body):
    """The stored form of a report, or None if it says nothing."""
    text = str(body.get("text", "")).strip()[:5000]
    info = body.get("info") if isinstance(body.get("info"), dict) else {}
    out = {"text": text, "info": {str(k)[:40]: str(v)[:400] for k, v in list(info.items())[:30]}}
    if body.get("log"):  # what the game wrote about its own stops (WWDiary.cpp)
        out["log"] = str(body["log"])[:80_000]
    return out if text else None


def allowed(ip, now):
    times = [t for t in recent.get(ip, []) if now - t < 3600]
    recent[ip] = times + [now]
    return len(times) < PER_IP_PER_HOUR


def page():
    rows = []
    if os.path.exists(FILE):
        with open(FILE, encoding="utf-8") as f:
            rows = [json.loads(line) for line in f if line.strip()]
    e = html.escape
    out = ["<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'>"
           "<title>Wildworks reports</title><style>body{font:15px/1.5 system-ui,sans-serif;margin:24px;background:#14181a;color:#e6e6e0}"
           "article{border:1px solid #333b3d;border-radius:6px;padding:14px 16px;margin:0 0 14px;background:#1b2022}"
           "time{color:#f0b84a}pre{white-space:pre-wrap;overflow-wrap:anywhere;font-size:13px}p{white-space:pre-wrap;margin:8px 0;font-size:17px}small{color:#9aa3a3;display:block;overflow-wrap:anywhere}</style>"
           f"<h1>Wildworks reports ({len(rows)})</h1>"]
    for r in reversed(rows):  # ponytail: whole file on one page; add paging/delete past a few thousand reports
        info = " · ".join(f"{e(k)}: {e(v)}" for k, v in r.get("info", {}).items())
        log = f"<details><summary>log</summary><pre>{e(r['log'])}</pre></details>" if r.get("log") else ""
        out.append(f"<article><time>{e(r.get('time', ''))}</time> <small>{e(r.get('ip', ''))}</small><p>{e(r['text'])}</p><small>{info}</small>{log}</article>")
    return "".join(out).encode()


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, body, kind="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0].rstrip("/") == "/game/admin":
            return self.reply(200, page(), "text/html")
        self.reply(404, b'{"ok":false}')

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        if self.path != "/game/api/report" or not 0 < length <= MAX_BODY:
            return self.reply(400, b'{"ok":false}')
        ip = self.headers.get("CF-Connecting-IP") or self.headers.get("X-Real-IP") or self.client_address[0]
        try:
            report = clean(json.loads(self.rfile.read(length)))
        except (ValueError, AttributeError):
            report = None
        if not report:
            return self.reply(400, b'{"ok":false}')
        if not allowed(ip, time.time()):
            return self.reply(429, b'{"ok":false}')
        report.update(time=time.strftime("%Y-%m-%d %H:%M:%S"), ip=ip)
        with open(FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(report, ensure_ascii=False) + "\n")
        self.reply(200, b'{"ok":true}')

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    import sys
    if "--check" in sys.argv:
        assert clean({"text": "  "}) is None and clean({"info": 3}) is None
        r = clean({"text": "x" * 9000, "info": {"gpu": "<b>", "n": 5}})
        assert len(r["text"]) == 5000 and r["info"] == {"gpu": "<b>", "n": "5"}
        assert all(allowed("a", 100.0) for _ in range(PER_IP_PER_HOUR)) and not allowed("a", 101.0) and allowed("b", 101.0)
        print("ok")
    else:
        os.makedirs(os.path.dirname(FILE), exist_ok=True)
        ThreadingHTTPServer(("127.0.0.1", 3311), Handler).serve_forever()
