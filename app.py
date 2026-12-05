import base64
import hashlib
import html
import json
import os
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
# EDIT THIS PART — make it yours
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
    "Happy birthday. This one's all yours.",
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

# Optional captions for your own photos. Key = file name, value = caption.
# Example: "beach.jpg": "That sunset we waited for"
CAPTIONS = {
    "memory_sunflower_meadow.jpg": "Some moments are too bright and warm to ever be forgotten.",
    "memory_rose_window.jpg": "If happiness had a quiet morning, it would look just like this.",
    "memory_garden_tea.jpg": "The smallest moments often become the biggest memories.",
    "hero_roses_sunflowers.jpg": "One of my favourite pages in our story — warm gold and crimson.",
    "gate_floral_letter.jpg": "Words written slowly, tucked between fresh petals and quiet wishes.",
}

# Surprise lines shown when she taps "Surprise me".
SURPRISES = [
    "You are someone's favourite person today.",
    "Today's rule: no stress, only warmth and cake.",
    "You make the world a softer, brighter place — just like sunflowers in morning light.",
    "Somebody is endlessly glad you were born.",
    "Take a deep breath. You're doing beautifully.",
    "Like a garden of roses and sunflowers, you bring both grace and warmth everywhere you go.",
]

GEMINI_MODEL = st.secrets.get("GEMINI_MODEL", os.environ.get("GEMINI_MODEL", "gemini-4-hydrogen"))

# ==================================================
# PAGE SETUP & PATHS
# ==================================================

