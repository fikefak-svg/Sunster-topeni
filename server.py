#!/usr/bin/env python3
"""Most pro topení Sunster – běží v Termuxu na starém telefonu (nebo na Raspberry Pi).

Jen standardní knihovna Pythonu, nic se neinstaluje.
- podává stránku index.html
- drží poslední stav topení, nastavení automatiky a frontu povelů
- stránka v Chrome na TOMHLE telefonu (http://localhost:8080/#most) je „most“:
  mluví s topením přes Bluetooth, posílá sem stav a bere si odsud povely
- hlavní telefon přes Tailscale otevře http://<tailscale-ip-starého-telefonu>:8080/

Spuštění:  python server.py            (port 8080)
           python server.py --port 8080 --token tajnykod
"""
import argparse
import json
import os
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
# Odkud se stahují aktualizace (tlačítko „Aktualizovat aplikaci“ na stránce).
UPDATE_BASE = os.environ.get("SUNSTER_UPDATE_URL",
                             "https://raw.githubusercontent.com/fikefak-svg/Sunster-topeni/main/")
UPDATE_FILES = ("index.html", "server.py")
CONFIG_FILE = os.path.join(HERE, "sunster-config.json")
BRIDGE_TIMEOUT = 15  # s bez zprávy od mostu = offline
POLL_WAIT = 20       # s, jak dlouho most čeká na povel (long-poll)

lock = threading.Condition()
STARTED = time.time()
data = {
    "state": None,
    "bridge_info": None,
    "bridge_seen": 0.0,
    "commands": [],
    "config": None,
    "alerts": [],
}
TOKEN = None


def load_config():
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            data["config"] = json.load(f)
    except (OSError, ValueError):
        data["config"] = None


def save_config():
    tmp = CONFIG_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data["config"], f)
    os.replace(tmp, CONFIG_FILE)


def notify_phone(title, msg, level="warn"):
    """Pošle upozornění přes ntfy.sh (zdarma), když je v nastavení zadané téma."""
    topic = ((data["config"] or {}).get("ntfy") or "").strip()
    if not topic:
        return
    def send():
        try:
            body = json.dumps({"topic": topic, "title": title, "message": msg, "tags": ["fire"],
                               "priority": 5 if level == "bad" else 4}).encode("utf-8")
            req = urllib.request.Request("https://ntfy.sh/", data=body, method="POST",
                                         headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=10).close()
        except OSError as e:
            print("ntfy selhalo:", e)
    threading.Thread(target=send, daemon=True).start()


def add_alert(a):
    a["t"] = time.time() * 1000
    data["alerts"] = (data["alerts"] + [a])[-20:]
    notify_phone(str(a.get("title", "Topení")), str(a.get("msg", "")), a.get("level", "warn"))


def watchdog():
    """Když se most (stránka na starém telefonu) odmlčí na 2 minuty, dát vědět."""
    warned = False
    while True:
        time.sleep(30)
        with lock:
            seen = data["bridge_seen"]
            if seen and time.time() - seen > 120 and not warned:
                warned = True
                add_alert({"key": "bridge", "level": "bad", "title": "Most je offline",
                           "msg": "Starý telefon u topení se 2 minuty neozval. Automatika neběží."})
            elif seen and time.time() - seen < BRIDGE_TIMEOUT:
                warned = False


MANIFEST = {
    "name": "Topení Sunster", "short_name": "Topení", "start_url": "./", "scope": "./",
    "display": "standalone", "background_color": "#15191d", "theme_color": "#15191d",
    "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any maskable"},
              {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any maskable"}],
}
_icons = {}


def make_icon(size):
    """Ikona bez knihoven: tmavé pozadí, oranžový oblouk jako na ovladači a plamínek uprostřed."""
    import math
    import struct
    import zlib
    if size in _icons:
        return _icons[size]
    c = size / 2
    rows = []
    for y in range(size):
        row = bytearray([0])
        for x in range(size):
            dx, dy = (x + .5 - c) / c, (y + .5 - c) / c
            r = math.hypot(dx, dy)
            ang = (math.degrees(math.atan2(dy, dx)) - 135) % 360
            col = (21, 25, 29)
            if 0.52 < r < 0.66 and ang <= 270:
                col = (239, 125, 50)
            else:
                # plamínek: kapka, špička nahoře, kulaté dno
                t = (dy + 0.5) / 0.85   # 0 = špička, 1 = dno
                if 0 < t < 1:
                    w = 0.30 * math.sin(math.pi * t) ** 0.8 * t ** 0.6
                    if abs(dx) < w:
                        col = (255, 200, 90) if abs(dx) < w * 0.45 and t > 0.45 else (239, 125, 50)
            row += bytes(col)
        rows.append(bytes(row))
    raw = zlib.compress(b"".join(rows), 9)
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 8, 2, 0, 0, 0)) + chunk(b"IDAT", raw) + chunk(b"IEND", b"")
    _icons[size] = png
    return png


