#!/usr/bin/env python3
"""The Ugly Sweater Oracle — a gloriously tacky personal agent on a Fly.io Sprite.

What it does
------------
* Runs on a Fly.io Sprite (Sprites 2) and serves a public web page on the
  Sprite's `http` service (port 8080).
* Talks to GitHub through a **Sprites connector** gateway
  (`http://sprite.internal/v1/gateway/github/<connection-id>/...`). The GitHub
  credential never enters the Sprite.
* Reads the owner's GitHub profile + repos via the connector.
* Knits a one-of-a-kind ugly Christmas sweater (procedural SVG) from the
  visitor's recipient + message + tackiness level.
* Publishes the sweater as a GitHub issue ("card") on a public cardwall repo
  through the same connector, and reads the wall back live.

Only the Python standard library is used. No API keys, no pip installs, $0.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import deque
from datetime import datetime, timezone, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from sweater import knit

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
KST = timezone(timedelta(hours=9))

CONFIG = json.loads((BASE_DIR / "config.json").read_text(encoding="utf-8"))
GATEWAY = CONFIG["github_gateway"].rstrip("/")          # http://sprite.internal/v1/gateway/github/<id>
CONNECTION_ID = CONFIG.get("connector_id", GATEWAY.rsplit("/", 1)[-1])
CARDWALL_REPO = CONFIG["cardwall_repo"]                  # e.g. projunyoung0-dev/hackmas-ugly-sweater-cardwall
CODE_REPO = CONFIG.get("code_repo", "projunyoung0-dev/hackmas-ugly-sweater-oracle")
PUBLIC_URL = CONFIG.get("public_url", "https://hackmas-notes-callv.sprites.app")
SPRITE_NAME = CONFIG.get("sprite_name", "hackmas-notes")
DEADLINE = CONFIG.get("deadline", "2027-01-02T16:59:00+09:00")
CARD_LABEL = CONFIG.get("card_label", "ugly-sweater-card")

DATA_DIR = Path(os.environ.get("ORACLE_DATA_DIR", str(BASE_DIR / "data")))
DATA_DIR.mkdir(parents=True, exist_ok=True)
VISITS_FILE = DATA_DIR / "visits.json"

PORT = int(os.environ.get("PORT", "8080"))

# ---------------------------------------------------------------------------
# tiny in-process state
# ---------------------------------------------------------------------------
_lock = threading.Lock()
_gh_cache = {"t": 0.0, "data": None}
_cards_cache = {"t": 0.0, "data": None}
_per_ip_last: dict[str, float] = {}
_global_posts: deque[float] = deque()
TOTAL_CARD_CAP = 400
GLOBAL_PER_HOUR = 40
PER_IP_SECONDS = 15

T0 = time.time()


def now_iso() -> str:
    return datetime.now(KST).isoformat(timespec="seconds")


def load_visits() -> int:
    try:
        return int(json.loads(VISITS_FILE.read_text(encoding="utf-8")).get("count", 0))
    except Exception:
        return 0


def bump_visits() -> int:
    with _lock:
        n = load_visits() + 1
        try:
            VISITS_FILE.write_text(json.dumps({"count": n, "updated_at": now_iso()}), encoding="utf-8")
        except Exception:
            pass
        return n


def save_visits(n: int):
    with _lock:
        VISITS_FILE.write_text(json.dumps({"count": n, "updated_at": now_iso()}), encoding="utf-8")


# ---------------------------------------------------------------------------
# GitHub through the Sprites connector gateway  (no Authorization header!)
# ---------------------------------------------------------------------------
class GatewayError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status
        self.message = message


def gh(path: str, method: str = "GET", body: dict | None = None, timeout: float = 20.0):
    url = GATEWAY + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "ugly-sweater-oracle (Mujeok Notes)",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw.decode("utf-8")) if raw else None)
    except urllib.error.HTTPError as e:
        try:
            payload = e.read().decode("utf-8", "replace")[:400]
        except Exception:
            payload = ""
        msg = payload
        try:
            j = json.loads(payload)
            msg = j.get("message", payload)
        except Exception:
            pass
        raise GatewayError(e.code, f"GitHub gateway {e.code}: {msg}") from None
    except Exception as e:
        raise GatewayError(502, f"GitHub gateway unreachable: {e}") from None


def _age_days(iso: str | None) -> int | None:
    if not iso:
        return None
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return max(0, (datetime.now(timezone.utc) - dt).days)
    except Exception:
        return None


def fetch_github(force: bool = False) -> dict:
    now = time.time()
    if not force and _gh_cache["data"] and now - _gh_cache["t"] < 25:
        return _gh_cache["data"]
    started = time.time()
    status, user = gh("/user")
    status2, repos = gh("/user/repos?per_page=100&sort=updated&direction=desc&type=owner")
    public_repos = []
    for r in repos or []:
        if r.get("private"):
            continue
        public_repos.append({
            "name": r.get("name"),
            "full_name": r.get("full_name"),
            "description": (r.get("description") or "")[:140],
            "language": r.get("language"),
            "stars": r.get("stargazers_count", 0),
            "forks": r.get("forks_count", 0),
            "url": r.get("html_url"),
            "pushed_at": r.get("pushed_at"),
            "created_at": r.get("created_at"),
            "fork": bool(r.get("fork")),
        })
    public_repos.sort(key=lambda x: (x["pushed_at"] or ""), reverse=True)
    data = {
        "connected": True,
        "login": user.get("login"),
        "avatar_url": user.get("avatar_url"),
        "html_url": user.get("html_url"),
        "public_repos": user.get("public_repos", len(public_repos)),
        "followers": user.get("followers", 0),
        "following": user.get("following", 0),
        "created_at": user.get("created_at"),
        "account_age_days": _age_days(user.get("created_at")),
        "repos": public_repos[:8],
        "repos_count": len(public_repos),
        "total_stars": sum(r["stars"] for r in public_repos),
        "connector": {
            "provider": "github",
            "connection_id": CONNECTION_ID,
            "gateway": "sprite.internal/v1/gateway (Sprites gateway)",
            "scopes": CONFIG.get("scopes", "repo, read:org"),
            "key_on_sprite": False,
        },
        "latency_ms": int((time.time() - started) * 1000),
        "fetched_at": now_iso(),
    }
    _gh_cache["t"] = now
    _gh_cache["data"] = data
    return data


# ---------------------------------------------------------------------------
# cardwall (GitHub issues in CARDWALL_REPO, read + created through connector)
# ---------------------------------------------------------------------------
EXCERPT_RE = re.compile(r"^\s*>\s*(.+)$", re.M)


def _shape_issue(it: dict) -> dict:
    body = it.get("body") or ""
    m = EXCERPT_RE.search(body)
    msg = m.group(1).strip() if m else body.strip().replace("\n", " ")[:120]
    return {
        "number": it.get("number"),
        "title": it.get("title"),
        "url": it.get("html_url"),
        "state": it.get("state"),
        "created_at": it.get("created_at"),
        "author": (it.get("user") or {}).get("login"),
        "message": msg[:160],
        "body_excerpt": body[:400],
        "labels": [l.get("name") for l in (it.get("labels") or [])],
    }


def fetch_cards(force: bool = False) -> list[dict]:
    now = time.time()
    if not force and _cards_cache["data"] is not None and now - _cards_cache["t"] < 12:
        return _cards_cache["data"]
    _, issues = gh(f"/repos/{CARDWALL_REPO}/issues?state=all&per_page=30&sort=created&direction=desc")
    cards = []
    for it in issues or []:
        if "pull_request" in it:
            continue
        cards.append(_shape_issue(it))
    _cards_cache["t"] = now
    _cards_cache["data"] = cards
    return cards


def clean_text(s, maxlen: int) -> str:
    s = re.sub(r"[\x00-\x1f\x7f]+", " ", str(s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s[:maxlen]


def _client_ip(handler: BaseHTTPRequestHandler) -> str:
    for h in ("Fly-Client-IP", "X-Forwarded-For", "X-Real-IP"):
        v = handler.headers.get(h)
        if v:
            return v.split(",")[0].strip()
    return handler.client_address[0] if handler.client_address else "?"


def publish_card(recipient: str, message: str, level: int, knit_id: str, client_ip: str) -> dict:
    now = time.time()
    # --- tacky-but-real abuse guardrails -----------------------------------
    with _lock:
        while _global_posts and now - _global_posts[0] > 3600:
            _global_posts.popleft()
        if len(_global_posts) >= GLOBAL_PER_HOUR:
            raise GatewayError(429, "Easy, Santa! The elves hit the hourly card limit. Try again later.")
        last = _per_ip_last.get(client_ip, 0)
        if now - last < PER_IP_SECONDS:
            wait = int(PER_IP_SECONDS - (now - last)) + 1
            raise GatewayError(429, f"Whoa, slow down! One sweater every {PER_IP_SECONDS}s — wait {wait}s.")
        try:
            existing = fetch_cards(force=True)
        except GatewayError:
            existing = []
        if len(existing) >= TOTAL_CARD_CAP:
            raise GatewayError(429, "The cardwall is full! The elves need a bigger wall.")
        _per_ip_last[client_ip] = now
        _global_posts.append(now)

    lvl_label = {1: "MILD 🌶", 2: "TACKY 🎄🎄", 3: "CRIMINALLY TACKY 🎄🎄🎄", 4: "EGGNOG MODE ☠️"}.get(level, "TACKY")
    title = f"🧶 Ugly Sweater for {recipient} · #{knit_id[:6]}"
    body = (
        f"### 🧶 A gloriously tacky sweater for **{recipient}**\n\n"
        f"> {message}\n\n"
        f"| | |\n|---|---|\n"
        f"| Knit ID | `{knit_id}` |\n"
        f"| Tackiness level | {lvl_label} |\n"
        f"| Hand-knit by | [The Ugly Sweater Oracle]({PUBLIC_URL}) |\n"
        f"| Lives on | a Fly.io Sprite (`{SPRITE_NAME}`) |\n"
        f"| Read GitHub through | a Sprites connector (key never enters the Sprite) |\n\n"
        f"_This issue is a sweater card on the Ugly Sweater Cardwall. Knitted from a visitor's message — admire responsibly._"
    )
    status, issue = gh(f"/repos/{CARDWALL_REPO}/issues", method="POST",
                       body={"title": title, "body": body, "labels": [CARD_LABEL]})
    _cards_cache["t"] = 0.0
    _cards_cache["data"] = None
    return {
        "ok": True,
        "number": issue.get("number"),
        "title": issue.get("title"),
        "url": issue.get("html_url"),
        "created_at": issue.get("created_at"),
    }


# ---------------------------------------------------------------------------
# HTTP handler
# ---------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    server_version = "UglySweaterOracle/1.0"
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        sys.stderr.write("[%s] %s\n" % (now_iso(), fmt % args))

    # -- helpers --------------------------------------------------------------
    def _send(self, status: int, body: bytes, ctype: str, extra: dict | None = None):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Access-Control-Allow-Origin", "*")
        if extra:
            for k, v in extra.items():
                self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except BrokenPipeError:
            pass

    def _json(self, status: int, obj):
        self._send(status, json.dumps(obj, ensure_ascii=False).encode("utf-8"),
                   "application/json; charset=utf-8")

    def _read_json(self, limit: int = 8192) -> dict:
        try:
            ln = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            ln = 0
        if ln <= 0 or ln > limit:
            return {}
        raw = self.rfile.read(ln)
        try:
            return json.loads(raw.decode("utf-8"))
        except Exception:
            return {}

    # -- GET ------------------------------------------------------------------
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path in ("/", "/index.html"):
            return self._serve_static("index.html", "text/html; charset=utf-8")

        if path.startswith("/static/"):
            name = path[len("/static/"):]
            if "/" in name or ".." in name or not name:
                return self._json(404, {"ok": False, "error": "not found"})
            ctype = {
                ".html": "text/html; charset=utf-8",
                ".css": "text/css; charset=utf-8",
                ".js": "application/javascript; charset=utf-8",
                ".svg": "image/svg+xml",
                ".png": "image/png",
                ".json": "application/json",
                ".ico": "image/x-icon",
            }.get(os.path.splitext(name)[1].lower(), "application/octet-stream")
            return self._serve_static(name, ctype)

        if path == "/favicon.ico":
            return self._send(204, b"", "image/x-icon")

        if path == "/api/healthz":
            return self._json(200, {"ok": True, "service": "ugly-sweater-oracle",
                                    "uptime_s": int(time.time() - T0), "time": now_iso()})

        if path == "/api/state":
            out = {
                "ok": True,
                "agent": {
                    "name": "The Ugly Sweater Oracle",
                    "sprite": SPRITE_NAME,
                    "public_url": PUBLIC_URL,
                    "code_repo": CODE_REPO,
                    "cardwall_repo": CARDWALL_REPO,
                    "deadline": DEADLINE,
                    "built_for": "Fly.io Hack-mas 2026 · Ugliest Sweater Award entry",
                },
                "connector": {
                    "provider": "github",
                    "connection_id": CONNECTION_ID,
                    "gateway": "sprite.internal/v1/gateway (Sprites gateway)",
                    "scopes": CONFIG.get("scopes", "repo, read:org"),
                    "key_on_sprite": False,
                },
                "visits": load_visits(),
                "server_time": now_iso(),
                "uptime_s": int(time.time() - T0),
            }
            try:
                out["github"] = fetch_github()
                out["cards_count"] = len(fetch_cards())
            except GatewayError as e:
                out["github"] = {"connected": False, "error": e.message}
                out["cards_count"] = None
            return self._json(200, out)

        if path == "/api/github":
            try:
                data = fetch_github(force=True)
                return self._json(200, {"ok": True, "github": data})
            except GatewayError as e:
                return self._json(502, {"ok": False, "error": e.message})

        if path == "/api/cards":
            try:
                cards = fetch_cards(force=True)
                return self._json(200, {"ok": True, "cards": cards, "repo": CARDWALL_REPO})
            except GatewayError as e:
                return self._json(502, {"ok": False, "error": e.message})

        if path == "/api/sample":
            # quick SVG preview: /api/sample?name=SANTA&msg=HO%20HO&level=3
            q = urllib.parse.parse_qs(parsed.query)
            rec = clean_text(q.get("name", ["SANTA"])[0], 24) or "SANTA"
            msg = clean_text(q.get("msg", ["HO HO HO"])[0], 120) or "HO HO HO"
            try:
                lvl = max(1, min(4, int(q.get("level", ["3"])[0])))
            except ValueError:
                lvl = 3
            gh_short = {"login": "projunyoung0-dev", "public_repos": 8, "followers": 0, "total_stars": 0}
            r = knit(rec, msg, lvl, gh_short)
            return self._send(200, r["svg"].encode("utf-8"), "image/svg+xml; charset=utf-8")

        return self._json(404, {"ok": False, "error": "not found"})

    def _serve_static(self, name: str, ctype: str):
        f = STATIC_DIR / name
        if not f.is_file():
            return self._json(404, {"ok": False, "error": "not found"})
        body = f.read_bytes()
        self._send(200, body, ctype)

    # -- POST -----------------------------------------------------------------
    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        try:
            if path == "/api/visit":
                n = bump_visits()
                return self._json(200, {"ok": True, "visits": n})

            if path == "/api/knit":
                body = self._read_json()
                recipient = clean_text(body.get("recipient"), 24) or "SANTA"
                message = clean_text(body.get("message"), 120) or "HO HO HO"
                try:
                    level = max(1, min(4, int(body.get("level", 2))))
                except (TypeError, ValueError):
                    level = 2
                # the agent reads GitHub through the connector first (graceful if it fails)
                gh_short = {}
                log = []
                try:
                    g = fetch_github()
                    gh_short = {"login": g["login"], "public_repos": g["public_repos"],
                                "followers": g["followers"], "total_stars": g["total_stars"]}
                    log.append(f"🔌 gateway → GitHub GET /user → 200 OK (login={g['login']}, "
                               f"repos={g['public_repos']}, followers={g['followers']}, {g['latency_ms']}ms)")
                except GatewayError as e:
                    log.append(f"⚠️ gateway → GitHub failed: {e.message}")
                r = knit(recipient, message, level, gh_short)
                st = r["stats"]
                log += [
                    f"🧠 plan: read GitHub via connector → knit → hang on wall",
                    f"🧵 palette ({level}/4 {r['level_label']}): " + " ".join(st["palette"]),
                    f"🧶 knitting {st['stitches']} stitches · motifs: {', '.join(st['motifs'])}",
                    f"🪡 stitching '{st['name_text']}' + '{' / '.join(st['chest_lines'])}'",
                    f"✨ adding 26 unnecessary sparkles (for tackiness)",
                    f"✅ sweater ready · knit #{r['knit_id']}",
                ]
                try:
                    cards = fetch_cards()
                    log.append(f"🖼️ wall check: {len(cards)} sweater card(s) on GitHub right now")
                except GatewayError:
                    pass
                return self._json(200, {
                    "ok": True,
                    "knit_id": r["knit_id"],
                    "seed": r["seed"],
                    "svg": r["svg"],
                    "stats": st,
                    "recipient": r["recipient"],
                    "message": r["message"],
                    "level": r["level"],
                    "level_label": r["level_label"],
                    "log": log,
                    "github": gh_short,
                })

            if path == "/api/cards":
                body = self._read_json()
                recipient = clean_text(body.get("recipient"), 24) or "SANTA"
                message = clean_text(body.get("message"), 120) or "HO HO HO"
                knit_id = clean_text(body.get("knit_id"), 16).upper() or hashlib.sha256(
                    f"{recipient}|{message}".encode()).hexdigest()[:8].upper()
                try:
                    level = max(1, min(4, int(body.get("level", 2))))
                except (TypeError, ValueError):
                    level = 2
                ip = _client_ip(self)
                try:
                    res = publish_card(recipient, message, level, knit_id, ip)
                    return self._json(200, res)
                except GatewayError as e:
                    return self._json(e.status if e.status in (429, 400, 403) else 502,
                                      {"ok": False, "error": e.message})

            return self._json(404, {"ok": False, "error": "not found"})
        except Exception as e:  # keep the oracle alive no matter what
            sys.stderr.write(f"[{now_iso()}] ERROR {path}: {e!r}\n")
            return self._json(500, {"ok": False, "error": f"internal error: {e}"})


def main():
    server = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    server.daemon_threads = True
    sys.stderr.write(f"[{now_iso()}] Ugly Sweater Oracle listening on 0.0.0.0:{PORT}\n")
    server.serve_forever()


if __name__ == "__main__":
    main()