st.set_page_config(
    page_title=f"Nabuverse | Sunflowers, Roses & Memories for {HER_NAME}",
    page_icon="🌻",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ROOT = Path(__file__).parent
PHOTO_DIR = ROOT / "assets" / "photos"
PDF_DIR = PHOTO_DIR  # PDFs are stored directly inside assets/photos
FLORAL_DIR = ROOT / "assets" / "floral"
FALLBACK_FLORAL_DIR = ROOT / "src" / "assets" / "images"
CACHE_DIR = ROOT / ".nabu_photo_cache"

for folder in (PHOTO_DIR, PDF_DIR, FLORAL_DIR, CACHE_DIR):
    folder.mkdir(parents=True, exist_ok=True)


# ==================================================
# IMAGE HELPERS
# ==================================================

def find_floral_image(prefix: str) -> Path | None:
    """Locate a generated sunflower/rose photograph in assets/floral or src/assets/images."""
    for directory in (FLORAL_DIR, FALLBACK_FLORAL_DIR):
        if not directory.exists():
            continue
        exact = directory / f"{prefix}.jpg"
        if exact.exists():
            return exact
        matches = sorted(directory.glob(f"{prefix}*.jpg"))
        if matches:
            return matches[0]
    return None


def image_to_data_uri(path: Path, max_side: int = 1000) -> str | None:
    """Read an image safely with EXIF orientation correction and return a base64 data URI."""
    try:
        with Image.open(path) as img:
            img = ImageOps.exif_transpose(img)
            if img.mode not in ("RGB", "RGBA"):
                img = img.convert("RGB")
            img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
            buf = BytesIO()
            fmt = "PNG" if img.mode == "RGBA" else "JPEG"
            if fmt == "JPEG":
                img.save(buf, format="JPEG", quality=72, optimize=True)
                mime = "image/jpeg"
            else:
                img.save(buf, format="PNG", optimize=True)
                mime = "image/png"
            encoded = base64.b64encode(buf.getvalue()).decode("ascii")
            return f"data:{mime};base64,{encoded}"
    except (UnidentifiedImageError, OSError, ValueError):
        return None



def extract_pdf_pages():
    """Render every page from PDFs stored directly in assets/photos."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    extracted_photos = []

    for pdf_file in sorted(PDF_DIR.glob("*.pdf")):
        try:
            pdf_hash = hashlib.md5(pdf_file.read_bytes()).hexdigest()[:10]

            with fitz.open(pdf_file) as pdf:
                for page_number, page in enumerate(pdf):
                    image_path = CACHE_DIR / (
                        f"{pdf_file.stem}_{pdf_hash}_{page_number + 1}.jpg"
                    )

                    if not image_path.exists():
                        pix = page.get_pixmap(
                            matrix=fitz.Matrix(1.25, 1.25),
                            alpha=False,
                        )
                        pix.save(str(image_path))

                    extracted_photos.append(str(image_path))

        except Exception as error:
            print(f"PDF error: {pdf_file.name}: {error}")

    return extracted_photos


def image_fingerprint(path: Path) -> str | None:
    """Create a visual fingerprint so the same photo is not shown twice."""
    try:
        with Image.open(path) as image:
            image = ImageOps.exif_transpose(image).convert("RGB")
            image.thumbnail((96, 96), Image.Resampling.LANCZOS)
            return hashlib.sha256(image.tobytes()).hexdigest()
    except (UnidentifiedImageError, OSError, ValueError):
        return None


def get_all_photos():
    """Collect photos and PDF pages once each, filtering exact visual duplicates."""
    PHOTO_DIR.mkdir(parents=True, exist_ok=True)
    extensions = {".jpg", ".jpeg", ".png", ".webp"}

    candidates = [
        file for file in sorted(PHOTO_DIR.iterdir())
        if file.is_file() and file.suffix.lower() in extensions
    ]
    candidates.extend(Path(p) for p in extract_pdf_pages())

    photos = []
    seen = set()
    for file in candidates:
        fingerprint = image_fingerprint(file)
        if not fingerprint or fingerprint in seen:
            continue
        seen.add(fingerprint)
        photos.append(str(file))

    return photos


# ==================================================
# ROMANTIC BOTANICAL DESIGN SYSTEM (SUNFLOWERS & ROSES)
#   paper       #fbf8f3   warm cotton background
#   linen       #f5efe6   structural surface
#   ink         #2b181e   headings & primary copy
#   umber       #664d53   muted prose & captions
#   crimson     #b8233c   velvet rose primary accent
#   sunflower   #d98a16   golden sunflower accent
#   border      #e8ddd1   warm hairline border
# ==================================================

def make_petal_drift(count: int = 16, once: bool = False) -> str:
    """Render delicate SVG rose and sunflower petals drifting across the viewport."""
    rng = random.Random(42 if not once else None)
    svgs: list[str] = []
    for _ in range(count):
        kind = rng.choice(["rose", "sunflower", "blush"])
        fill = "#b8233c" if kind == "rose" else "#e5a024" if kind == "sunflower" else "#e6a4b0"
        path_d = (
            "M12 2C14.8 5.8 16.5 10.5 15.2 15.8C14.2 19.6 12.8 21.5 12 22C11.2 21.5 9.8 19.6 8.8 15.8C7.5 10.5 9.2 5.8 12 2Z"
            if kind == "sunflower"
            else "M12 3C16.5 3 20 6.8 19.5 12.2C19 17.5 15.2 20.8 12 21C8.8 20.8 5 17.5 4.5 12.2C4 6.8 7.5 3 12 3Z"
        )
        left = rng.randint(2, 95)
        size = rng.randint(14, 26)
        duration = rng.uniform(8.5, 13.5)
        delay = rng.uniform(0.0, 5.0)
        sway = rng.randint(-75, 75)
        svgs.append(
            f'<svg viewBox="0 0 24 24" class="petal{" once" if once else ""}" '
            f'style="left:{left}%;width:{size}px;height:{size}px;'
            f'animation-duration:{duration:.1f}s;animation-delay:{delay:.1f}s;'
            f'--dx:{sway}px">'
            f'<path d="{path_d}" fill="{fill}" fill-opacity="0.82"/></svg>'
        )
    return '<div aria-hidden="true" class="petal-layer">' + "".join(svgs) + "</div>"


st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500&family=Playfair+Display:ital,wght@0,500;0,600;0,700;1,400;1,500&family=Plus+Jakarta+Sans:wght@400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;
}

.stApp {
    background-color: #fbf8f3;
    color: #2b181e;
}

header[data-testid="stHeader"] {
    background: transparent;
}
#MainMenu, footer, [data-testid="stToolbar"] {
    visibility: hidden;
}

.block-container {
    max-width: 1140px;
    padding-top: 1.5rem;
    padding-bottom: 4rem;
}

h1, h2, h3, h4 {
    font-family: 'Playfair Display', Georgia, serif !important;
    color: #2b181e !important;
    letter-spacing: -0.015em;
}

/* SVG Falling Petals (compositor-only) */
.petal-layer {
    position: fixed;
    inset: 0;
    pointer-events: none;
    overflow: hidden;
    z-index: 30;
}
.petal {
    position: fixed;
    top: -28px;
    opacity: 0;
    animation-name: petalFall;
    animation-timing-function: ease-in-out;
    animation-iteration-count: infinite;
    filter: drop-shadow(0 3px 5px rgba(43, 24, 30, 0.14));
}
.petal.once {
    animation-iteration-count: 1;
    animation-fill-mode: both;
}
@keyframes petalFall {
    0%   { transform: translate3d(0, -8vh, 0) rotate(0deg); opacity: 0; }
    12%  { opacity: 0.85; }
    50%  { transform: translate3d(var(--dx), 48vh, 0) rotate(145deg); }
    88%  { opacity: 0.75; }
    100% { transform: translate3d(calc(var(--dx) * -0.5), 108vh, 0) rotate(290deg); opacity: 0; }
}

/* Gate Card */
.gate-shell {
    border: 1px solid #e8ddd1;
    background: #fffdf9;
    border-radius: 18px;
    overflow: hidden;
    box-shadow: 0 20px 60px rgba(68, 32, 40, 0.08);
    margin: 2rem auto 1.25rem;
}
.gate-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    align-items: stretch;
}
.gate-copy {
    padding: 48px 44px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
.gate-kicker {
    font-size: 12px;
    font-weight: 500;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #664d53;
    margin: 0;
}
.gate-title {
    font-family: 'Playfair Display', serif !important;
    font-size: clamp(28px, 3.6vw, 42px) !important;
    line-height: 1.15 !important;
    margin: 24px 0 22px !important;
    color: #2b181e !important;
}
.gate-poem p {
    font-family: 'Playfair Display', serif;
    font-style: italic;
    font-size: 19px;
    line-height: 1.7;
    color: #664d53;
    margin: 0 0 10px;
    opacity: 0;
    animation: fadeLine 0.9s cubic-bezier(0.16, 1, 0.3, 1) forwards;
}
.gate-poem p:nth-child(1) { animation-delay: 0.25s; }
.gate-poem p:nth-child(2) { animation-delay: 0.9s; }
.gate-poem p:nth-child(3) { animation-delay: 1.55s; }
.gate-poem p:nth-child(4) { animation-delay: 2.2s; }
@keyframes fadeLine {
    from { opacity: 0; transform: translate3d(0, 8px, 0); }
    to   { opacity: 1; transform: translate3d(0, 0, 0); }
}
.gate-meta {
    margin-top: 28px;
    padding-top: 18px;
    border-top: 1px solid #efe5da;
    font-size: 12px;
    color: #664d53;
}
.gate-media {
    background: #f5efe6;
    min-height: 440px;
    position: relative;
}
.gate-media img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}

/* Hero Split */
.hero-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 24px;
    align-items: stretch;
    margin-bottom: 24px;
}
.hero-card {
    background: #fffdf9;
    border: 1px solid #e8ddd1;
    border-radius: 18px;
    padding: 44px 40px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
}
.hero-kicker {
    font-size: 12px;
    font-weight: 500;
    letter-spacing: 0.18em;
    text-transform: uppercase;
    color: #664d53;
    margin: 0;
}
.hero-card h1 {
    font-size: clamp(36px, 4.4vw, 54px) !important;
    line-height: 1.08 !important;
    margin: 18px 0 16px !important;
}
.hero-lead {
    color: #664d53;
    font-size: 16px;
    line-height: 1.7;
    margin: 0;
}
.hero-foot {
    margin-top: 28px;
    padding-top: 18px;
    border-top: 1px solid #efe5da;
    font-family: 'Playfair Display', serif;
    font-style: italic;
    font-size: 16px;
    color: #b8233c;
}
.hero-photo {
    border-radius: 18px;
    border: 1px solid #e8ddd1;
    overflow: hidden;
    background: #f5efe6;
    min-height: 330px;
}
.hero-photo img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    display: block;
}

/* Editorial Section Header */
.section-kicker {
    font-size: 12px;
    font-weight: 500;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: #664d53;
    margin: 0 0 6px;
}
.keepsake-box {
    max-width: 720px;
    margin: 40px auto 28px;
    text-align: center;
    padding: 12px 16px;
}
.keepsake-box p {
    color: #664d53;
    font-size: 16px;
    line-height: 1.75;
    margin: 14px 0 0;
}
.keepsake-sign {
    font-family: 'Playfair Display', serif;
    font-style: italic;
    font-size: 20px !important;
    color: #b8233c !important;
}

/* Buttons */
.stButton > button {
    border-radius: 10px;
    border: 1px solid #dfd0c0;
    background: #fffdf9;
    color: #2b181e;
    font-weight: 500;
    padding: 0.55rem 1.35rem;
    transition: background 0.15s ease, border-color 0.15s ease, transform 0.15s ease;
}
.stButton > button:hover {
    background: #f5efe6;
    border-color: #b8233c;
    color: #b8233c;
    transform: translateY(-1px);
}
.stButton > button[kind="primary"], button[data-testid="stBaseButton-primary"] {
    background: #b8233c;
    color: #ffffff;
    border: 1px solid #9b1b31;
}
.stButton > button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover {
    background: #9b1b31;
    color: #ffffff;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] {
    gap: 24px;
    justify-content: center;
    border-bottom: 1px solid #e8ddd1;
    padding-bottom: 2px;
    margin-bottom: 24px;
}
.stTabs [data-baseweb="tab"] {
    background: transparent;
    border: none;
    padding: 10px 6px;
    color: #664d53;
    font-weight: 500;
    font-size: 15px;
}
.stTabs [aria-selected="true"] {
    color: #b8233c !important;
    border-bottom: 2px solid #b8233c !important;
}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {
    display: none;
}

/* Chat */
div[data-testid="stChatMessage"] {
    background: #fffdf9;
    border: 1px solid #e8ddd1;
    border-radius: 14px;
    padding: 14px 16px;
    margin-bottom: 10px;
}

@media (max-width: 820px) {
    .gate-grid, .hero-grid {
        grid-template-columns: 1fr;
    }
    .gate-copy, .hero-card {
        padding: 28px 24px;
    }
    .gate-media {
        min-height: 260px;
    }
}

@media (prefers-reduced-motion: reduce) {
    .petal { display: none; }
    .gate-poem p { opacity: 1; animation: none; }
}
</style>
""",
    unsafe_allow_html=True,
)