def file_version(name):
    """Krátký otisk souboru, aby šlo poznat, jestli je nová verze."""
    import hashlib
    try:
        with open(os.path.join(HERE, name), "rb") as f:
            return hashlib.sha1(f.read()).hexdigest()[:8]
    except OSError:
        return None


def do_update():
    """Stáhne index.html a server.py z GitHubu, ověří je a uloží. Vrátí seznam změněných souborů."""
    fresh = {}
    for name in UPDATE_FILES:
        with urllib.request.urlopen(UPDATE_BASE + name + "?t=%d" % time.time(), timeout=30) as r:
            fresh[name] = r.read()
    if b"<!DOCTYPE html>" not in fresh["index.html"][:200]:
        raise ValueError("stažený index.html nevypadá jako stránka")
    compile(fresh["server.py"], "server.py", "exec")  # syntaktická kontrola před uložením
    changed = []
    for name, body in fresh.items():
        path = os.path.join(HERE, name)
        try:
            with open(path, "rb") as f:
                if f.read() == body:
                    continue
        except OSError:
            pass
        with open(path + ".new", "wb") as f:
            f.write(body)
        os.replace(path + ".new", path)
        changed.append(name)
    return changed


def restart_soon():
    def go():
        time.sleep(1.5)
        os.execv(sys.executable, [sys.executable] + sys.argv)
    threading.Thread(target=go, daemon=True).start()


def cfg_version(cfg):
    try:
        return float((cfg or {}).get("v", 0))
    except (TypeError, ValueError):
        return 0.0


