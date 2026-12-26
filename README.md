# 🎄🧶 The Ugly Sweater Oracle

**A gloriously tacky personal agent that lives on a [Fly.io Sprite](https://fly.io/sprites) and knits your holiday message into a one-of-a-kind, criminally hideous Christmas sweater — then hangs it on a live GitHub cardwall.**

Built during **Fly.io Hack-mas 2026** (Dec 26, 2026 – Jan 1, 2027) for the **🏆 Ugliest Sweater Award ($1,000)**.

- **Live demo:** https://hackmas-notes-callv.sprites.app
- **Sprite:** `hackmas-notes` (Sprites 2, Fly.io org `mujeok-notes`, Free plan — $0)
- **Author:** [@projunyoung0-dev](https://github.com/projunyoung0-dev) (*Mujeok Notes*)
- **No keys on the Sprite. No pip installs. No LLM API. No cookies. No tracking. $0.**

![The Ugly Sweater Oracle — live demo](docs/screenshot.png)

| Knit result | The GitHub cardwall |
|---|---|
| ![Knit result: LOOSE SOCKS AGAIN for SANTA](docs/screenshot-sweater.png) | ![The cardwall: issue #1 created through the Sprites connector](docs/screenshot-cardwall.png) |

---

## What it does

1. **Reads GitHub through a Sprites connector 🔌**
   On every page load the agent calls the GitHub Sprites gateway from *inside* the Sprite —
   `GET /user` and `GET /user/repos` — and shows the owner's real repo count, followers, stars,
   account age and latest public repos on the page (with connector latency).
   The GitHub credential is stored by Fly.io in the connector; **it never enters the Sprite** and
   the code sends no `Authorization` header.

2. **Knits a unique ugly sweater 🧶**
   You type a recipient + a short message (≤120 chars) and pick a tackiness level
   (1 MILD 🌶 → 4 EGGNOG MODE ☠️). The agent deterministically knits a **procedural SVG sweater**
   from a SHA-256 of your input:
   - 2,600–2,800 individual V-shaped knit stitches on a 68 × 44 stitch grid (body + two sleeves + cuffs + bells)
   - a 5×7 **pixel font** stitched into the fabric: the recipient's name band and up to 3 lines of your message across the chest
   - fair-isle motifs (reindeer, trees, snowflakes, stars, hearts, holly, candy canes, diamonds, Santa) repeated as a band and as shoulder patches
   - zigzag bands, ribbed collar/hem, cuff jingle bells, 28 neon sparkles, a hand-written gift tag stamped with live GitHub numbers, and a `HACK-MAS 2026 ★ UGLY` rubber stamp
   - four palette families, one of which (EGGNOG MODE) glues an extra random rainbow on top

3. **Hangs it on the GitHub cardwall 📌**
   One click publishes the sweater as a **real GitHub issue** in the public cardwall repo
   (`projunyoung0-dev/hackmas-ugly-sweater-cardwall`) — again **through the Sprites connector**
   (`POST /repos/{owner}/{repo}/issues`). The wall below reads those issues back live via
   `GET /repos/{owner}/{repo}/issues` and renders them as sticky notes.
   Guardrails: 24/120-char input caps, HTML-escaped rendering, 15 s per IP, 40 cards/hour, 400-card cap.

Extras for maximum tackiness: blinking fairy-light border, HTML-marquee ticker, falling snow canvas,
a 1990s hit counter ("YOU ARE VISITOR #000123"), wiggle/pulse animations, and a synthetically
generated **square-wave Jingle Bells** played with the Web Audio API (no audio files).

---

## Architecture

```
  your browser
      │  HTTPS
      ▼
  https://hackmas-notes-callv.sprites.app        ← Sprites 2 public URL (http service :8080)
      │
      ▼
  Fly.io Sprite "hackmas-notes"  (Ubuntu + Python 3.14, stdlib only)
  ┌────────────────────────────────────────────────────────────────────┐
  │  server.py   ThreadingHTTPServer on 0.0.0.0:8080                   │
  │    ├─ /              → static/index.html, style.css, app.js        │
  │    ├─ /api/state     → agent + connector info, GitHub read, visits │
  │    ├─ /api/github    → GET /user + /user/repos                     │
  │    ├─ /api/knit      → sweater.knit(recipient, message, level)     │
  │    ├─ /api/cards     → GET / POST issues on the cardwall repo      │
  │    └─ /api/visit     → tacky hit counter (data/visits.json)        │
  │  sweater.py  procedural knit-sweater SVG generator (pixel font +   │
  │              fair-isle motifs + palette families)                  │
  │                                                                    │
  │  NO GitHub token anywhere on this disk or in its env.              │
  └──────────────────────────┬─────────────────────────────────────────┘
                             │  http://sprite.internal/v1/gateway/github/<connection-id>/...
                             ▼
              Sprites gateway  (knows which Sprite is calling, attaches the stored credential)
                             │
                             ▼
                     api.github.com  (as @projunyoung0-dev, scopes: repo, read:org)
```

### How the Sprites connector is used

Inside a Sprites 2 Sprite the connector gateway lives at
`http://sprite.internal/v1/gateway/github/<connection-id>`.

| Page action | Gateway path | GitHub endpoint |
|---|---|---|
| Step 1 — read profile | `GET .../user` | `GET /user` |
| Step 1 — read repos | `GET .../user/repos?per_page=100&sort=updated&type=owner` | `GET /user/repos` |
| Step 2 — agent "plan" step | `GET .../user` (cached 25 s) | `GET /user` |
| Cardwall read | `GET .../repos/<owner>/<repo>/issues?state=all&per_page=30` | list issues |
| Publish a sweater | `POST .../repos/<owner>/<repo>/issues` | create issue + label `ugly-sweater-card` |

No `Authorization` header is sent — the gateway identifies the calling Sprite and attaches the
OAuth token itself. That is why the demo page can say, honestly, *"key never enters the Sprite"*.

---

## Run it on your own Sprite

```bash
# 1. create a Sprites 2 Sprite and a GitHub connector (repo scope) in the Fly.io dashboard
# 2. copy this folder into the Sprite (e.g. /home/sprite/ugly-sweater-oracle)
cp config.example.json config.json      # fill in your gateway URL + repos
# 3. register the Sprite's http service (port 8080) to run the server
#    PUT https://api.sprites.dev/v1/sprites/<sprite>/services/http
#    {"endpoint":{"port":8080,"protocol":"http"},
#     "process":{"argv":["python3","/home/sprite/ugly-sweater-oracle/server.py"],"cwd":"/home/sprite/ugly-sweater-oracle"}}
# 4. make the Sprite URL public:
#    PUT https://api.sprites.dev/v1/sprites/<sprite>  {"url_settings":{"auth":"public"}}
```

Create the cardwall repo first (public, issues enabled) and optionally add the label
`ugly-sweater-card` (colour `#d1293d`) — GitHub also auto-creates labels used on a new issue.

### Local development

```bash
python3 sweater.py SANTA "LOOSE SOCKS FROM MY BROTHER" 3 sample.svg   # just knit a sweater
python3 server.py                                                     # needs config.json + reachable gateway
```

### API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/healthz` | `{ok, service, uptime_s, time}` |
| GET | `/api/state` | agent + connector + live GitHub + visits + wall count |
| GET | `/api/github` | force a fresh GitHub read through the connector |
| POST | `/api/knit` | `{recipient, message, level}` → `{knit_id, svg, stats, log}` |
| GET | `/api/cards` | list cardwall issues through the connector |
| POST | `/api/cards` | `{recipient, message, level, knit_id}` → creates an issue |
| POST | `/api/visit` | increments the tacky hit counter |
| GET | `/api/sample?name=&msg=&level=` | raw SVG preview |

### Config (`config.json` — not committed)

```json
{
  "github_gateway": "http://sprite.internal/v1/gateway/github/<connection-id>",
  "connector_id": "<connection-id>",
  "cardwall_repo": "<owner>/hackmas-ugly-sweater-cardwall",
  "code_repo": "<owner>/hackmas-ugly-sweater-oracle",
  "public_url": "https://<sprite>.sprites.app",
  "sprite_name": "<sprite>",
  "scopes": "repo, read:org",
  "deadline": "2027-01-02T16:59:00+09:00",
  "card_label": "ugly-sweater-card"
}
```

---

## Files

```
server.py            HTTP server + agent endpoints + Sprites connector client
sweater.py           procedural ugly-sweater SVG knitter (5x7 pixel font, motifs, palettes)
static/index.html    the page (steps 1-2-3, agent log, cardwall, hit counter)
static/style.css     gloriously tacky styling (blinking lights, marquee, rainbow, wiggle)
static/app.js        front-end: state, knit/publish flow, agent log, snow, jingle (WebAudio)
config.example.json  template for config.json
docs/screenshot.png  live demo screenshot
```

## Hack-mas 2026 rules it satisfies

- ✅ **Built during Hack-mas** (started 2026-12-26 17:00 KST = 00:00 PST, after the official open)
- ✅ **Runs on a Fly.io Sprite** (Sprites 2, `hackmas-notes`)
- ✅ **Uses at least one Sprites connector** (GitHub, read + write, credential never on the Sprite)
- ✅ One entry per developer, worldwide eligibility (Korea not restricted)
- ✅ Ugliest Sweater Award: *"interface, design, concept"* — all three are aggressively ugly on purpose

## License

MIT — see [LICENSE](LICENSE).