# ==================================================
# HOME WIDGETS
# ==================================================

def show_countdown():
    target = BIRTHDAY.isoformat()
    components.html(
        f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500&family=Playfair+Display:wght@500;600&family=Plus+Jakarta+Sans:wght@400;500&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    background: transparent;
    font-family: 'Plus Jakarta Sans', sans-serif;
    color: #2b181e;
  }}
  .strip {{
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 18px;
    padding: 22px 28px;
    border-radius: 16px;
    background: #fffdf9;
    border: 1px solid #e8ddd1;
  }}
  .kicker {{
    font-size: 11px;
    font-weight: 500;
    letter-spacing: 0.16em;
    text-transform: uppercase;
    color: #664d53;
    margin: 0;
  }}
  .heading {{
    font-family: 'Playfair Display', serif;
    font-size: 21px;
    font-weight: 500;
    margin: 4px 0 0;
    color: #2b181e;
  }}
  .units {{
    display: grid;
    grid-template-columns: repeat(4, minmax(76px, 1fr));
    gap: 12px;
  }}
  .box {{
    background: #fbf8f3;
    border: 1px solid #efe5da;
    border-radius: 10px;
    padding: 12px 10px;
    text-align: center;
  }}
  .num {{
    font-family: 'JetBrains Mono', monospace;
    font-variant-numeric: tabular-nums;
    font-size: 28px;
    font-weight: 500;
    color: #b8233c;
    line-height: 1.1;
  }}
  .lab {{
    font-size: 12px;
    color: #664d53;
    margin-top: 4px;
  }}
  .celebrate {{
    width: 100%;
    text-align: center;
    padding: 10px 0;
  }}
  .celebrate h2 {{
    font-family: 'Playfair Display', serif;
    font-size: 30px;
    color: #b8233c;
    margin: 0 0 6px;
  }}
  .celebrate p {{
    margin: 0;
    font-size: 14px;
    color: #664d53;
  }}
  @media (max-width: 640px) {{
    .strip {{ padding: 18px; }}
    .units {{ width: 100%; grid-template-columns: repeat(4, 1fr); gap: 8px; }}
    .num {{ font-size: 22px; }}
  }}
</style>
</head>
<body>
  <div class="strip" id="strip">
    <div>
      <p class="kicker">Countdown to December 23, 2026</p>
      <p class="heading">Until your birthday arrives</p>
    </div>
    <div class="units">
      <div class="box"><div class="num" id="d">0</div><div class="lab">Days</div></div>
      <div class="box"><div class="num" id="h">00</div><div class="lab">Hours</div></div>
      <div class="box"><div class="num" id="m">00</div><div class="lab">Minutes</div></div>
      <div class="box"><div class="num" id="s">00</div><div class="lab">Seconds</div></div>
    </div>
  </div>
  <script>
    const target = new Date("{target}T00:00:00");
    const pad = n => String(n).padStart(2, "0");
    function tick() {{
      const diff = target - new Date();
      if (diff <= 0) {{
        document.getElementById("strip").innerHTML =
          '<div class="celebrate"><h2>Happy Birthday, {html.escape(HER_NAME)}</h2><p>Wishing you a year filled with sunlit mornings, roses, and quiet joy.</p></div>';
        return;
      }}
      document.getElementById("d").textContent = Math.floor(diff / 864e5);
      document.getElementById("h").textContent = pad(Math.floor(diff / 36e5) % 24);
      document.getElementById("m").textContent = pad(Math.floor(diff / 6e4) % 60);
      document.getElementById("s").textContent = pad(Math.floor(diff / 1e3) % 60);
    }}
    tick();
    setInterval(tick, 1000);
  </script>