class Handler(BaseHTTPRequestHandler):
    server_version = "SunsterBridge/1"

    def log_message(self, fmt, *args):  # tišší výpis: jen povely a chyby
        if "/api/command" in self.path or args and str(args[1]).startswith(("4", "5")):
            super().log_message(fmt, *args)

    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        if not TOKEN:
            return True
        if self.headers.get("X-Token") == TOKEN:
            return True
        self.send_json({"error": "unauthorized"}, 401)
        return False

    def read_json(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 100_000:
            raise ValueError("too large")
        return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            try:
                with open(os.path.join(HERE, "index.html"), "rb") as f:
                    body = f.read()
            except OSError:
                self.send_error(404, "index.html chybí vedle server.py")
                return
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if url.path in ("/manifest.json", "/icon-192.png", "/icon-512.png"):
            if url.path == "/manifest.json":
                body, ctype = json.dumps(MANIFEST).encode(), "application/manifest+json"
            else:
                body, ctype = make_icon(192 if "192" in url.path else 512), "image/png"
            self.send_response(200)
            self.send_header("Content-Type", ctype)
            self.send_header("Cache-Control", "max-age=86400")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if not url.path.startswith("/api/"):
            self.send_error(404)
            return
        if not self.authorized():
            return

        if url.path == "/api/version":
            out = {"index": file_version("index.html"), "server": file_version("server.py"),
                   "source": UPDATE_BASE, "started": STARTED * 1000}
            if "check=1" in (url.query or ""):
                import hashlib
                try:
                    for name, key in (("index.html", "latestIndex"), ("server.py", "latestServer")):
                        with urllib.request.urlopen(UPDATE_BASE + name + "?t=%d" % time.time(), timeout=15) as r:
                            out[key] = hashlib.sha1(r.read()).hexdigest()[:8]
                except OSError as e:
                    out["checkError"] = str(e)
            self.send_json(out)
            return

        if url.path == "/api/state":
            with lock:
                online = time.time() - data["bridge_seen"] < BRIDGE_TIMEOUT
                self.send_json({
                    "state": data["state"],
                    "config": data["config"],
                    "alerts": data["alerts"],
                    "bridge": {"online": online, "info": data["bridge_info"],
                               "lastSeen": data["bridge_seen"] * 1000},
                })
            return

        if url.path == "/api/bridge/poll":
            known = float(parse_qs(url.query).get("cfgv", ["0"])[0] or 0)
            deadline = time.time() + POLL_WAIT
            with lock:
                data["bridge_seen"] = time.time()
                while not data["commands"] and cfg_version(data["config"]) <= known:
                    left = deadline - time.time()
                    if left <= 0:
                        break
                    lock.wait(left)
                cmds, data["commands"] = data["commands"], []
                newer = cfg_version(data["config"]) > known
                data["bridge_seen"] = time.time()
                self.send_json({"commands": cmds, "config": data["config"] if newer else None})
            return

        self.send_error(404)

    def do_POST(self):
        url = urlparse(self.path)
        if not self.authorized():
            return
        try:
            body = self.read_json()
        except ValueError:
            self.send_json({"error": "bad json"}, 400)
            return

        if url.path == "/api/command":
            if body.get("action") not in ("power", "start", "mode", "level", "temperature", "refuel", "gauge"):
                self.send_json({"error": "unknown action"}, 400)
                return
            body["t"] = time.time()
            with lock:
                # staré povely (most byl offline) zahodit, ať topení nezačne samo za hodinu
                data["commands"] = [c for c in data["commands"] if time.time() - c["t"] < 60]
                data["commands"].append(body)
                lock.notify_all()
            self.send_json({"ok": True})
            return

        if url.path == "/api/config":
            with lock:
                if cfg_version(body) > cfg_version(data["config"]):
                    data["config"] = body
                    save_config()
                    lock.notify_all()
                self.send_json({"ok": True, "config": data["config"]})
            return

        if url.path == "/api/update":
            try:
                changed = do_update()
            except Exception as e:  # síť, GitHub, špatný soubor – nic se nepřepíše
                self.send_json({"ok": False, "error": str(e)}, 502)
                return
            self.send_json({"ok": True, "changed": changed})
            if "server.py" in changed:
                print("Aktualizováno, restartuji server…")
                restart_soon()
            return

        if url.path == "/api/test-alert":
            topic = ((data["config"] or {}).get("ntfy") or "").strip()
            with lock:
                add_alert({"key": "test", "level": "warn", "title": "Test upozornění",
                           "msg": "Když tohle vidíš v ntfy, upozornění fungují."})
            self.send_json({"ok": True, "ntfy": bool(topic)})
            return

        if url.path == "/api/alert":
            with lock:
                add_alert({k: body.get(k) for k in ("key", "level", "title", "msg")})
            self.send_json({"ok": True})
            return

        if url.path == "/api/bridge/state":
            with lock:
                data["bridge_seen"] = time.time()
                data["bridge_info"] = body.get("info")
                if body.get("state") is not None:
                    data["state"] = body["state"]
            self.send_json({"ok": True})
            return

        self.send_error(404)


def main():
    global TOKEN
    ap = argparse.ArgumentParser(description="Most pro topení Sunster")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--token", default=os.environ.get("SUNSTER_TOKEN"),
                    help="přístupový kód, který musí zadat i stránka (doporučeno)")
    args = ap.parse_args()
    TOKEN = args.token or None
    load_config()
    threading.Thread(target=watchdog, daemon=True).start()
    class QuietServer(ThreadingHTTPServer):
        daemon_threads = True

        def handle_error(self, request, client_address):
            # Telefon zavře spojení předčasně (přepnutí sítě, Tailscale, zavřená karta) – není to chyba.
            if isinstance(sys.exc_info()[1], (ConnectionResetError, BrokenPipeError, TimeoutError)):
                return
            super().handle_error(request, client_address)

    srv = QuietServer(("0.0.0.0", args.port), Handler)
    srv.daemon_threads = True
    print(f"Most běží na portu {args.port}. Na tomhle telefonu otevři v Chrome:")
    print(f"  http://localhost:{args.port}/#most")
    print("Na hlavním telefonu (s Tailscale) otevři http://<Tailscale IP tohoto telefonu>:%d/" % args.port)
    if not TOKEN:
        print("Pozor: bez --token může ovládat kdokoli ve stejné Wi-Fi.")
    srv.serve_forever()


if __name__ == "__main__":
    main()
