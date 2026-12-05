import base64
import hashlib
import html
import json
import random
from datetime import date
from io import BytesIO
from pathlib import Path

import fitz  # PyMuPDF
import streamlit as st
import streamlit.components.v1 as components
from google import genai
from google.genai import types
from PIL import Image, ImageOps, UnidentifiedImageError

# ==================================================
# ✏️  EDIT THIS PART — make it yours
# ==================================================

HER_NAME = "Nabu"
BIRTHDAY = date(2026, 12, 23)

# The letter she opens on the Home tab. One string = one paragraph.
LETTER = [
    "Dear Nabu,",
    "I wanted to give you something that isn't a message you scroll past "
    "or a gift that sits on a shelf. So I built you a small world.",
    "Every photo in here is a day I'm glad happened. Every smile in them "
    "is one I'd happily watch on repeat.",
    "Thank you for being the kind of person who makes ordinary days feel "
    "like something worth keeping.",
    "Happy birthday. This one's all yours. ♡",
]

# Cards that flip on the Home tab. Replace these with YOUR real reasons.
REASONS = [
    ("Your laugh", "It's the first thing I notice and the last thing I forget."),
    ("How you care", "You notice small things about people and never make a big deal of it."),
    ("Your sense of humour", "You can turn a boring moment into a story worth retelling."),
    ("Your calm", "Somehow, things feel lighter when you're around."),
    ("Your kindness", "It's not for show. It's just who you are."),
    ("You, being you", "Never change that part."),
]

# Optional captions for photos. Key = the file name, value = the caption.
# Example: "beach.jpg": "That sunset we waited for"
CAPTIONS = {}

# Surprise lines shown when she taps the "Surprise me" button.
SURPRISES = [
    "You are someone's favourite person today. 💗",
    "Today's rule: no stress, only cake. 🎂",
    "You make the world a softer place. 🌷",
    "Somebody is really glad you were born. ✨",
    "Take a deep breath. You're doing beautifully. 🌸",
]

GEMINI_MODEL = st.secrets.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

# ==================================================
# PAGE SETUP
# ==================================================