</body>
</html>
""",
        height=135,
    )


def show_reasons():
    cards_html = []
    for idx, (title, text) in enumerate(REASONS):
        is_rose = idx % 2 == 0
        front_cls = "front rose" if is_rose else "front sunflower"
        note_type = "Rose Note" if is_rose else "Sunflower Note"
        bar_color = "#b8233c" if is_rose else "#d98a16"
        cards_html.append(
            f'<div class="flip" tabindex="0" onclick="this.classList.toggle(\'on\')" '
            f'onkeydown="if(event.key===\'Enter\'||event.key===\' \'){{event.preventDefault();this.classList.toggle(\'on\')}}" '
            f'role="button" aria-label="{html.escape(title)}">'
            f'<div class="in">'
            f'<div class="f {front_cls}">'
            f'<div class="meta"><span>0{idx + 1}</span><span>{note_type}</span></div>'
            f'<div><div class="title">{html.escape(title)}</div><div class="hint">Tap to turn card</div></div>'
            f'</div>'
            f'<div class="f back">'
            f'<div class="meta-back"><span>{html.escape(title)}</span><span>Tap to close</span></div>'
            f'<div class="quote">“{html.escape(text)}”</div>'
            f'<div class="bar" style="background:{bar_color}"></div>'
            f'</div>'
            f'</div></div>'
        )

    rows = (len(REASONS) + 2) // 3
    components.html(
        """
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@0,600;1,500&family=Plus+Jakarta+Sans:wght@400;500&display=swap" rel="stylesheet">
<style>
  * { box-sizing: border-box; }
  body { margin: 0; padding: 6px 2px 14px; background: transparent; font-family: 'Plus Jakarta Sans', sans-serif; }
  .grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 18px; }
  .flip { height: 190px; perspective: 1000px; cursor: pointer; outline: none; border-radius: 14px; }
  .flip:focus-visible { outline: 2px solid #b8233c; outline-offset: 4px; }
  .in { position: relative; width: 100%; height: 100%; transition: transform .55s cubic-bezier(.16,1,.3,1); transform-style: preserve-3d; }
  .flip.on .in { transform: rotateY(180deg); }
  .f {
    position: absolute; inset: 0; border-radius: 14px; backface-visibility: hidden;
    padding: 22px; display: flex; flex-direction: column; justify-content: space-between;
  }
  .front { color: #ffffff; }
  .front.rose { background: #b8233c; border: 1px solid #9b1b31; }
  .front.sunflower { background: #d98a16; border: 1px solid #c2790f; }
  .meta { display: flex; justify-content: space-between; font-size: 11px; letter-spacing: 0.14em; text-transform: uppercase; opacity: 0.9; }
  .title { font-family: 'Playfair Display', serif; font-size: 22px; font-weight: 600; }
  .hint { font-size: 12px; opacity: 0.85; margin-top: 6px; }
  .back {
    background: #fffdf9; color: #2b181e; border: 1px solid #e8ddd1;
    transform: rotateY(180deg); box-shadow: 0 8px 24px rgba(68,32,40,0.06);
  }
  .meta-back { display: flex; justify-content: space-between; font-size: 12px; color: #664d53; }
  .meta-back span:first-child { font-weight: 600; color: #2b181e; }
  .quote { font-family: 'Playfair Display', serif; font-style: italic; font-size: 17px; line-height: 1.5; color: #2b181e; }
  .bar { width: 38px; height: 2px; }
  @media (max-width: 720px) { .grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
  @media (max-width: 480px) { .grid { grid-template-columns: 1fr; } }
  @media (prefers-reduced-motion: reduce) { .in { transition: none; } }
</style>
</head>
<body>
  <div class="grid">""" + "".join(cards_html) + """</div>
</body>
</html>
""",
        height=rows * 212 + 24,
    )


def show_letter():
    paragraphs = "".join(
        f'<p style="animation-delay:{0.15 + i * 0.35}s">{html.escape(line)}</p>'
        for i, line in enumerate(LETTER)
    )
    components.html(
        f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:ital,wght@1,400;1,500&family=Plus+Jakarta+Sans:wght@400;500&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; padding: 8px 4px 20px; background: transparent; }}
  .paper {{
    max-width: 720px;
    margin: 0 auto;
    padding: 44px 48px;
    border-radius: 14px;
    border: 1px solid #e5d6c6;
    background-color: #fffdf9;
    background-image: repeating-linear-gradient(to bottom, transparent 0 35px, #efe4d8 35px 36px);
    box-shadow: 0 18px 45px rgba(68, 32, 40, 0.08);
  }}
  .header {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 12px;
    color: #664d53;
    border-bottom: 1px solid #efe4d8;
    padding-bottom: 14px;
    margin-bottom: 28px;
  }}
  p {{
    font-family: 'Playfair Display', serif;
    font-style: italic;
    font-size: 21px;
    line-height: 36px;
    color: #3a2027;
    margin: 0 0 36px;
    opacity: 0;
    animation: reveal 0.9s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }}
  p:last-child {{ margin-bottom: 0; }}
  @keyframes reveal {{
    from {{ opacity: 0; transform: translate3d(0, 8px, 0); }}
    to   {{ opacity: 1; transform: translate3d(0, 0, 0); }}
  }}
  @media (max-width: 580px) {{
    .paper {{ padding: 28px 22px; }}
    p {{ font-size: 18px; }}
  }}
  @media (prefers-reduced-motion: reduce) {{
    p {{ opacity: 1; animation: none; }}
  }}
</style>
</head>
<body>
  <article class="paper">
    <div class="header">Personal Stationery · Written for {html.escape(HER_NAME)}</div>
    {paragraphs}
  </article>
</body>
</html>
""",
        height=len(LETTER) * 105 + 140,
        scrolling=True,
    )


# ==================================================
# MEMORIES: TWO-PAGE SCRAPBOOK + LIGHTBOX
# ==================================================

def build_gallery_html(photos: tuple[str, ...]) -> str:
    default_notes = [
        "Some moments are too beautiful to be forgotten.",
        "A little memory, a lifetime of smiles.",
        "If happiness had a photograph, it would look like this.",
        "I wish we could pause time right here.",
        "One of my favourite pages in our story.",
        "The smallest moments often become the biggest memories.",
        "A soft little reminder of how lovely life can be.",
        "This one deserves a place in our forever collection.",
        "A page I would happily turn back to again and again.",
        "Even ordinary days become magic with the right person.",
        "Keeping this moment safe, somewhere close to my heart.",
        "A smile, a memory, and a thousand unspoken feelings.",
        "Some pictures say everything without saying a word.",
        "If I could frame a feeling, it would be this one.",
        "A tiny piece of happiness tucked into our story.",
        "Proof that the best memories are made in little moments.",
        "This memory still feels warm, no matter when I see it.",
        "One more reason to be grateful for this chapter.",
        "A beautiful moment, saved from the rush of time.",
        "Turning this page always brings a little smile.",
    ]

    photo_items = []
    seen_images = set()
    used_notes = set()
    for idx, photo_str in enumerate(photos):
        path = Path(photo_str)
        fingerprint = image_fingerprint(path)
        if not fingerprint or fingerprint in seen_images:
            continue
        seen_images.add(fingerprint)

        data_uri = image_to_data_uri(path)
        if not data_uri:
            continue

        # Never expose technical PDF/cache filenames in the scrapbook.
        title = f"Little memory {len(photo_items) + 1:02d}"
        note = CAPTIONS.get(path.name, "").strip()
        if not note or note.casefold() in used_notes:
            note = default_notes[len(photo_items) % len(default_notes)]

        # Add a distinct handwritten-style memory number to EVERY note.
        # This guarantees uniqueness even when captions or fallback text repeat.
        note = f"{note.rstrip(' .')}  ·  Memory {len(photo_items) + 1:02d}"
        while note.casefold() in used_notes:
            note = f"{note} ✿"
        used_notes.add(note.casefold())

        photo_items.append({
            "image": data_uri,
            "note": note,
            "name": title,
        })

    if not photo_items:
        return """
        <div style="padding:60px;text-align:center;background:#fffaf2;color:#2b181e;font-family:Georgia,serif;border-radius:16px;">
            <h2>Your memory diary is waiting</h2>
            <p style="color:#664d53;">Upload a photo above or add files to assets/photos.</p>
        </div>
        """

    diary_pages = ["""
    <div class="paper-page intro-page">
        <div class="page-kicker">A LITTLE WORLD, MADE FOR YOU</div>
        <div class="letter-flower">✿</div>
        <h2>Dear Nabu,</h2>
        <p>Some moments deserve more than a place in our camera roll.</p>
        <p>So here's a little book of smiles, silly days, favourite memories,
        and all the tiny things that make this story ours.</p>
        <p>Turn each page slowly. There's a little piece of love tucked into every one.</p>
        <div class="signature">With love, always ♡</div>
        <div class="page-footer">Our little story · 01</div>
    </div>
    """]
    for i in range(0, len(photo_items), 4):
        page_items = photo_items[i:i + 4]
        cards = ""
        for item in page_items:
            safe_note = html.escape(item["note"])
            safe_name = html.escape(item["name"])
            cards += f"""
            <div class="memory-card" onclick="openLightbox(this)" data-title="{safe_name}" data-note="{safe_note}">
                <div class="tape"></div>
                <div class="photo-frame">
                    <img src="{item['image']}" alt="{safe_name}" loading="eager" decoding="async" onerror="this.style.display='none'; this.parentElement.innerHTML='<span class=&quot;image-error&quot;>Photo could not be loaded</span>';">
                </div>
                <div class="memory-note">{safe_note}</div>
            </div>
            """
        diary_pages.append(f"""
        <div class="paper-page collage-page">
            <div class="page-kicker">LITTLE MOMENTS · {len(diary_pages) + 1:02d}</div>
            <div class="photo-layout">{cards}</div>
            <div class="page-footer">Pages of us · {len(diary_pages) + 1:02d}</div>
        </div>
        """)

    if len(diary_pages) % 2 != 0:
        diary_pages.append("""
        <div class="paper-page ending-page">
            <div class="page-kicker">TO BE CONTINUED</div>
            <div class="ending-title">Forever a favourite chapter</div>
            <div class="ending-note">Because the best stories are never really finished.</div>
            <div class="page-footer">The end? Never ♡</div>
        </div>
        """)
    pages_json = json.dumps(diary_pages)

    template = r"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@500&family=Playfair+Display:ital,wght@0,500;0,600;1,400;1,500&family=Plus+Jakarta+Sans:wght@400;500&display=swap" rel="stylesheet">
    <style>
    * { box-sizing: border-box; }
    body {
        margin: 0;
        padding: 26px 18px 30px;
        background: radial-gradient(ellipse at 50% 42%, #465078 0%, #303957 58%, #242c47 100%);
        border-radius: 16px;
        font-family: 'Plus Jakarta Sans', sans-serif;
        color: #f8f5f1;
    }
    .gallery-heading { text-align:center; margin: 4px auto 46px; color:#fff; }
    .gallery-heading h1 { margin:0; font-size:clamp(30px,5vw,48px); font-weight:700; letter-spacing:-.04em; }
    .gallery-heading p { margin:12px 0 0; color:#e4dfec; font-family:'Playfair Display',serif; font-size:17px; font-style:italic; }
    .gallery-heading small { display:block; margin-top:10px; color:#d2d2e2; font-size:11px; letter-spacing:.12em; text-transform:uppercase; }
    .book-area { width:100%; max-width:1280px; margin:auto; perspective:1800px; }
    .book { position:relative; display:flex; width:100%; min-height:760px; border-radius:16px; transform-style:preserve-3d; filter:drop-shadow(0 28px 34px rgba(0,0,0,.28)); }
    .book::before, .book::after { content:""; position:absolute; z-index:-1; top:10px; bottom:-10px; left:3%; right:-1%; border-radius:16px; background:#d9d2c8; box-shadow:0 8px 0 #b8b1aa, 0 15px 0 #e8e1d8; transform:rotate(1.1deg); }
    .book::after { top:18px; bottom:-18px; left:5%; right:-2%; background:#c8c2bc; opacity:.65; transform:rotate(2deg); }
    .paper-page { position:relative; width:50%; min-height:760px; padding:32px 28px 56px; overflow:hidden; background-color:#fffaf2; background-image:radial-gradient(#dfd0c0 .65px,transparent .65px); background-size:12px 12px; border:1px solid #dfd0c0; }
    .paper-page:first-child { border-radius:14px 0 0 14px; box-shadow:inset -16px 0 22px rgba(68,32,40,.08); }
    .paper-page:last-child { border-radius:0 14px 14px 0; box-shadow:inset 16px 0 22px rgba(68,32,40,.08); }
    .paper-page:first-child {
        border-radius: 12px 0 0 12px;
        box-shadow: inset -12px 0 20px rgba(68, 32, 40, 0.07);
    }
    .paper-page:last-child {
        border-radius: 0 12px 12px 0;
        box-shadow: inset 12px 0 20px rgba(68, 32, 40, 0.07);
    }
    .page-kicker {
        text-align: center;
        font-size: 11px;
        letter-spacing: 0.22em;
        color: #664d53;
        margin-bottom: 24px;
    }
    .photo-layout { display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); align-items:start; gap:18px 14px; width:100%; padding:0 4px; }
    .memory-card { position:relative; width:100%; min-width:0; margin:0 auto; padding:12px 12px 14px;
        background: #ffffff;
        border: 1px solid #efe5da;
        box-shadow: 0 6px 18px rgba(43, 24, 30, 0.12);
        transform: rotate(-1.5deg);
        text-align: center;
        cursor: pointer;
        transition: transform 0.2s ease;
    }
    .memory-card:hover {
        transform: scale(1.02) rotate(0deg);
    }
    .memory-card:nth-child(even) {
        transform: rotate(1.5deg);
        margin-top: 18px;
    }
    .memory-card:nth-child(even):hover {
        transform: scale(1.02) rotate(0deg);
    }
    .tape {
        position: absolute;
        top: -9px;
        left: 34%;
        width: 32%;
        height: 17px;
        background: rgba(214, 193, 169, 0.72);
        transform: rotate(-3deg);
        z-index: 2;
    }
    .photo-frame {
        width: 100%;
        aspect-ratio: 4 / 3;
        background: #f5efe6;
        overflow: hidden;
        display: flex;
        align-items: center;
        justify-content: center;
    }
    .photo-frame img {
        width: 100%;
        height: 100%;
        object-fit: contain;
        display: block;
    }
    .image-error { display:flex; width:100%; height:100%; min-height:120px; align-items:center; justify-content:center; padding:16px; color:#8b3447; font:italic 14px 'Playfair Display',serif; text-align:center; background:#f5efe6; }
    .memory-note {
        margin-top: 10px;
        min-height: 54px;
        padding: 2px 5px 0;
        color: #2b181e;
        font-family: 'Playfair Display', serif;
        font-size: 12px;
        line-height: 21px;
        font-style: italic;
        text-align: left;
        overflow-wrap: break-word !important;
        word-break: normal !important;
        white-space: normal !important;
        writing-mode: horizontal-tb !important;
        text-orientation: mixed !important;
        direction: ltr !important;
        width: 100%;
        display: block;
        text-align: left;
        background-image: repeating-linear-gradient(
            to bottom,
            transparent 0,
            transparent 30px,
            rgba(190, 166, 148, 0.42) 30px,
            rgba(190, 166, 148, 0.42) 31px
        );
    }
    .memory-name {
        color: #664d53;
        font-size: 10px;
        margin-top: 6px;
        letter-spacing: 0.06em;
    }
    .intro-page { display:flex; flex-direction:column; justify-content:center; padding:58px 58px 72px; }
    .intro-page .page-kicker { margin-bottom:42px; }
    .intro-page h2 { font-family:'Playfair Display',serif; font-size:clamp(28px,3vw,42px); font-weight:500; font-style:italic; color:#35232a; margin:0 0 24px; }
    .intro-page p { font-family:'Playfair Display',serif; font-size:clamp(16px,1.5vw,21px); line-height:1.9; color:#604b50; font-style:italic; }
    .letter-flower { font-size:42px; color:#9c3347; margin-bottom:14px; }
    .signature { margin-top:32px; font-family:'Playfair Display',serif; font-size:20px; font-style:italic; color:#8b3447; }
    .collage-page .page-kicker { margin-bottom:18px; }
    .page-footer {
        position: absolute;
        bottom: 14px;
        left: 0;
        right: 0;
        text-align: center;
        color: #8a7068;
        font-size: 11px;
        font-style: italic;
    }
    .ending-page {
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        text-align: center;
    }
    .ending-title {
        font-family: 'Playfair Display', serif;
        font-size: 28px;
        font-style: italic;
        margin: 10px 0 14px;
        color: #2b181e;
    }
    .ending-note {
        font-size: 14px;
        line-height: 1.75;
        max-width: 240px;
        color: #664d53;
    }
    .turning-page {
        position: absolute;
        top: 0;
        width: 50%;
        height: 100%;
        min-height: 760px;
        z-index: 5;
        overflow: hidden;
        background: #fffaf2;
        backface-visibility: hidden;
        transform-style: preserve-3d;
        display: none;
    }
    .turning-page.forward { right: 0; transform-origin: left center; }
    .turning-page.backward { left: 0; transform-origin: right center; }
    .turning-page.active { display: block; transition: transform .7s ease-in-out; }
    .turning-page.forward.flip { transform: rotateY(-180deg); }
    .turning-page.backward.flip { transform: rotateY(180deg); }
    .book-controls {
        display: flex;
        justify-content: center;
        align-items: center;
        gap: 18px;
        margin: 22px 0 4px;
    }
    .book-controls button {
        background: rgba(255,255,255,.13);
        color: #fbf8f3;
        border: 1px solid rgba(255,255,255,.3);
        border-radius: 8px;
        padding: 10px 20px;
        font-family: 'Plus Jakarta Sans', sans-serif;
        font-size: 13px;
        font-weight: 500;
        cursor: pointer;
        transition: background .15s ease;
    }
    .book-controls button:hover { background: rgba(255,255,255,.24); }
    .book-controls button:disabled { opacity: .4; cursor: not-allowed; }
    #page-count {
        color: #e8ddd1;
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px;
        min-width: 110px;
        text-align: center;
    }
    /* Lightbox */
    .lightbox {
        display: none;
        position: fixed;
        inset: 0;
        z-index: 50;
        background: rgba(28, 14, 18, 0.88);
        align-items: center;
        justify-content: center;
        padding: 18px;
    }
    .lightbox.open { display: flex; }
    .lb-card {
        position: relative;
        max-width: 720px;
        width: 100%;
        background: #fffdf9;
        border-radius: 14px;
        overflow: hidden;
        border: 1px solid #e8ddd1;
    }
    .lb-card img {
        width: 100%;
        max-height: 68vh;
        object-fit: contain;
        background: #f5efe6;
        display: block;
    }
    .lb-caption { padding: 18px 22px; text-align: center; }
    .lb-caption h4 { font-family: 'Playfair Display', serif; margin: 0 0 6px; font-size: 20px; color: #2b181e; }
    .lb-caption p { font-family: 'Playfair Display', serif; font-style: italic; margin: 0; font-size: 15px; color: #664d53; }
    .lb-close {
        position: absolute;
        top: 10px;
        right: 10px;
        background: rgba(43, 24, 30, 0.82);
        color: #fff;
        border: none;
        border-radius: 999px;
        width: 34px;
        height: 34px;
        font-size: 18px;
        cursor: pointer;
    }
    @media (max-width: 680px) {
        .book { flex-direction: column; min-height: auto; }
        .paper-page { width: 100%; min-height: 760px; padding: 28px 20px 54px; }
        .paper-page:first-child { border-radius: 12px 12px 0 0; }
        .paper-page:last-child { border-radius: 0 0 12px 12px; }
        .photo-layout { grid-template-columns: repeat(2,minmax(0,1fr)); gap:12px 9px; }
        .memory-card { max-width: 100%; padding:9px 8px 11px; }
        .photo-frame { width:100%; aspect-ratio:4 / 3; }
        .photo-frame img { width:100%; height:100%; object-fit:contain; }
        .memory-note { min-height:48px; font-size:11px; line-height:18px; }
        .intro-page { padding:38px 28px 58px; }
        .gallery-heading { margin-bottom:30px; }
        .turning-page { display: none !important; }
    }
    </style>
    </head>
    <body>
    <header class="gallery-heading">
        <h1>Love Story</h1>
        <small>♡ &nbsp; A scrapbook of our favourite memories</small>
        <p>pov: you found a little place where every moment stays ✨</p>
    </header>
    <div class="book-area">
        <div class="book" id="book">
            <div id="left-page" class="paper-page"></div>
            <div id="right-page" class="paper-page"></div>
            <div id="turning-page" class="turning-page"></div>
        </div>
    </div>
    <div class="book-controls">
        <button id="previous">← Previous</button>
        <span id="page-count"></span>
        <button id="next">Next →</button>
    </div>

    <div class="lightbox" id="lightbox" onclick="closeLightbox()">
        <div class="lb-card" onclick="event.stopPropagation()">
            <button class="lb-close" onclick="closeLightbox()" aria-label="Close">×</button>
            <img id="lb-img" src="" alt="">
            <div class="lb-caption">
                <h4 id="lb-title"></h4>
                <p id="lb-note"></p>
            </div>
        </div>
    </div>

    <script>
    const pages = __PAGES__;
    let spread = 0;
    let busy = false;
    const left = document.getElementById("left-page");
    const right = document.getElementById("right-page");
    const leaf = document.getElementById("turning-page");

    function renderSpread() {
        left.innerHTML = pages[spread * 2] || "";
        right.innerHTML = pages[spread * 2 + 1] || "";
        const total = Math.max(1, Math.ceil(pages.length / 2));
        document.getElementById("page-count").textContent = `Spread ${spread + 1} of ${total}`;
        document.getElementById("previous").disabled = spread === 0;
        document.getElementById("next").disabled = spread >= total - 1;
    }

    function flip(direction) {
        if (busy) return;
        const total = Math.ceil(pages.length / 2);
        const nextSpread = spread + direction;
        if (nextSpread < 0 || nextSpread >= total) return;

        if (window.innerWidth <= 680) {
            spread = nextSpread;
            renderSpread();
            return;
        }

        busy = true;
        leaf.className = "turning-page";
        if (direction === 1) {
            leaf.classList.add("forward");
            leaf.innerHTML = right.innerHTML;
        } else {
            leaf.classList.add("backward");
            leaf.innerHTML = left.innerHTML;
        }
        leaf.style.transform = "rotateY(0deg)";
        leaf.style.display = "block";
        void leaf.offsetWidth;
        leaf.classList.add("active");
        void leaf.offsetWidth;
        leaf.classList.add("flip");

        setTimeout(() => {
            spread = nextSpread;
            renderSpread();
            leaf.className = "turning-page";
            leaf.innerHTML = "";
            leaf.style.display = "none";
            leaf.style.transform = "";
            busy = false;
        }, 720);
    }

    function openLightbox(el) {
        document.getElementById("lb-img").src = el.querySelector("img").src;
        document.getElementById("lb-img").alt = el.dataset.title;
        document.getElementById("lb-title").textContent = el.dataset.title;
        document.getElementById("lb-note").textContent = el.dataset.note;
        document.getElementById("lightbox").classList.add("open");
    }

    function closeLightbox() {
        document.getElementById("lightbox").classList.remove("open");
    }

    document.getElementById("next").addEventListener("click", () => flip(1));
    document.getElementById("previous").addEventListener("click", () => flip(-1));

    document.addEventListener("keydown", event => {
        if (event.key === "Escape") closeLightbox();
        if (event.key === "ArrowRight") flip(1);
        if (event.key === "ArrowLeft") flip(-1);
    });

    let touchStart = 0;
    document.getElementById("book").addEventListener("touchstart", event => {
        touchStart = event.changedTouches[0].screenX;
    }, {passive: true});
    document.getElementById("book").addEventListener("touchend", event => {
        const diff = event.changedTouches[0].screenX - touchStart;
        if (diff < -45) flip(1);
        if (diff > 45) flip(-1);
    }, {passive: true});

    renderSpread();
    </script>
    </body>
    </html>
    """
    return template.replace("__PAGES__", pages_json)


def show_memories():
    st.markdown('<p class="section-kicker">A Little Book of Us</p>', unsafe_allow_html=True)
    st.markdown("## Pages of Us")
    st.caption("Turn the pages slowly, tap any photograph to enlarge it, or add your own memories below.")

    with st.expander("Add a photo memory to assets/photos"):
        uploaded = st.file_uploader(
            "Choose a photo (JPG, PNG, or WEBP)",
            type=["jpg", "jpeg", "png", "webp"],
            key="nabu_memory_uploader",
        )
        custom_caption = st.text_input(
            "Caption for this memory (optional)",
            key="nabu_memory_caption",
            placeholder="Write a short memory about this day...",
        )
        if uploaded is not None and st.button("Save Photo to Book", type="primary"):
            safe_name = Path(uploaded.name).name
            dest = PHOTO_DIR / safe_name
            dest.write_bytes(uploaded.getbuffer())
            if custom_caption.strip():
                CAPTIONS[safe_name] = custom_caption.strip()
            st.success(f"Added {safe_name} to your memory book.")
            st.rerun()

    photos = get_all_photos()
    diary_html = build_gallery_html(tuple(str(p) for p in photos))
    components.html(diary_html, height=900, scrolling=True)


# ==================================================
# CHATBOT (GEMINI API)
# ==================================================

GREETING = (
    "Hellooo! I'm so happy you're here! "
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
""".strip()


def get_gemini_client():
    api_key = st.secrets.get("GEMINI_API_KEY", "") or os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        return None
    try:
        return genai.Client(api_key=api_key)
    except Exception as error:
        st.error(f"Gemini connection error: {error}")
        return None


def ask_gemini(client, history):
    recent = history[-12:]
    contents = [
        types.Content(
            role="model" if m["role"] == "assistant" else "user",
            parts=[types.Part.from_text(text=m["content"])],
        )
        for m in recent
    ]
    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT),
    )
    return (response.text or "").strip() or "I'm listening!"


def show_chatbot():
    st.markdown('<p class="section-kicker">Always Listening</p>', unsafe_allow_html=True)
    st.markdown("## Hello, Sunshine")
    st.caption("Tell me about your day in English or Hinglish. I am all ears.")

    client = get_gemini_client()
    if client is None:
        st.warning(
            "The companion is asleep. Add GEMINI_API_KEY in "
            "Streamlit Cloud -> Settings -> Secrets to wake it up."
        )
        return

    if "nabu_chat_history" not in st.session_state:
        st.session_state.nabu_chat_history = [{"role": "assistant", "content": GREETING}]
    history = st.session_state.nabu_chat_history

    _, clear_col = st.columns([5, 1])
    with clear_col:
        if st.button("Clear chat", key="clear_nabu_chat", use_container_width=True):
            st.session_state.nabu_chat_history = [{"role": "assistant", "content": GREETING}]
            st.rerun()

    for message in history:
        avatar = "🌻" if message["role"] == "assistant" else "🌹"
        with st.chat_message(message["role"], avatar=avatar):
            st.markdown(message["content"])

    pending = st.session_state.pop("nabu_pending", None)
    if len(history) <= 1:
        starters = ["Tell me something sweet", "I had a long day", "Make me laugh"]
        for col, text in zip(st.columns(len(starters)), starters):
            if col.button(text, key=f"starter_{text}", use_container_width=True):
                st.session_state["nabu_pending"] = text
                st.rerun()

    prompt = st.chat_input("Write whatever's on your mind...") or pending
    if not prompt:
        return

    history.append({"role": "user", "content": prompt})
    with st.chat_message("user", avatar="🌹"):
        st.markdown(prompt)

    with st.chat_message("assistant", avatar="🌻"):
        with st.spinner("Thinking of something lovely..."):
            try:
                answer = ask_gemini(client, history)
            except Exception as error:
                print("GEMINI ERROR:", repr(error))
                answer = "I'm having a tiny technical hiccup right now. Could you try sending that again?"
        st.markdown(answer)

    history.append({"role": "assistant", "content": answer})


# ==================================================
# FIRST SCREEN: THE SEALED INVITATION GATE
# ==================================================

if not st.session_state.get("nabu_entered"):
    st.markdown(make_petal_drift(count=14, once=False), unsafe_allow_html=True)

    gate_photo = find_floral_image("gate_floral_letter")
    gate_uri = image_to_data_uri(gate_photo) if gate_photo else None
    gate_media_html = (
        f'<img src="{gate_uri}" alt="Crimson roses and golden sunflowers framing a sealed envelope">'
        if gate_uri
        else '<div style="display:flex;align-items:center;justify-content:center;height:100%;padding:40px;font-family:\'Playfair Display\',serif;font-style:italic;font-size:20px;color:#664d53;text-align:center;">Sunflowers &amp; Velvet Roses for '
        + html.escape(HER_NAME)
        + "</div>"
    )

    st.markdown(
        f"""
<div class="gate-shell">
  <div class="gate-grid">
    <div class="gate-copy">
      <div>
        <p class="gate-kicker">For {html.escape(HER_NAME)} · December 23, 2026</p>
        <h1 class="gate-title">A little universe, made just for you, {html.escape(HER_NAME)}</h1>
        <div class="gate-poem">
          <p>Some people enter our lives quietly,</p>
          <p>and somehow make everything more beautiful.</p>
          <p>Some memories deserve more than photographs.</p>
          <p>So here is a place to keep them.</p>
        </div>
      </div>
      <div class="gate-meta">Sunflowers · Velvet Roses · Memories</div>
    </div>
    <div class="gate-media">{gate_media_html}</div>
  </div>
</div>
""",
        unsafe_allow_html=True,
    )

    _, middle, _ = st.columns([1, 1, 1])
    with middle:
        if st.button("Open Nabuverse →", type="primary", use_container_width=True):
            st.session_state["nabu_entered"] = True
            st.rerun()
    st.stop()


# ==================================================
# MAIN EXPERIENCE
# ==================================================

if not st.session_state.get("nabu_shower_done"):
    st.session_state["nabu_shower_done"] = True
    st.markdown(make_petal_drift(count=20, once=True), unsafe_allow_html=True)

if date.today() == BIRTHDAY and not st.session_state.get("nabu_celebrated"):
    st.session_state["nabu_celebrated"] = True
    st.balloons()

hero_photo = find_floral_image("hero_roses_sunflowers")
hero_uri = image_to_data_uri(hero_photo) if hero_photo else None
hero_media_html = (
    f'<img src="{hero_uri}" alt="Sunlit bouquet of golden sunflowers and crimson garden roses">'
    if hero_uri
    else '<div style="display:flex;align-items:center;justify-content:center;height:100%;padding:40px;font-family:\'Playfair Display\',serif;font-style:italic;font-size:20px;color:#664d53;">Sunflowers &amp; Roses</div>'
)

st.markdown(
    f"""
<div class="hero-grid">
  <div class="hero-card">
    <div>
      <p class="hero-kicker">For {html.escape(HER_NAME)} · December 23, 2026</p>
      <h1>Welcome to Nabuverse</h1>
      <p class="hero-lead">
        Memories, smiles, little surprises, and you — gathered in a quiet garden of
        golden sunflowers and crimson roses.
      </p>
    </div>
    <div class="hero-foot">Take your time, {html.escape(HER_NAME)}. This place is yours.</div>
  </div>
  <div class="hero-photo">{hero_media_html}</div>
</div>
""",
    unsafe_allow_html=True,
)

home_tab, memories_tab, chat_tab = st.tabs(["Home", "Memories", "Companion"])

with home_tab:
    show_countdown()

    st.markdown(
        f"""
<div class="keepsake-box">
  <p class="section-kicker">Made of Little Things</p>
  <h2>For the moments worth keeping</h2>
  <p>
    Every photograph has a story and every smile has a memory. This little universe
    collects the moments, the laughter, and the small things that make life special.
  </p>
  <p class="keepsake-sign">Take your time, {html.escape(HER_NAME)}. This place is yours.</p>
</div>
""",
        unsafe_allow_html=True,
    )

    st.divider()
    st.markdown('<p class="section-kicker">Six Keepsake Notes</p>', unsafe_allow_html=True)
    st.markdown("## Things I like about you")
    st.caption("Select any card to turn it over and read what makes you unforgettable.")
    show_reasons()

    st.divider()
    st.markdown('<p class="section-kicker">Personal Stationery</p>', unsafe_allow_html=True)
    st.markdown("## A letter for you")
    if st.session_state.get("nabu_letter_open"):
        show_letter()
        if st.button("Fold letter", key="fold_letter_btn"):
            st.session_state["nabu_letter_open"] = False
            st.rerun()
    else:
        if st.button("Open Your Letter", type="primary", key="open_letter_btn"):
            st.session_state["nabu_letter_open"] = True
            st.rerun()

    st.write("")
    col_btn, _ = st.columns([1, 3])
    with col_btn:
        if st.button("Surprise Me", use_container_width=True):
            st.toast(random.choice(SURPRISES))
            st.markdown(make_petal_drift(count=18, once=True), unsafe_allow_html=True)

with memories_tab:
    show_memories()

with chat_tab:
    show_chatbot()

st.markdown(
    f"<p style='text-align:center;color:#664d53;font-size:12px;margin-top:44px;padding-top:20px;border-top:1px solid #e8ddd1;'>"
    f"Nabuverse · Made with care for {html.escape(HER_NAME)}</p>",
    unsafe_allow_html=True,
)
