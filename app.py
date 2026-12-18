"""Run this file in PyCharm. Only listens on the local computer."""

from pathlib import Path
import argparse
import sys
import os
import json
import threading
import webbrowser
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
if __name__ == "__main__":
    local_python = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if local_python.exists() and Path(sys.prefix).resolve() != (ROOT / ".venv").resolve():
        import subprocess

        raise SystemExit(
            subprocess.call(
                [str(local_python), "-B", str(Path(__file__).resolve()), *sys.argv[1:]], cwd=ROOT
            )
        )

from engine import analyze, SLOTS
from reader import recognize, MAX_CHARS

ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/hero.svg": ("hero.svg", "image/svg+xml"),
    "/mark.svg": ("mark.svg", "image/svg+xml"),
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def respond(self, code, payload, mime="application/json; charset=utf-8"):
        if not isinstance(payload, bytes):
            payload = json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' blob: data:; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
        )
        self.end_headers()
        try:
            self.wfile.write(payload)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass

    def local(self):
        port = self.server.server_port
        host = self.headers.get("Host", "")
        return host in (f"127.0.0.1:{port}", f"localhost:{port}") and self.headers.get("Origin") in (
            None,
            "http://" + host,
        )

    def do_GET(self):
        if not self.local():
            return self.respond(403, {})
        route = urlsplit(self.path).path
        if route == "/health":
            return self.respond(200, {"app": "refundlens-13"})
        if route not in ASSETS:
            return self.respond(404, {})
        f, mime = ASSETS[route]
        self.respond(200, (ROOT / "web" / f).read_bytes(), mime)

    def do_POST(self):
        if not self.local() or self.headers.get("X-RefundLens") != "local":
            return self.respond(403, {})
        if self.path not in ("/recognize", "/analyze"):
            return self.respond(404, {})
        try:
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= (16 * 1024 * 1024 if self.path == "/recognize" else 1500000):
                return self.respond(413, {"error": "文件过大或为空，请截取关键页面。"})
            raw = self.rfile.read(size)
            if self.path == "/recognize":
                try:
                    result = recognize(raw)
                except ImportError:
                    return self.respond(
                        503, {"error": "识别组件尚未安装，请使用一键启动程序，也可以粘贴文字。"}
                    )
                except Exception as exc:
                    msg = (
                        str(exc)
                        if type(exc) is ValueError and any("\u4e00" <= c <= "\u9fff" for c in str(exc))
                        else "无法读取，请使用清晰的 JPG、PNG、WebP 或未加密 PDF。"
                    )
                    return self.respond(422, {"error": msg})
            else:
                obj = json.loads(raw)
                if (
                    not isinstance(obj, dict)
                    or any(
                        not isinstance(obj.get(k, ""), str) or len(obj.get(k, "")) > MAX_CHARS
                        for k in SLOTS
                    )
                    or not isinstance(obj.get("manual", {}), dict)
                ):
                    raise ValueError("格式有误，单项内容请控制在 6 万字以内。")
                result = analyze(obj)
            self.respond(200, result)
        except (ValueError, TypeError, OverflowError) as exc:
            self.respond(400, {"error": str(exc)[:80]})
        except Exception:
            self.respond(500, {"error": "本次处理未完成，材料仍保留在当前页，请核对后重试。"})


def run():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8613)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    for port in range(args.port, args.port + 20):
        url = f"http://127.0.0.1:{port}/"
        try:
            server = ThreadingHTTPServer(("127.0.0.1", port), Handler)
            break
        except OSError:
            try:
                with urllib.request.urlopen(url + "health", timeout=0.7) as resp:
                    if json.load(resp).get("app") == "refundlens-13":
                        print("Already running: " + url)
                        if not args.no_browser:
                            webbrowser.open(url)
                        return
            except Exception:
                pass
    else:
        raise SystemExit("No local port available")
    print("RefundLens | " + url + "  (Ctrl+C to stop)", flush=True)
    if not args.no_browser:
        threading.Timer(0.45, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    run()