st.set_page_config(
    page_title=f"Nabuverse | A Little World of {HER_NAME}",
    page_icon="💗",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ROOT = Path(__file__).parent
PHOTO_DIR = ROOT / "assets" / "photos"
PDF_DIR = ROOT / "assets" / "pdfs"
CACHE_DIR = ROOT / ".nabu_photo_cache"

for folder in (PHOTO_DIR, PDF_DIR, CACHE_DIR):
    folder.mkdir(parents=True, exist_ok=True)

# ==================================================
# DESIGN SYSTEM
#   blush   #fdf1ee   page
#   rose    #d1334a   accents, buttons
#   plum    #4a2236   headings
#   mauve   #8a6377   body text
#   gold    #c9a15a   little sparkles
# ==================================================

# ==================================================
# PETAL STORM + MUSIC
#   Runs in the parent page (a canvas over the whole screen), started
#   from a tiny invisible component. Music: drop a file in static/ to use
#   your own song; otherwise a soft music-box melody is generated.
# ==================================================

STATIC_DIR = ROOT / "static"
STATIC_DIR.mkdir(parents=True, exist_ok=True)


def find_music_file():
    for f in sorted(STATIC_DIR.glob("*")):
        if f.suffix.lower() in {".mp3", ".ogg", ".wav", ".m4a"}:
            return f.name
    return None


MUSIC_FILE = find_music_file()
VIDEO_URL = "https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260314_131748_f2ca2a28-fed7-44c8-b9a9-bd9acdd5ec31.mp4"

ENGINE_JS = r"""
(function () {
  if (window.__nabu) return;
  var doc = document;

  /* ---------- styles ---------- */
  var style = doc.createElement("style");
  style.textContent =
    "#nabu-video{position:fixed;left:0;top:0;width:100vw;height:100vh;object-fit:cover;z-index:-1;pointer-events:none}" +
    "#nabu-fx{position:fixed;left:0;top:0;width:100vw;height:100vh;pointer-events:none;z-index:9990}" +
    "#nabu-music{position:fixed;right:18px;bottom:18px;z-index:9999;width:50px;height:50px;border-radius:50%;" +
    "border:1px solid rgba(255,255,255,.55);background:linear-gradient(145deg,#e04a62,#a4161f);color:#fff;" +
    "font-size:21px;cursor:pointer;box-shadow:0 8px 22px rgba(120,10,30,.4);display:none;align-items:center;" +
    "justify-content:center;transition:transform .2s,opacity .2s;padding:0;line-height:1}" +
    "#nabu-music:hover{transform:scale(1.1)}" +
    "#nabu-music.off{opacity:.7}" +
    "#nabu-music.off:after{content:\"\";position:absolute;width:30px;height:2px;background:#fff;transform:rotate(-45deg);border-radius:2px}" +
    "#nabu-music.hint{animation:nabuPulse 1.4s infinite}" +
    "@keyframes nabuPulse{0%,100%{box-shadow:0 0 0 0 rgba(255,90,120,.75)}70%{box-shadow:0 0 0 18px rgba(255,90,120,0)}}";
  doc.head.appendChild(style);

  /* ---------- canvas ---------- */
  var cv = doc.createElement("canvas");
  cv.id = "nabu-fx";
  doc.body.appendChild(cv);
  var ctx = cv.getContext("2d");
  var W = 0, H = 0, dpr = Math.min(window.devicePixelRatio || 1, 2);
  function resize() {
    W = window.innerWidth; H = window.innerHeight;
    cv.width = Math.round(W * dpr); cv.height = Math.round(H * dpr);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  window.addEventListener("resize", resize);
  resize();

  /* ---------- petal sprites (drawn once, reused) ---------- */
  function makeSprite(c1, c2, glow, soft) {
    var S = 128, c = doc.createElement("canvas");
    c.width = c.height = S;
    var g = c.getContext("2d");
    g.translate(S / 2, S / 2);
    g.shadowColor = glow;
    g.shadowBlur = soft ? 34 : 20;
    var gr = g.createRadialGradient(-5, -10, 2, 0, 2, 30);
    gr.addColorStop(0, c1);
    gr.addColorStop(1, c2);
    g.fillStyle = gr;
    g.globalAlpha = soft ? 0.8 : 1;
    g.beginPath();
    g.moveTo(0, -26);
    g.bezierCurveTo(22, -22, 28, 6, 6, 26);
    g.lineTo(0, 20);
    g.lineTo(-6, 26);
    g.bezierCurveTo(-28, 6, -22, -22, 0, -26);
    g.closePath();
    g.fill();
    return c;
  }
  var PAL = {
    night: { glow: "rgba(255,70,135,1)", cols: [
      ["#ffd9e6", "#ff6f9c"], ["#ffeaf1", "#ff7fa8"], ["#ffc2d6", "#ff4f86"],
      ["#ffffff", "#ffa3c1"], ["#ffd1df", "#ff5c8a"], ["#ffb3cb", "#ff5c8a"],
      ["#ff6a85", "#b5123f"] ] },
    day: { glow: "rgba(210,40,80,.35)", cols: [
      ["#ffe3ec", "#ff7aa2"], ["#ffc9d9", "#e8446f"], ["#ffffff", "#ff9ebb"],
      ["#ff5a6e", "#b3001b"], ["#ff7a8f", "#c1121f"] ] }
  };
  var SETS = {};
  function setFor(m) {
    if (!SETS[m]) {
      SETS[m] = PAL[m].cols.map(function (cl) {
        return { sharp: makeSprite(cl[0], cl[1], PAL[m].glow, false),
                 soft: makeSprite(cl[0], cl[1], PAL[m].glow, true) };
      });
    }
    return SETS[m];
  }

  /* ---------- particles ---------- */
  var parts = [], mode = "night", target = 0, rest = 0, stopAt = 0, key = null, raf = 0, last = 0;
  var reduce = !!(window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches);

  function spawn(p) {
    var z = Math.pow(Math.random(), 1.35);       // 0 = far, 1 = near (most petals are far/small)
    p.z = z;
    p.ph = (mode === "day" ? 11 + Math.pow(z, 2) * 36 : 5 + Math.pow(z, 2.2) * 34);   // small far away, big up close
    p.x = Math.random() * W;
    p.y = -p.ph * 2 - Math.random() * H * 0.55;
    p.vy = 22 + z * 80 + Math.random() * 20;
    p.sw = 18 + Math.random() * 40;
    p.sf = 0.6 + Math.random() * 1.4;
    p.t = Math.random() * 100;
    p.rot = Math.random() * 6.283;
    p.vr = (Math.random() - 0.5) * 2.6;
    p.fl = Math.random() * 6.283;
    p.vf = 1.2 + Math.random() * 3;
    p.al = mode === "day" ? 0.85 + z * 0.15 : 0.62 + z * 0.38;
    var set = setFor(mode), e = set[(Math.random() * set.length) | 0];
    p.img = (z > 0.78 || Math.random() < 0.18) ? e.soft : e.sharp;   // near petals are soft/out of focus
  }

  function frame(ts) {
    var dt = Math.min((ts - last) / 1000 || 0.016, 0.05);
    last = ts;
    if (stopAt && performance.now() > stopAt) { target = rest; stopAt = 0; }
    ctx.clearRect(0, 0, W, H);

    var add = Math.min(target - parts.length, Math.ceil(dt * 60));
    for (var a = 0; a < add; a++) { var np = {}; spawn(np); parts.push(np); }

    for (var i = parts.length - 1; i >= 0; i--) {
      var p = parts[i];
      p.t += dt;
      p.y += p.vy * dt;
      p.x += (Math.sin(p.t * p.sf) * p.sw + 14 * (0.4 + p.z)) * dt;
      p.rot += p.vr * dt;
      p.fl += p.vf * dt;
      if (p.y > H + 80) {
        if (parts.length > target) { parts.splice(i, 1); continue; }
        spawn(p);
      }
      if (p.x > W + 60) p.x = -60; else if (p.x < -60) p.x = W + 60;
      var sx = 0.2 + 0.8 * Math.abs(Math.cos(p.fl));    // tumbling: petal turns edge-on
      var s = p.ph * 2.46;
      ctx.save();
      ctx.globalAlpha = p.al * (0.65 + 0.35 * sx);
      ctx.translate(p.x, p.y);
      ctx.rotate(p.rot);
      ctx.scale(sx, 1);
      ctx.drawImage(p.img, -s / 2, -s / 2, s, s);
      ctx.restore();
    }
    if (!parts.length && !target) { raf = 0; return; }
    raf = window.requestAnimationFrame(frame);
  }
  function kick() {
    if (!raf) { last = performance.now(); raf = window.requestAnimationFrame(frame); }
  }

  /* ---------- soft generated music (used when there is no song file) ---------- */
  function midi(m) { return 440 * Math.pow(2, (m - 69) / 12); }
  var BARS = [
    { bass: 45, arp: [57, 60, 64, 69, 64, 60, 64, 60], mel: { 0: 76, 4: 72, 6: 74 }, pad: [57, 60, 64] },
    { bass: 41, arp: [53, 57, 60, 65, 60, 57, 60, 57], mel: { 0: 77, 4: 72, 6: 69 }, pad: [53, 57, 60] },
    { bass: 48, arp: [55, 60, 64, 67, 64, 60, 64, 60], mel: { 0: 79, 4: 76, 6: 72 }, pad: [55, 60, 64] },
    { bass: 43, arp: [55, 59, 62, 67, 62, 59, 62, 59], mel: { 0: 74, 4: 71, 6: 67 }, pad: [55, 59, 62] }
  ];
  function Synth() { this.ctx = null; this.timer = 0; this.step = 0; this.next = 0; this.stopT = 0; }
  Synth.prototype.init = function () {
    var AC = window.AudioContext || window.webkitAudioContext;
    var c = this.ctx = new AC();
    this.master = c.createGain();
    this.master.gain.value = 0;
    var len = Math.floor(c.sampleRate * 2.6), buf = c.createBuffer(2, len, c.sampleRate);
    for (var ch = 0; ch < 2; ch++) {
      var d = buf.getChannelData(ch);
      for (var i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 2.4);
    }
    var verb = c.createConvolver(); verb.buffer = buf;
    var wet = c.createGain(); wet.gain.value = 0.45;
    var dry = c.createGain(); dry.gain.value = 0.8;
    this.master.connect(dry); this.master.connect(verb); verb.connect(wet);
    dry.connect(c.destination); wet.connect(c.destination);
  };
  Synth.prototype.note = function (m, t, dur, vol, kind) {
    var c = this.ctx, f = midi(m), o = c.createOscillator(), g = c.createGain();
    o.type = kind === "pad" ? "triangle" : "sine";
    o.frequency.value = f;
    g.gain.setValueAtTime(0.0001, t);
    if (kind === "pad") {
      g.gain.linearRampToValueAtTime(vol, t + 0.9);
      g.gain.linearRampToValueAtTime(0.0001, t + dur);
    } else {
      g.gain.exponentialRampToValueAtTime(vol, t + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    }
    o.connect(g); g.connect(this.master);
    o.start(t); o.stop(t + dur + 0.1);
    if (kind !== "pad") {
      var o2 = c.createOscillator(), g2 = c.createGain();
      o2.type = "sine"; o2.frequency.value = f * 3.01;
      g2.gain.setValueAtTime(0.0001, t);
      g2.gain.exponentialRampToValueAtTime(vol * 0.18, t + 0.008);
      g2.gain.exponentialRampToValueAtTime(0.0001, t + dur * 0.35);
      o2.connect(g2); g2.connect(this.master);
      o2.start(t); o2.stop(t + dur * 0.4);
    }
  };
  Synth.prototype.tick = function () {
    var c = this.ctx;
    while (this.next < c.currentTime + 0.4) {
      var bar = BARS[Math.floor(this.step / 8) % BARS.length], s = this.step % 8, t = this.next;
      this.note(bar.arp[s], t, 1.6, 0.11, "bell");
      if (s === 0) {
        this.note(bar.bass, t, 2.6, 0.2, "bell");
        for (var k = 0; k < bar.pad.length; k++) this.note(bar.pad[k], t, 2.9, 0.045, "pad");
      }
      if (bar.mel[s]) this.note(bar.mel[s], t, 1.9, 0.15, "bell");
      this.step++;
      this.next += 0.36;
    }
  };
  Synth.prototype.start = function () {
    var self = this;
    if (!this.ctx) this.init();
    clearTimeout(this.stopT);
    this.ctx.resume();
    if (this.next < this.ctx.currentTime) this.next = this.ctx.currentTime + 0.15;
    var now = this.ctx.currentTime;
    this.master.gain.cancelScheduledValues(now);
    this.master.gain.setValueAtTime(this.master.gain.value, now);
    this.master.gain.linearRampToValueAtTime(0.55, now + 3);
    if (!this.timer) this.timer = setInterval(function () { self.tick(); }, 100);
  };
  Synth.prototype.stop = function () {
    var self = this, now = this.ctx.currentTime;
    this.master.gain.cancelScheduledValues(now);
    this.master.gain.setValueAtTime(this.master.gain.value, now);
    this.master.gain.linearRampToValueAtTime(0, now + 0.8);
    this.stopT = setTimeout(function () {
      clearInterval(self.timer); self.timer = 0; self.ctx.suspend();
    }, 900);
  };

  /* ---------- music control ---------- */
  var M = { file: null, el: null, synth: null, mode: null, on: false, wanted: false, paused: false, enabled: false, hint: false };
  var btn = doc.createElement("button");
  btn.id = "nabu-music"; btn.type = "button"; btn.title = "Music on / off"; btn.textContent = "\u266B";
  doc.body.appendChild(btn);

  function setBtn() {
    btn.className = (M.on ? "" : "off") + (M.hint ? " hint" : "");
    btn.style.display = M.enabled ? "flex" : "none";
  }
  function fade(el, to, ms, done) {
    var from = el.volume, n = Math.max(1, Math.round(ms / 50)), i = 0;
    var id = setInterval(function () {
      i++;
      el.volume = Math.min(1, Math.max(0, from + (to - from) * (i / n)));
      if (i >= n) { clearInterval(id); if (done) done(); }
    }, 50);
  }
  function useSynth() {
    M.mode = "synth";
    if (!M.synth) M.synth = new Synth();
    M.synth.start();
    M.on = true; M.hint = false; setBtn();
    setTimeout(function () {   // browsers can keep audio suspended until a tap
      if (M.mode === "synth" && M.synth.ctx && M.synth.ctx.state !== "running" && !M.paused) {
        M.on = false; M.hint = true; setBtn();
      }
    }, 500);
  }
  function startMusic() {
    M.wanted = true; M.paused = false;
    if (M.file && M.mode !== "synth") {
      if (!M.el) {
        M.el = new Audio(window.location.origin + "/app/static/" + encodeURIComponent(M.file));
        M.el.loop = true; M.el.volume = 0;
        M.el.addEventListener("error", function () {
          if (M.mode !== "synth" && M.wanted && !M.paused) { M.el = null; useSynth(); }
        });
      }
      M.mode = "file";
      var pr = M.el.play();
      if (pr && pr.then) {
        pr.then(function () { M.on = true; M.hint = false; fade(M.el, 0.7, 2500); setBtn(); })
          .catch(function (e) {
            if (e && e.name === "NotAllowedError") { M.on = false; M.hint = true; setBtn(); }
            else { M.el = null; useSynth(); }
          });
      }
    } else {
      useSynth();
    }
  }
  function pauseMusic() {
    M.paused = true; M.on = false; M.hint = false;
    if (M.mode === "file" && M.el) { var el = M.el; fade(el, 0, 600, function () { el.pause(); }); }
    if (M.mode === "synth" && M.synth) M.synth.stop();
    setBtn();
  }
  btn.addEventListener("click", function () { if (M.on) pauseMusic(); else startMusic(); });

  // Start the music inside the same tap that opens the site (browsers require a tap)
  doc.addEventListener("click", function (e) {
    var b = e.target && e.target.closest ? e.target.closest("button") : null;
    if (b && b.id !== "nabu-music" && /Open Nabuverse/i.test(b.innerText || "")) {
      M.enabled = true; startMusic();
    }
  }, true);
  // If a browser blocked autoplay, the next tap anywhere starts it
  doc.addEventListener("pointerdown", function () {
    if (M.enabled && M.wanted && !M.on && !M.paused) startMusic();
  }, true);

  /* ---------- fullscreen looping background video ---------- */
  var vid = null;
  function ensureVideo(url) {
    if (vid) return;
    vid = doc.createElement("video");
    vid.id = "nabu-video";
    vid.src = url;
    vid.autoplay = true; vid.loop = true; vid.muted = true; vid.defaultMuted = true; vid.playsInline = true;
    vid.setAttribute("playsinline", ""); vid.setAttribute("muted", "");
    doc.body.insertBefore(vid, doc.body.firstChild);
    var pr = vid.play();
    if (pr && pr.catch) pr.catch(function () {});
  }

  /* ---------- entry point called from Streamlit on every rerun ---------- */
  function configure(cfg) {
    if (!cfg) return;
    if (cfg.video) ensureVideo(cfg.video);
    if (cfg.scroll) {
      setTimeout(function () {
        var el = doc.getElementById(cfg.scroll);
        if (el) el.scrollIntoView({ behavior: "smooth", block: "start" });
      }, 600);
    }
    var f = cfg.fx;
    if (f && f.key !== key) {              // only react when the scene actually changes
      key = f.key;
      mode = f.mode || "night";
      var n = f.count || 0, r = f.rest || 0;
      if (reduce) { n = Math.round(n * 0.25); r = Math.round(r * 0.25); }
      target = n; rest = r;
      stopAt = f.duration ? performance.now() + f.duration : 0;
      setFor(mode);
      kick();
    }
    var m = cfg.music;
    if (m) {
      M.file = m.file || null;
      M.enabled = !!m.enabled;
      setBtn();
      if (M.enabled && !M.wanted && !M.paused) startMusic();
    }
  }
  window.__nabu = { configure: configure, state: M };
})();
"""


def show_fx(fx, music, scroll=None):
    """Starts / updates video, petals and music. Safe to call on every rerun."""
    cfg = {"fx": fx, "music": music, "video": VIDEO_URL, "scroll": scroll}
    components.html(
        f"""<script>
(function () {{
  try {{
    var P = window.parent;
    if (!P.__nabu) {{
      var s = P.document.createElement("script");
      s.textContent = {json.dumps(ENGINE_JS)};
      P.document.head.appendChild(s);
    }}
    P.__nabu.configure({json.dumps(cfg)});
  }} catch (e) {{ console.warn("Nabuverse effects blocked:", e); }}
}})();
</script>""",
        height=0,
    )


random.seed(7)
HEARTS = "".join(
    f'<span class="fh" style="left:{random.randint(2, 96)}%;'
    f"font-size:{random.randint(14, 30)}px;"
    f"animation-duration:{random.randint(14, 26)}s;"
    f'animation-delay:-{random.randint(0, 24)}s">'
    f'{random.choice(["♥", "♥", "♥", "♡"])}</span>'
    for _ in range(14)
)

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Instrument+Serif:ital@0;1&family=Inter:wght@400;500&display=swap');

:root {
    --font-display: 'Instrument Serif', serif;
    --font-body: 'Inter', sans-serif;
    --background: 201 100% 13%;
    --foreground: 0 0% 100%;
    --muted-foreground: 240 4% 66%;
    --primary: 0 0% 100%;
    --primary-foreground: 0 0% 4%;
    --secondary: 0 0% 10%;
    --muted: 0 0% 10%;
    --accent: 0 0% 10%;
    --border: 0 0% 18%;
    --input: 0 0% 18%;
}

/* deep navy fallback; the looping video sits just above it (z-index -1) */
html, body { background: hsl(var(--background)) !important; }
html, body, [class*="css"], .stApp { font-family: var(--font-body); color: hsl(var(--foreground)); }
.stApp, [data-testid="stAppViewContainer"], [data-testid="stHeader"], [data-testid="stBottom"],
[data-testid="stBottomBlockContainer"], .main { background: transparent !important; }
#MainMenu, footer { visibility: hidden; }
.block-container { max-width: 1120px; padding-top: 1.2rem; padding-bottom: 4rem; }

[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"], .stMarkdown p { color: hsl(var(--muted-foreground)); }
h1, h2, h3 {
    font-family: var(--font-display) !important; font-weight: 400 !important;
    color: #fff !important; letter-spacing: -.5px;
}
h2 { font-size: 2.7rem !important; margin-top: 1.2rem; }
h3 { font-size: 1.9rem !important; }

/* ---------- liquid glass ---------- */
.liquid-glass, .soft-card, .gate, .stButton > button, button[data-testid^="stBaseButton"],
div[data-testid="stChatMessage"] {
    background: rgba(255, 255, 255, 0.01);
    background-blend-mode: luminosity;
    backdrop-filter: blur(4px);
    -webkit-backdrop-filter: blur(4px);
    border: none;
    box-shadow: inset 0 1px 1px rgba(255, 255, 255, 0.1);
    position: relative;
    overflow: hidden;
}
.liquid-glass::before, .soft-card::before, .gate::before, .stButton > button::before,
button[data-testid^="stBaseButton"]::before, div[data-testid="stChatMessage"]::before {
    content: '';
    position: absolute;
    inset: 0;
    border-radius: inherit;
    padding: 1.4px;
    background: linear-gradient(180deg,
        rgba(255,255,255,0.45) 0%, rgba(255,255,255,0.15) 20%,
        rgba(255,255,255,0) 40%, rgba(255,255,255,0) 60%,
        rgba(255,255,255,0.15) 80%, rgba(255,255,255,0.45) 100%);
    -webkit-mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
    -webkit-mask-composite: xor;
    mask-composite: exclude;
    pointer-events: none;
}

/* ---------- animations ---------- */
@keyframes fade-rise { from { opacity: 0; transform: translateY(24px); } to { opacity: 1; transform: translateY(0); } }
.animate-fade-rise { animation: fade-rise 0.8s ease-out both; }
.animate-fade-rise-delay { animation: fade-rise 0.8s ease-out 0.2s both; }
.animate-fade-rise-delay-2 { animation: fade-rise 0.8s ease-out 0.4s both; }
@keyframes heartbeat {
    0%, 100% { transform: scale(1); }
    14% { transform: scale(1.16); }
    28% { transform: scale(1); }
    42% { transform: scale(1.11); }
    70% { transform: scale(1); }
}

/* floating hearts */
.fh { position: fixed; bottom: -40px; z-index: 0; pointer-events: none; color: rgba(255, 70, 100, .3); animation: rise linear infinite; }
@keyframes rise {
    0%   { transform: translateY(0) rotate(0deg); opacity: 0; }
    10%  { opacity: 1; }
    90%  { opacity: 1; }
    100% { transform: translateY(-112vh) rotate(40deg); opacity: 0; }
}

/* ---------- nav bar (the tab list becomes the glass nav) ---------- */
.stTabs [data-baseweb="tab-list"] {
    position: relative; max-width: 1120px; margin: 0 auto 10px; padding: 12px 18px 12px 30px;
    gap: 4px; align-items: center; border-bottom: none; border-radius: 999px;
    background: rgba(255,255,255,.01); backdrop-filter: blur(4px); -webkit-backdrop-filter: blur(4px);
    box-shadow: inset 0 1px 1px rgba(255,255,255,.1);
}
.stTabs [data-baseweb="tab-list"]::before {
    content: "Nabuverse®"; margin-right: auto; color: #fff;
    font-family: var(--font-display); font-size: 30px; letter-spacing: -.5px; white-space: nowrap;
}
.stTabs [data-baseweb="tab-list"]::after {
    content: ''; position: absolute; inset: 0; border-radius: inherit; padding: 1.4px; pointer-events: none;
    background: linear-gradient(180deg, rgba(255,255,255,.45) 0%, rgba(255,255,255,.15) 20%,
        rgba(255,255,255,0) 40%, rgba(255,255,255,0) 60%, rgba(255,255,255,.15) 80%, rgba(255,255,255,.45) 100%);
    -webkit-mask: linear-gradient(#fff 0 0) content-box, linear-gradient(#fff 0 0);
    -webkit-mask-composite: xor; mask-composite: exclude;
}
.stTabs [data-baseweb="tab"] {
    background: transparent; border: none; padding: 6px 14px; height: auto;
    color: hsl(var(--muted-foreground)); font-size: 14px; transition: color .2s;
}
.stTabs [data-baseweb="tab"]:hover { color: #fff; }
.stTabs [aria-selected="true"] { color: #fff !important; background: transparent !important; }
.stTabs [data-baseweb="tab"] p { color: inherit; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* ---------- hero ---------- */
.hero { position: relative; z-index: 1; text-align: center; padding: 90px 24px 10px; max-width: 1100px; margin: 0 auto; }
.hero .heart {
    display: inline-block; font-size: 46px; line-height: 1; margin-bottom: 18px;
    background: linear-gradient(145deg, #ff6b7d 0%, #e0102d 50%, #99001a 100%);
    -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 0 14px rgba(255,40,80,.75));
    animation: heartbeat 1.7s ease-in-out infinite;
}
.hero h1 {
    font-size: clamp(48px, 9vw, 96px) !important; line-height: .95 !important; letter-spacing: -2.46px !important;
    max-width: 1000px; margin: 0 auto !important; padding: 0 !important; color: #fff !important;
    animation: fade-rise 0.8s ease-out both;
}
.hero h1 em { font-style: normal; color: hsl(var(--muted-foreground)); }
.hero p {
    color: hsl(var(--muted-foreground)); font-size: 18px; max-width: 640px;
    margin: 32px auto 0; line-height: 1.7; animation: fade-rise 0.8s ease-out 0.2s both;
}

/* ---------- opening gate ---------- */
.gate {
    z-index: 1; text-align: center; max-width: 660px; margin: 7vh auto 0;
    padding: 56px 34px 46px; border-radius: 36px; background: rgba(255,255,255,.04);
    backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
}
.gate .seal {
    font-size: 108px; line-height: 1; margin: 0 auto 14px; width: fit-content;
    background: linear-gradient(145deg, #ff6b7d 0%, #e0102d 50%, #99001a 100%);
    -webkit-background-clip: text; background-clip: text; -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 0 20px rgba(255,40,80,.8)) drop-shadow(0 10px 16px rgba(120,0,20,.6));
    animation: heartbeat 1.7s ease-in-out infinite;
}
.gate h1 {
    font-size: clamp(36px, 6vw, 58px) !important; line-height: 1 !important; letter-spacing: -1.5px !important;
    margin: 0 0 22px !important; padding: 0 !important;
}
.gate p { font-family: var(--font-display); font-style: italic; font-size: 23px; line-height: 1.6; color: rgba(255,255,255,.78) !important; margin: 0; }
.gate .l { display: block; opacity: 0; animation: lineIn 1.1s ease forwards; }
.gate .l:nth-child(1) { animation-delay: .6s; }
.gate .l:nth-child(2) { animation-delay: 1.9s; }
.gate .l:nth-child(3) { animation-delay: 3.4s; }
.gate .l:nth-child(4) { animation-delay: 4.7s; }
@keyframes lineIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
.sound-note { text-align: center; color: hsl(var(--muted-foreground)); font-size: 14px; margin-top: 12px; position: relative; z-index: 1; }

/* ---------- cards ---------- */
.soft-card {
    z-index: 1; border-radius: 28px; padding: 28px 32px; background: rgba(255,255,255,.04);
    backdrop-filter: blur(8px); -webkit-backdrop-filter: blur(8px);
    color: rgba(255,255,255,.82); line-height: 1.75;
}
.soft-card b { color: #fff; }
.soft-card h3 { margin-top: 0; }

/* ---------- buttons: glass pills ---------- */
.stButton > button, button[data-testid^="stBaseButton"] {
    border-radius: 999px; padding: .6rem 1.7rem; font-weight: 500;
    transition: transform .2s ease;
}
.stButton > button, .stButton > button p, button[data-testid^="stBaseButton"], button[data-testid^="stBaseButton"] p { color: #fff !important; }
.stButton > button:hover, button[data-testid^="stBaseButton"]:hover { transform: scale(1.03); }
.stButton > button[kind="primary"], button[data-testid="stBaseButton-primary"] {
    background: rgba(225, 30, 60, .3) !important; padding: 1.05rem 3.4rem; font-size: 1rem;
}

/* ---------- chat ---------- */
div[data-testid="stChatMessage"] { background: rgba(255,255,255,.04); border-radius: 22px; padding: 14px; margin-bottom: 10px; }
div[data-testid="stChatMessage"] p { color: rgba(255,255,255,.9); }
[data-testid="stChatInput"] { background: rgba(255,255,255,.05); border: 1px solid rgba(255,255,255,.16); border-radius: 999px; }
[data-testid="stChatInput"] textarea { color: #fff; background: transparent; }
.chat-head { text-align: center; margin-bottom: 18px; }
.chat-head .bear { font-size: 52px; display: inline-block; animation: heartbeat 2.4s ease-in-out infinite; }
.chat-head h3 { margin: 6px 0 4px; }
.chat-head p { margin: 0; }

/* the invisible iframe that starts the video, petals and music */
div[data-testid="stElementContainer"]:has(iframe[height="0"]),
.element-container:has(iframe[height="0"]) {
    position: absolute; width: 0; height: 0; margin: 0; overflow: hidden; opacity: 0;
}

@media (prefers-reduced-motion: reduce) {
    .fh, .hero h1, .hero .heart, .gate .seal, .chat-head .bear { animation: none; }
    .gate .l { opacity: 1; animation: none; }
}
</style>
"""
    + f'<div aria-hidden="true">{HEARTS}</div>',
    unsafe_allow_html=True,
)


# ==================================================
# PHOTOS (JPG / PNG / WEBP + pages from PDFs)
# ==================================================


def extract_pdf_pages():
    """Turn every page of every PDF into a JPG (cached on disk)."""
    extracted = []
    pdf_files = list(PDF_DIR.rglob("*.pdf")) + list(ROOT.glob("*.pdf"))

    for pdf_path in sorted(set(pdf_files)):
        try:
            pdf_bytes = pdf_path.read_bytes()
            pdf_hash = hashlib.md5(pdf_bytes).hexdigest()[:16]
            with fitz.open(stream=pdf_bytes, filetype="pdf") as document:
                for number, page in enumerate(document, start=1):
                    output = CACHE_DIR / f"{pdf_hash}_page_{number}.jpg"
                    if not output.exists():
                        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                        pix.save(str(output))
                    extracted.append(str(output))
        except Exception as error:
            st.warning(f"Could not read {pdf_path.name}: {error}")
    return extracted


def get_all_photos():
    exts = {".jpg", ".jpeg", ".png", ".webp"}
    photos = []

    for file in sorted(PHOTO_DIR.rglob("*")):
        if not file.is_file() or file.suffix.lower() not in exts:
            continue
        try:
            with Image.open(file) as img:
                img.verify()
            photos.append(str(file))
        except (UnidentifiedImageError, OSError):
            continue

    photos.extend(extract_pdf_pages())
    return list(dict.fromkeys(photos))


@st.cache_data(show_spinner="Developing your memories... 📸")
def build_gallery_html(photos: tuple, stamps: tuple) -> str:
    """Builds the polaroid gallery. Cached, so it is only rebuilt when photos change."""
    cards = ""
    for index, path in enumerate(photos):
        try:
            with Image.open(path) as img:
                img = ImageOps.exif_transpose(img)  # fixes sideways phone photos
                img = img.convert("RGB")  # fixes PNG/WEBP with transparency
                img.thumbnail((900, 900))
                buffer = BytesIO()
                img.save(buffer, format="JPEG", quality=82)
            encoded = base64.b64encode(buffer.getvalue()).decode()
        except Exception:
            continue

        caption = html.escape(CAPTIONS.get(Path(path).name, "♡"))
        tilt = [-2.2, 1.6, -1.2, 2.4, -1.8, 1.2][index % 6]
        cards += (
            f'<figure class="pol" style="--r:{tilt}deg;animation-delay:{(index % 9) * 0.08}s" '
            f'onclick="openBox(this)">'
            f'<img src="data:image/jpeg;base64,{encoded}" alt="memory {index + 1}">'
            f"<figcaption>{caption}</figcaption></figure>"
        )

    return (
        """
<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Dancing+Script:wght@500;600&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box}
body{margin:0;padding:18px 8px 30px;background:transparent;font-family:sans-serif}
.gallery{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:26px 20px}
.pol{margin:0;background:#fff;padding:10px 10px 8px;border-radius:6px;cursor:zoom-in;
  box-shadow:0 10px 28px rgba(80,40,60,.18);transform:rotate(var(--r));
  transition:transform .35s ease, box-shadow .35s ease;animation:pop .7s both}
.pol:hover{transform:rotate(0) scale(1.04);box-shadow:0 18px 40px rgba(80,40,60,.28);z-index:2}
.pol img{width:100%;aspect-ratio:1/1;object-fit:cover;display:block;border-radius:3px}
.pol figcaption{font-family:'Dancing Script',cursive;font-size:21px;color:#a8263f;
  text-align:center;padding:8px 4px 2px;min-height:34px}
@keyframes pop{from{opacity:0;transform:translateY(22px) rotate(var(--r))}
  to{opacity:1;transform:translateY(0) rotate(var(--r))}}
#box{position:fixed;inset:0;background:rgba(40,15,28,.88);display:none;align-items:center;
  justify-content:center;z-index:50;cursor:zoom-out;padding:16px}
#box img{max-width:100%;max-height:100%;border-radius:8px;box-shadow:0 20px 60px #000}
@media(max-width:650px){.gallery{grid-template-columns:repeat(2,minmax(0,1fr));gap:18px 12px}}
@media(prefers-reduced-motion:reduce){.pol{animation:none}}
</style></head><body>
<div class="gallery">"""
        + cards
        + """</div>
<div id="box" onclick="this.style.display='none'"><img id="big" alt=""></div>
<script>
function openBox(el){
  document.getElementById('big').src = el.querySelector('img').src;
  document.getElementById('box').style.display = 'flex';
}
</script></body></html>"""
    )


def show_memories():
    st.markdown("## Little moments, forever")
    st.caption("Tap any photo to see it bigger. 💗")

    photos = get_all_photos()
    if not photos:
        st.info(
            "Your gallery is waiting for photos. Put JPG/PNG images in "
            "`assets/photos` or PDFs in `assets/pdfs`."
        )
        return

    stamps = tuple(Path(p).stat().st_mtime_ns for p in photos)
    gallery = build_gallery_html(tuple(photos), stamps)
    rows = (len(photos) + 2) // 3
    components.html(gallery, height=max(380, rows * 360 + 40), scrolling=True)


# ==================================================
# HOME-TAB WIDGETS
# ==================================================


def show_countdown():
    target = BIRTHDAY.isoformat()
    components.html(
        """
<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif&family=Inter:wght@400;500&display=swap" rel="stylesheet">
<style>
body{margin:0;background:transparent;font-family:'Inter',sans-serif;text-align:center}
.row{display:flex;justify-content:center;gap:14px;flex-wrap:wrap;padding:6px 0}
.box{min-width:96px;padding:18px 10px 14px;border-radius:26px;background:rgba(255,255,255,.04);
  backdrop-filter:blur(6px);-webkit-backdrop-filter:blur(6px);border:1px solid rgba(255,255,255,.16);
  box-shadow:inset 0 1px 1px rgba(255,255,255,.12)}
.num{font-family:'Instrument Serif',serif;font-size:50px;color:#fff;line-height:1}
.lab{font-size:13px;color:#a1a1aa;margin-top:8px}
.msg{font-family:'Instrument Serif',serif;font-size:40px;color:#ff6b81;padding:18px 0}
.cap{color:#a1a1aa;font-size:15px;margin-bottom:10px}
</style></head><body>
<div class="cap" id="cap">Until your birthday</div>
<div class="row" id="row">
  <div class="box"><div class="num" id="d">0</div><div class="lab">days</div></div>
  <div class="box"><div class="num" id="h">0</div><div class="lab">hours</div></div>
  <div class="box"><div class="num" id="m">0</div><div class="lab">minutes</div></div>
  <div class="box"><div class="num" id="s">0</div><div class="lab">seconds</div></div>
</div>
<script>
const target = new Date("__TARGET__T00:00:00");
const pad = n => String(n).padStart(2, "0");
function tick(){
  const diff = target - new Date();
  if (diff <= 0){
    document.getElementById("cap").style.display = "none";
    document.getElementById("row").innerHTML = '<div class="msg">Happy Birthday, __NAME__! 🎂💗</div>';
    return;
  }
  document.getElementById("d").textContent = Math.floor(diff / 864e5);
  document.getElementById("h").textContent = pad(Math.floor(diff / 36e5) % 24);
  document.getElementById("m").textContent = pad(Math.floor(diff / 6e4) % 60);
  document.getElementById("s").textContent = pad(Math.floor(diff / 1e3) % 60);
}
tick(); setInterval(tick, 1000);
</script></body></html>
""".replace("__TARGET__", target).replace("__NAME__", html.escape(HER_NAME)),
        height=165,
    )


def show_reasons():
    cards = "".join(
        f'<div class="flip" tabindex="0" onclick="this.classList.toggle(\'on\')" '
        f"onkeydown=\"if(event.key==='Enter'||event.key===' ')this.classList.toggle('on')\">"
        f'<div class="in"><div class="f front"><span>{html.escape(title)}</span><small>tap to open</small></div>'
        f'<div class="f back">{html.escape(text)}</div></div></div>'
        for title, text in REASONS
    )
    components.html(
        """
<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Instrument+Serif&family=Inter:wght@400;500&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box}
body{margin:0;padding:8px 4px 16px;background:transparent;font-family:'Inter',sans-serif}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.flip{height:150px;perspective:900px;cursor:pointer;outline:none}
.in{position:relative;width:100%;height:100%;transition:transform .7s cubic-bezier(.2,.8,.2,1);transform-style:preserve-3d}
.flip.on .in,.flip:focus-visible .in{transform:rotateY(180deg)}
.f{position:absolute;inset:0;border-radius:26px;backface-visibility:hidden;display:flex;
  flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:18px}
.front{background:linear-gradient(145deg,rgba(224,48,72,.45),rgba(150,10,35,.55));
  border:1px solid rgba(255,255,255,.22);color:#fff;
  box-shadow:inset 0 1px 1px rgba(255,255,255,.18),0 12px 28px rgba(0,0,0,.25)}
.front span{font-family:'Instrument Serif',serif;font-size:27px;letter-spacing:-.3px}
.front small{margin-top:10px;opacity:.7;font-size:12px}
.back{background:rgba(255,255,255,.08);color:#e4e4e7;border:1px solid rgba(255,255,255,.2);
  transform:rotateY(180deg);font-size:15px;line-height:1.6;
  box-shadow:inset 0 1px 1px rgba(255,255,255,.12),0 12px 28px rgba(0,0,0,.25)}
@media(max-width:650px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}.flip{height:165px}}
@media(prefers-reduced-motion:reduce){.in{transition:none}}
</style></head><body><div class="grid">"""
        + cards
        + "</div></body></html>",
        height=((len(REASONS) + 2) // 3) * 170 + 40,
    )


def show_letter():
    paragraphs = "".join(
        f'<p style="animation-delay:{0.4 + i * 1.3}s">{html.escape(line)}</p>'
        for i, line in enumerate(LETTER)
    )
    components.html(
        """
<!DOCTYPE html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Dancing+Script:wght@500;600&display=swap" rel="stylesheet">
<style>
body{margin:0;padding:10px 6px 20px;background:transparent}
.paper{max-width:680px;margin:0 auto;padding:42px 44px;border-radius:10px;
  background:repeating-linear-gradient(#fffdf8 0 35px,#f6ebe4 35px 36px);
  box-shadow:0 18px 46px rgba(120,60,85,.2);border:1px solid #efdccf;
  transform:rotate(-.6deg)}
p{font-family:'Dancing Script',cursive;font-size:26px;line-height:36px;color:#5b2d43;
  margin:0 0 36px;opacity:0;animation:in 1.2s ease forwards}
@keyframes in{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
@media(max-width:560px){.paper{padding:28px 22px}p{font-size:23px}}
@media(prefers-reduced-motion:reduce){p{opacity:1;animation:none}}
</style></head><body><div class="paper">"""
        + paragraphs
        + "</div></body></html>",
        height=len(LETTER) * 110 + 110,
        scrolling=True,
    )


# ==================================================
# CHATBOT
# ==================================================

GREETING = (
    "Hellooo! 💗 I'm so happy you're here! "
    "What's happening in your little world today?"
)

SYSTEM_PROMPT = f"""
You are a sweet, intelligent and friendly AI companion inside Nabuverse,
a personalized birthday website made for {HER_NAME}.
Be warm, funny, caring and playful.
Speak naturally in English or Hinglish, matching how she writes.
Use emojis occasionally, not in every sentence.
Keep replies short, conversational and thoughtful.
Never pretend to be a real human.
Never claim to be Nabeela or to be the person who built the site.
"""


def get_gemini_client():
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "")
        return genai.Client(api_key=api_key) if api_key else None
    except Exception as error:
        st.error(f"Gemini connection error: {error}")
        return None


def ask_gemini(client, history):
    recent = history[-12:]
    conversation = "\n".join(f'{m["role"]}: {m["content"]}' for m in recent)
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=conversation,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    )
    return response.text or "I'm listening! 💗"


def show_chatbot():
    st.markdown(
        """
<div class="chat-head">
    <div class="bear">🧸</div>
    <h3>Hello, Sunshine!</h3>
    <p>Tell me about your day. I'm all ears.</p>
</div>
""",
        unsafe_allow_html=True,
    )

    client = get_gemini_client()
    if client is None:
        st.warning(
            "The chatbot is asleep. Add GEMINI_API_KEY in "
            "Streamlit Cloud → Settings → Secrets to wake it up."
        )
        return

    if "nabu_chat_history" not in st.session_state:
        st.session_state.nabu_chat_history = [{"role": "assistant", "content": GREETING}]
    history = st.session_state.nabu_chat_history

    _, clear_col = st.columns([5, 1])
    with clear_col:
        if st.button("Clear chat", key="clear_nabu_chat"):
            st.session_state.nabu_chat_history = [{"role": "assistant", "content": GREETING}]
            st.rerun()

    for message in history:
        avatar = "🧸" if message["role"] == "assistant" else "🌸"
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])

    # Quick starters, only before she has said anything
    pending = st.session_state.pop("nabu_pending", None)
    if len(history) <= 1:
        starters = ["Tell me something sweet", "I had a long day", "Make me laugh"]
        for col, text in zip(st.columns(len(starters)), starters):
            if col.button(text, key=f"starter_{text}", use_container_width=True):
                st.session_state["nabu_pending"] = text
                st.rerun()

    prompt = st.chat_input("Write whatever's on your mind... 💌") or pending
    if not prompt:
        return

    history.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🌸"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar="🧸"):
        with st.spinner("Thinking of something lovely... 💭"):
            try:
                answer = ask_gemini(client, history)
            except Exception as error:
                print("GEMINI ERROR:", repr(error))
                answer = "I'm having a tiny technical hiccup. Try again in a moment? 💗"
        st.markdown(answer)

    history.append({"role": "assistant", "content": answer})


# ==================================================
# FIRST SCREEN: the gate
# ==================================================

if not st.session_state.get("nabu_entered"):
    show_fx(
        {"key": "gate", "mode": "night", "count": 260},
        {"file": MUSIC_FILE, "enabled": False},
    )
    st.markdown(
        f"""
<div class="gate">
    <div class="seal">♥</div>
    <h1>A little universe, made just for you, {html.escape(HER_NAME)}</h1>
    <p>
        <span class="l">Some people enter our lives quietly,</span>
        <span class="l">and somehow make everything more beautiful.</span>
        <span class="l">Some memories deserve more than photographs.</span>
        <span class="l">So here is a place to keep them. ❤️</span>
    </p>
</div>
""",
        unsafe_allow_html=True,
    )
    st.write("")
    _, middle, _ = st.columns([1, 2, 1])
    with middle:
        if st.button("Open Nabuverse", type="primary", use_container_width=True):
            st.session_state["nabu_entered"] = True
            st.rerun()
        st.markdown('<p class="sound-note">🎵 Best with your sound on</p>', unsafe_allow_html=True)
    st.stop()


# ==================================================
# MAIN SITE
# ==================================================

show_fx(
    {"key": "shower", "mode": "night", "count": 200, "duration": 16000, "rest": 45},
    {"file": MUSIC_FILE, "enabled": True},
    scroll=st.session_state.pop("nabu_scroll", None),
)

# Balloons the first time she opens the site on her birthday
if date.today() == BIRTHDAY and not st.session_state.get("nabu_celebrated"):
    st.session_state["nabu_celebrated"] = True
    st.balloons()

home, memories, chat = st.tabs(["Home", "Memories", "Chat"])

with home:
    st.markdown(
        f"""
<div class="hero">
    <div class="heart">♥</div>
    <h1>Where <em>memories</em> bloom, and love rises <em>through the silence.</em></h1>
    <p>A little universe made for {html.escape(HER_NAME)}: every photograph, every laugh, every quiet
    moment worth keeping. Take your time. This place is yours.</p>
</div>
""",
        unsafe_allow_html=True,
    )
    st.write("")
    _, cta, _ = st.columns([1, 1, 1])
    with cta:
        if st.button("Begin Journey", type="primary", use_container_width=True, key="hero_cta"):
            st.session_state["nabu_letter_open"] = True
            st.session_state["nabu_scroll"] = "letter-anchor"
            st.rerun()
    st.write("")
    show_countdown()

    st.markdown("## Made of little things")
    st.markdown(
        f"""
<div class="soft-card">
    <h3>For the moments worth keeping ♡</h3>
    Every photograph has a story and every smile has a memory.
    This little universe collects the moments, the laughter, and the small things that make life special.
    <br><br><b>Take your time, {html.escape(HER_NAME)}. This place is yours.</b>
</div>
""",
        unsafe_allow_html=True,
    )

    st.write("")
    st.markdown("## Things I like about you")
    st.caption("Tap a card to flip it.")
    show_reasons()

    st.markdown('<div id="letter-anchor"></div>', unsafe_allow_html=True)
    st.markdown("## A letter for you")
    if st.session_state.get("nabu_letter_open"):
        show_letter()
    else:
        if st.button("💌 Open your letter", type="primary"):
            st.session_state["nabu_letter_open"] = True
            st.rerun()

    st.write("")
    left, _ = st.columns([1, 2])
    with left:
        if st.button("✨ Surprise me", use_container_width=True):
            st.toast(random.choice(SURPRISES), icon="💗")
            st.balloons()

with memories:
    show_memories()

with chat:
    show_chatbot()

st.markdown(
    "<p style='text-align:center;color:#a1a1aa;margin-top:40px;position:relative;z-index:1'>"
    "Made with a little code and a lot of heart ♡</p>",
    unsafe_allow_html=True,
)
