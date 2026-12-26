/* THE UGLY SWEATER ORACLE — front-end (vanilla JS, no frameworks, no tracking) */
(function () {
  "use strict";

  const $ = (s) => document.querySelector(s);
  const state = { knit: null, cards: [], agent: null };

  // ---------------------------------------------------------------------
  // 1. Fairy lights
  // ---------------------------------------------------------------------
  const LIGHT_COLORS = ["#ff2d4d", "#ffe600", "#3ddc6a", "#00e5ff", "#ff4fa3", "#ff8c00", "#ffffff", "#b26bff"];
  function buildLights() {
    const box = $("#lights");
    const n = Math.max(18, Math.min(46, Math.floor(window.innerWidth / 34)));
    for (let i = 0; i < n; i++) {
      const b = document.createElement("span");
      b.className = "bulb";
      const c = LIGHT_COLORS[i % LIGHT_COLORS.length];
      b.style.background = c;
      b.style.color = c;
      b.style.animationDelay = (i * 0.07) + "s";
      box.appendChild(b);
    }
  }

  // ---------------------------------------------------------------------
  // 2. Snowfall
  // ---------------------------------------------------------------------
  function snow() {
    if (window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const cv = $("#snow");
    const ctx = cv.getContext("2d");
    let w = 0, h = 0, flakes = [];
    const GLYPHS = ["❄", "❅", "❆", "•", "*", "✳"];

    function resize() {
      w = cv.width = window.innerWidth * (window.devicePixelRatio || 1);
      h = cv.height = window.innerHeight * (window.devicePixelRatio || 1);
      cv.style.width = window.innerWidth + "px";
      cv.style.height = window.innerHeight + "px";
      const count = Math.min(110, Math.max(40, Math.floor(window.innerWidth / 14)));
      flakes = [];
      for (let i = 0; i < count; i++) {
        flakes.push({
          x: Math.random() * w,
          y: Math.random() * h,
          r: (6 + Math.random() * 14) * (window.devicePixelRatio || 1),
          sp: (0.3 + Math.random() * 0.9) * (window.devicePixelRatio || 1),
          dr: (Math.random() - 0.5) * 0.5,
          ph: Math.random() * Math.PI * 2,
          g: GLYPHS[Math.floor(Math.random() * GLYPHS.length)],
          o: 0.35 + Math.random() * 0.5,
        });
      }
    }
    resize();
    window.addEventListener("resize", resize);

    let t = 0;
    function frame() {
      t += 0.01;
      ctx.clearRect(0, 0, w, h);
      for (const f of flakes) {
        f.y += f.sp;
        f.x += Math.sin(t + f.ph) * 0.6 + f.dr;
        if (f.y > h + 20) { f.y = -20; f.x = Math.random() * w; }
        if (f.x < -20) f.x = w + 20;
        if (f.x > w + 20) f.x = -20;
        ctx.globalAlpha = f.o;
        ctx.fillStyle = "#ffffff";
        ctx.font = f.r + "px serif";
        ctx.fillText(f.g, f.x, f.y);
      }
      ctx.globalAlpha = 1;
      requestAnimationFrame(frame);
    }
    requestAnimationFrame(frame);
  }

  // ---------------------------------------------------------------------
  // 3. Agent log
  // ---------------------------------------------------------------------
  const logEl = () => $("#agentLog");
  function ts() {
    try {
      return new Date().toLocaleTimeString("en-GB", { hour12: false, timeZone: "Asia/Seoul" }) + " KST";
    } catch (e) { return new Date().toISOString().slice(11, 19); }
  }
  function log(line, cls) {
    const el = logEl();
    const row = document.createElement("span");
    row.className = "ln" + (cls ? " " + cls : "");
    const t = document.createElement("span");
    t.className = "ts";
    t.textContent = "[" + ts() + "] ";
    row.appendChild(t);
    row.appendChild(document.createTextNode(line));
    el.appendChild(row);
    el.scrollTop = el.scrollHeight;
  }
  function logLines(lines, delay) {
    return new Promise((resolve) => {
      let i = 0;
      (function next() {
        if (i >= lines.length) return resolve();
        const ln = lines[i++];
        const isErr = /^⚠️|failed|error/i.test(ln);
        log(ln, isErr ? "err" : (/^✅|ready/.test(ln) ? "hot" : ""));
        setTimeout(next, delay || 260);
      })();
    });
  }

  async function api(path, opts) {
    const res = await fetch(path, opts || {});
    let data = null;
    try { data = await res.json(); } catch (e) { data = { ok: false, error: "bad json" }; }
    if (!res.ok && data && data.ok !== false) data.ok = false;
    return data;
  }

  // ---------------------------------------------------------------------
  // 4. GitHub stats (read via the Sprites connector, shown on page)
  // ---------------------------------------------------------------------
  function renderGithub(g) {
    const badge = $("#connBadge");
    const stats = $("#ghStats");
    const repos = $("#ghRepos");
    if (!g || !g.connected) {
      badge.className = "conn-badge error";
      badge.textContent = "⚠️ connector call failed: " + ((g && g.error) || "unknown");
      stats.innerHTML = "";
      repos.innerHTML = "";
      return;
    }
    badge.className = "conn-badge";
    badge.textContent = "🔌 CONNECTED via Sprites gateway → GitHub as @" + g.login +
      " · no key on this Sprite · " + g.latency_ms + " ms";
    stats.innerHTML = "";
    const tiles = [
      ["PUBLIC REPOS", g.public_repos, "read live from GitHub"],
      ["FOLLOWERS", g.followers, "following " + g.following],
      ["STARS", g.total_stars, "across public repos"],
      ["ACCOUNT AGE", (g.account_age_days == null ? "?" : g.account_age_days) + "d", (g.created_at || "").slice(0, 10)],
      ["REPOS LISTED", g.repos_count, "via GET /user/repos"],
      ["CONNECTOR", "GitHub", "id " + (g.connector ? g.connector.connection_id.slice(0, 6) + "…" : "…") + " · key off-Sprite"],
    ];
    for (const [k, v, sub] of tiles) {
      const d = document.createElement("div");
      d.className = "stat";
      d.innerHTML = '<div class="v"></div><div class="k"></div><div class="sub"></div>';
      d.querySelector(".v").textContent = v;
      d.querySelector(".k").textContent = k;
      d.querySelector(".sub").textContent = sub;
      stats.appendChild(d);
    }
    repos.innerHTML = "";
    (g.repos || []).forEach((r) => {
      const d = document.createElement("div");
      d.className = "repo-card";
      const a = document.createElement("a");
      a.href = r.url; a.target = "_blank"; a.rel = "noopener";
      a.textContent = "📦 " + r.name;
      const meta = document.createElement("div");
      meta.className = "meta";
      meta.textContent = (r.language || "mystery language") + " · ⭐ " + r.stars +
        " · pushed " + (r.pushed_at || "").slice(0, 10);
      const desc = document.createElement("div");
      desc.className = "desc";
      desc.textContent = r.description || "(no description — mysterious)";
      d.appendChild(a); d.appendChild(meta); d.appendChild(desc);
      repos.appendChild(d);
    });
  }

  async function refreshGithub(announce) {
    if (announce) log("🔌 gateway → GitHub: GET /user + GET /user/repos …");
    const d = await api("/api/github");
    if (d.ok) {
      renderGithub(d.github);
      if (announce) log("🔌 gateway → GitHub: 200 OK — @" + d.github.login + " · " +
        d.github.public_repos + " repos · " + d.github.followers + " followers (" + d.github.latency_ms + " ms)", "hot");
    } else {
      renderGithub({ connected: false, error: d.error });
      log("⚠️ gateway → GitHub failed: " + d.error, "err");
    }
  }

  // ---------------------------------------------------------------------
  // 5. Knit + publish
  // ---------------------------------------------------------------------
  function levelValue() {
    const r = document.querySelector('input[name="level"]:checked');
    return r ? parseInt(r.value, 10) : 2;
  }

  function renderKnitMeta(r) {
    const meta = $("#knitMeta");
    meta.innerHTML = "";
    const pills = [
      ["KNIT #" + r.knit_id, ""],
      ["LEVEL " + r.level + " · " + r.level_label, "b"],
      [r.stats.stitches + " stitches", "c"],
      ["motifs: " + r.stats.motifs.join(", "), "d"],
      ["for " + r.recipient.toUpperCase(), ""],
      ["palette: " + r.stats.palette.join(" "), "c"],
    ];
    for (const [txt, cls] of pills) {
      const s = document.createElement("span");
      s.className = "knit-pill " + cls;
      s.textContent = txt;
      meta.appendChild(s);
    }
  }

  async function doKnit(ev) {
    if (ev) ev.preventDefault();
    const recipient = ($("#recipient").value || "").trim() || "SANTA";
    const message = ($("#message").value || "").trim() || "HO HO HO";
    const level = levelValue();

    const btn = $("#knitBtn");
    btn.disabled = true;
    const old = btn.textContent;
    btn.textContent = "🧶 KNITTING…";
    log("🧠 plan: read GitHub via connector → knit → hang on wall");
    await logLines(["🧠 asking the Sprite to read GitHub through the connector…", "🪡 warming up 8 tiny elf needles…"], 180);

    try {
      const d = await api("/api/knit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ recipient, message, level }),
      });
      if (!d.ok) throw new Error(d.error || "knit failed");
      if (d.log && d.log.length) await logLines(d.log.slice(0), 180);
      state.knit = d;
      const box = $("#sweaterBox");
      box.innerHTML = d.svg;          // server-generated, inputs are escaped/pixel-fonted
      box.style.animation = "none";
      void box.offsetWidth;
      box.style.animation = "";
      $("#knitResult").classList.remove("hidden");
      renderKnitMeta(d);
      const pb = $("#publishBtn");
      pb.disabled = false;
      pb.textContent = "📌 PUBLISH THIS SWEATER TO GITHUB";
      $("#publishResult").innerHTML = "";
      $("#knitResult").scrollIntoView({ behavior: "smooth", block: "center" });
      log("✅ sweater ready · knit #" + d.knit_id + " — scroll up to admire it (if you dare)", "hot");
    } catch (e) {
      log("⚠️ knit failed: " + e.message, "err");
    } finally {
      btn.disabled = false;
      btn.textContent = old;
    }
  }

  async function doPublish() {
    if (!state.knit) { log("⚠️ knit a sweater first!", "err"); return; }
    const btn = $("#publishBtn");
    btn.disabled = true;
    btn.textContent = "📌 PINNING TO GITHUB…";
    const k = state.knit;
    log("🔌 gateway → GitHub: POST /repos/" + (state.agent ? state.agent.cardwall_repo : "…") + "/issues …");
    try {
      const d = await api("/api/cards", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          recipient: k.recipient, message: k.message, level: k.level, knit_id: k.knit_id,
        }),
      });
      const out = $("#publishResult");
      if (!d.ok) {
        out.innerHTML = '<span class="err">⚠️ ' + escapeHtml(d.error || "publish failed") + "</span>";
        log("⚠️ publish failed: " + (d.error || "unknown"), "err");
        return;
      }
      out.innerHTML = "";
      const banner = document.createElement("div");
      banner.className = "ok-banner";
      banner.textContent = "🎉 PINNED TO THE GITHUB CARDWALL!";
      const a = document.createElement("a");
      a.className = "card-link";
      a.href = d.url; a.target = "_blank"; a.rel = "noopener";
      a.textContent = "👉 GitHub issue #" + d.number + " · " + d.title;
      out.appendChild(banner);
      out.appendChild(document.createElement("br"));
      out.appendChild(a);
      log("✅ gateway → GitHub: issue #" + d.number + " created → " + d.url, "hot");
      await refreshWall(true);
    } catch (e) {
      log("⚠️ publish failed: " + e.message, "err");
    } finally {
      btn.disabled = false;
      btn.textContent = "📌 PUBLISH ANOTHER SWEATER";
    }
  }

  function escapeHtml(s) {
    return String(s == null ? "" : s)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }

  // ---------------------------------------------------------------------
  // 6. Cardwall
  // ---------------------------------------------------------------------
  function renderWall(cards) {
    const wall = $("#wall");
    wall.innerHTML = "";
    if (!cards || !cards.length) {
      const e = document.createElement("div");
      e.className = "wall-empty";
      e.textContent = "🧶 The cardwall is empty — knit a sweater and be the first to hang it on GitHub!";
      wall.appendChild(e);
      return;
    }
    cards.forEach((c) => {
      const a = document.createElement("a");
      a.className = "note";
      a.href = c.url; a.target = "_blank"; a.rel = "noopener";
      const t = document.createElement("div");
      t.className = "note-title";
      t.textContent = c.title || ("issue #" + c.number);
      const m = document.createElement("div");
      m.className = "note-msg";
      m.textContent = "“" + (c.message || "…") + "”";
      const meta = document.createElement("div");
      meta.className = "note-meta";
      meta.textContent = "#" + c.number + " · " + (c.created_at || "").slice(0, 16).replace("T", " ") +
        " · by " + (c.author || "someone") + " · " + (c.state || "open");
      a.appendChild(t); a.appendChild(m); a.appendChild(meta);
      wall.appendChild(a);
    });
  }

  async function refreshWall(announce) {
    if (announce) log("🖼️ gateway → GitHub: GET cardwall issues …");
    const d = await api("/api/cards");
    if (d.ok) {
      state.cards = d.cards;
      renderWall(d.cards);
      if (announce) log("🖼️ cardwall: " + d.cards.length + " card(s) on GitHub", "hot");
    } else {
      log("⚠️ cardwall read failed: " + d.error, "err");
    }
  }

  // ---------------------------------------------------------------------
  // 7. Tacky jingle (WebAudio, no files, 100% synthesised)
  // ---------------------------------------------------------------------
  let audioCtx = null;
  function playJingle() {
    try {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) { log("🔇 this browser has no WebAudio — hum Jingle Bells yourself", "err"); return; }
      if (!audioCtx) audioCtx = new AC();
      const ctx = audioCtx;
      if (ctx.state === "suspended") ctx.resume();
      const master = ctx.createGain();
      master.gain.value = 0.22;
      master.connect(ctx.destination);

      const N = { C4: 261.63, D4: 293.66, E4: 329.63, F4: 349.23, G4: 392.0, A4: 440.0, B4: 493.88, C5: 523.25 };
      // "Jingle Bells" chorus, as tacky square-wave beeps
      const melody = [
        ["E4", 0.28], ["E4", 0.28], ["E4", 0.56], ["E4", 0.28], ["E4", 0.28], ["E4", 0.56],
        ["E4", 0.28], ["G4", 0.28], ["C4", 0.5], ["D4", 0.2], ["E4", 0.9],
        ["F4", 0.28], ["F4", 0.28], ["F4", 0.28], ["F4", 0.28], ["F4", 0.28], ["E4", 0.28], ["E4", 0.28], ["E4", 0.28],
        ["E4", 0.28], ["D4", 0.28], ["D4", 0.28], ["E4", 0.28], ["D4", 0.5], ["G4", 0.6],
      ];
      let t = ctx.currentTime + 0.05;
      melody.forEach(([note, dur], i) => {
        const osc = ctx.createOscillator();
        const g = ctx.createGain();
        osc.type = (i % 3 === 0) ? "square" : "triangle";
        osc.frequency.setValueAtTime(N[note], t);
        // cheeky pitch wobble
        osc.frequency.linearRampToValueAtTime(N[note] * (1 + (Math.random() - 0.5) * 0.012), t + dur);
        g.gain.setValueAtTime(0.0001, t);
        g.gain.exponentialRampToValueAtTime(0.9, t + 0.015);
        g.gain.exponentialRampToValueAtTime(0.0001, t + Math.max(0.08, dur - 0.02));
        osc.connect(g); g.connect(master);
        osc.start(t); osc.stop(t + dur);
        // sleigh bell shimmer on every beat
        if (i % 2 === 0) {
          const b = ctx.createOscillator();
          const bg = ctx.createGain();
          b.type = "sine"; b.frequency.setValueAtTime(3200 + Math.random() * 900, t);
          bg.gain.setValueAtTime(0.12, t);
          bg.gain.exponentialRampToValueAtTime(0.0001, t + 0.09);
          b.connect(bg); bg.connect(master);
          b.start(t); b.stop(t + 0.1);
        }
        t += dur;
      });
      log("🔊 🎵 Jingle bells, jingle bells, jingle all the way… (square waves: maximum tackiness)");
    } catch (e) {
      log("🔇 jingle failed: " + e.message, "err");
    }
  }

  // ---------------------------------------------------------------------
  // 8. Misc: visitor counter, countdown, state bootstrap
  // ---------------------------------------------------------------------
  function pad6(n) { return String(n).padStart(6, "0"); }

  function updateCountdown(deadlineIso) {
    const el = $("#countdown");
    const target = new Date(deadlineIso).getTime();
    function tick() {
      const ms = target - Date.now();
      if (isNaN(ms)) { el.textContent = "?"; return; }
      if (ms <= 0) { el.textContent = "CLOSED — coal for everyone"; return; }
      const d = Math.floor(ms / 86400000);
      const h = Math.floor((ms % 86400000) / 3600000);
      const m = Math.floor((ms % 3600000) / 60000);
      const s = Math.floor((ms % 60000) / 1000);
      el.textContent = d + "d " + String(h).padStart(2, "0") + "h " + String(m).padStart(2, "0") + "m " + String(s).padStart(2, "0") + "s left (2027-01-02 16:59 KST)";
    }
    tick();
    setInterval(tick, 1000);
  }

  async function boot() {
    buildLights();
    snow();

    // first log line
    log("🎄 THE UGLY SWEATER ORACLE booting on Fly.io Sprite …");
    log("🔌 checking Sprites connector list …");

    const st = await api("/api/state");
    if (st.ok) {
      state.agent = st.agent;
      $("#footerAgent").textContent = "run by " + (st.agent.sprite ? "Mujeok Notes" : "Mujeok Notes");
      $("#footerSprite").textContent = st.agent.sprite;
      const cl = $("#codeLink");
      cl.href = "https://github.com/" + st.agent.code_repo;
      cl.textContent = "github.com/" + st.agent.code_repo;
      const wl = $("#wallRepoLink");
      wl.href = "https://github.com/" + st.agent.cardwall_repo;
      wl.textContent = st.agent.cardwall_repo;
      updateCountdown(st.agent.deadline);
      log("🔌 connector ready: GitHub · Sprites gateway (sprite.internal) · scopes " +
        st.connector.scopes + " · key on Sprite: " + (st.connector.key_on_sprite ? "YES?!" : "NO ✅"), "hot");
      renderGithub(st.github);
      if (st.github && st.github.connected) {
        log("🔌 gateway → GitHub: 200 OK — @" + st.github.login + " · " + st.github.public_repos +
          " public repos · " + st.github.followers + " followers (" + st.github.latency_ms + " ms)", "hot");
      } else if (st.github) {
        log("⚠️ GitHub read failed: " + (st.github.error || "unknown"), "err");
      }
      // visitor counter (tacky hit counter, counts every page load)
      const v = await api("/api/visit", { method: "POST" });
      if (v.ok) {
        $("#visitorCount").textContent = pad6(v.visits);
        log("👀 visitor #" + v.visits + " arrived. Welcome to the ugly side.");
      }
      log("🖼️ wall: " + (st.cards_count == null ? "?" : st.cards_count) + " sweater card(s) on GitHub");
      await refreshWall(false);
      log("✨ Ready. Fill in step 2 and press KNIT MY SWEATER.");
    } else {
      log("⚠️ state failed: " + (st.error || "unknown"), "err");
    }
  }

  // ---------------------------------------------------------------------
  // events
  // ---------------------------------------------------------------------
  document.addEventListener("DOMContentLoaded", () => {
    boot();
    $("#refreshGh").addEventListener("click", () => refreshGithub(true));
    $("#knitForm").addEventListener("submit", doKnit);
    $("#publishBtn").addEventListener("click", doPublish);
    $("#refreshWall").addEventListener("click", () => refreshWall(true));
    $("#jingleBtn").addEventListener("click", playJingle);
    document.querySelectorAll("#presets .chip").forEach((c) => {
      c.addEventListener("click", () => {
        $("#message").value = c.dataset.msg || "";
        if (c.dataset.rec) $("#recipient").value = c.dataset.rec;
        log("💡 preset chosen: \"" + ($("#message").value) + "\" for " + $("#recipient").value);
      });
    });
    let resizeT = null;
    window.addEventListener("resize", () => {
      clearTimeout(resizeT);
      resizeT = setTimeout(() => {
        const box = $("#lights");
        if (!box) return;
        box.innerHTML = "";
        buildLights();
      }, 300);
    });
  });
})();
