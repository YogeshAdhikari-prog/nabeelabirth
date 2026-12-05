import base64
import hashlib
import html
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

# --- FLOWER ART START ---
import math

FLOWER_DIR = ROOT / "assets" / "flowers"
FLOWER_DIR.mkdir(parents=True, exist_ok=True)

ROSE_PETAL_SVG = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 60 80"><defs>'
    '<radialGradient id="g" cx="38%" cy="28%" r="85%">'
    '<stop offset="0" stop-color="#ff6b7d"/><stop offset=".5" stop-color="#d1122f"/>'
    '<stop offset="1" stop-color="#6e0014"/></radialGradient></defs>'
    '<path d="M30 3C45 6 59 30 54 52C50 68 40 78 30 78C20 78 10 68 6 52C1 30 15 6 30 3Z" fill="url(#g)"/>'
    '<path d="M30 8V74" stroke="#ff9aa8" stroke-opacity=".3" stroke-width="1.2" fill="none"/>'
    '<path d="M30 20C22 30 16 42 15 56M30 20C38 30 44 42 45 56" stroke="#ff9aa8" '
    'stroke-opacity=".2" stroke-width="1" fill="none"/>'
    '<ellipse cx="22" cy="20" rx="9" ry="14" fill="#fff" opacity=".18" transform="rotate(-18 22 20)"/></svg>'
)


def _blossom_svg():
    petal = "M0 -2C-16 -10 -20 -36 -9 -46L0 -39L9 -46C20 -36 16 -10 0 -2Z"
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-50 -50 100 100"><defs>'
        '<linearGradient id="p" x1="0" y1="1" x2="0" y2="0">'
        '<stop offset="0" stop-color="#ec5f8d"/><stop offset=".5" stop-color="#ffb6cb"/>'
        '<stop offset="1" stop-color="#fff0f4"/></linearGradient></defs>'
    ]
    for i in range(5):
        parts.append(
            f'<g transform="rotate({i * 72})"><path d="{petal}" fill="url(#p)"/>'
            f'<path d="M0 -4V-32" stroke="#e0527f" stroke-opacity=".35" stroke-width="1"/></g>'
        )
    for i in range(10):
        ang = math.radians(i * 36 + 10)
        x, y = 15 * math.cos(ang), 15 * math.sin(ang)
        parts.append(
            f'<path d="M0 0L{x:.1f} {y:.1f}" stroke="#c2185b" stroke-width=".9"/>'
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="1.8" fill="#f6c445"/>'
        )
    parts.append('<circle r="5" fill="#c2185b" opacity=".9"/></svg>')
    return "".join(parts)


def _daisy_svg():
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-50 -50 100 100"><defs>'
        '<radialGradient id="c"><stop offset="0" stop-color="#ffe066"/>'
        '<stop offset="1" stop-color="#f2a900"/></radialGradient></defs>'
    ]
    for i in range(14):
        parts.append(
            f'<ellipse cx="0" cy="-29" rx="6.2" ry="19" fill="#fff" stroke="#efdbe3" '
            f'stroke-width=".8" transform="rotate({i * 360 / 14:.1f})"/>'
        )
    parts.append('<circle r="12" fill="url(#c)"/><circle r="12" fill="none" stroke="#c98a00" stroke-opacity=".4"/></svg>')
    return "".join(parts)


def _data_uri(svg):
    return "data:image/svg+xml;base64," + base64.b64encode(svg.encode()).decode()


@st.cache_data(show_spinner=False)
def _load_custom_flowers(stamps):
    """Transparent PNG/WEBP flower photos from assets/flowers (optional)."""
    uris = []
    for path in sorted(FLOWER_DIR.glob("*")):
        if path.suffix.lower() not in {".png", ".webp"}:
            continue
        try:
            with Image.open(path) as img:
                img = img.convert("RGBA")
                img.thumbnail((180, 180))
                buffer = BytesIO()
                img.save(buffer, format="PNG", optimize=True)
            uris.append("data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode())
        except Exception:
            continue
    return uris[:10]


_custom = _load_custom_flowers(
    tuple(f.stat().st_mtime_ns for f in sorted(FLOWER_DIR.glob("*")))
)

if _custom:  # her own flower photos win
    FLOWER_ART = {f"fl-c{i}": uri for i, uri in enumerate(_custom)}
    FLOWER_KINDS = [(name, 1.0, 1) for name in FLOWER_ART]
else:
    FLOWER_ART = {
        "fl-rose": _data_uri(ROSE_PETAL_SVG),
        "fl-blossom": _data_uri(_blossom_svg()),
        "fl-daisy": _data_uri(_daisy_svg()),
    }
    FLOWER_KINDS = [("fl-rose", 0.75, 5), ("fl-blossom", 1.0, 3.5), ("fl-daisy", 1.0, 1.5)]

FLOWER_STYLE = "<style>" + "".join(
    f'.{name}{{background:url("{uri}") center/contain no-repeat}}'
    for name, uri in FLOWER_ART.items()
) + "</style>"
# --- FLOWER ART END ---


def make_flowers(count, once=False):
    """Flowers that tumble down the screen. once=True plays a single shower."""
    rng = random.Random()
    out = []
    for _ in range(count):
        name, aspect, _w = rng.choices(FLOWER_KINDS, weights=[k[2] for k in FLOWER_KINDS])[0]
        width = rng.randint(30, 54)
        height = round(width / aspect)
        out.append(
            f'<span class="flower{" once" if once else ""}" '
            f'style="left:{rng.randint(0, 96)}%;width:{width}px;height:{height}px;'
            f"animation-duration:{rng.uniform(8, 13):.1f}s;"
            f'animation-delay:{rng.uniform(0, 7):.1f}s">'
            f'<span class="sway" style="--dx:{rng.randint(25, 90)}px;'
            f'animation-duration:{rng.uniform(2.5, 4.5):.1f}s">'
            f'<span class="petal {name}" style="animation-duration:{rng.uniform(2.2, 4.5):.1f}s;'
            f'animation-delay:-{rng.uniform(0, 3):.1f}s"></span></span></span>'
        )
    return '<div aria-hidden="true">' + "".join(out) + "</div>"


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
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600&family=Playfair+Display:ital,wght@0,500;0,600;0,700;1,500&display=swap');

html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }

.stApp {
    background:
        radial-gradient(circle at 8% 4%, #ffdce7 0, transparent 32%),
        radial-gradient(circle at 92% 18%, #ffe9d6 0, transparent 30%),
        radial-gradient(circle at 50% 100%, #f7d9e6 0, transparent 40%),
        #fdf1ee;
    color: #4a2236;
}

header[data-testid="stHeader"] { background: transparent; }
#MainMenu, footer { visibility: hidden; }

.block-container { max-width: 1100px; padding-top: 1.5rem; padding-bottom: 4rem; }

h1, h2, h3 { font-family: 'Playfair Display', serif !important; color: #4a2236 !important; }

/* floating hearts (behind everything, never clickable) */
.fh {
    position: fixed; bottom: -40px; z-index: 0; pointer-events: none;
    color: rgba(220, 30, 55, .32);
    animation: rise linear infinite;
}
@keyframes rise {
    0%   { transform: translateY(0) rotate(0deg); opacity: 0; }
    10%  { opacity: 1; }
    90%  { opacity: 1; }
    100% { transform: translateY(-112vh) rotate(40deg); opacity: 0; }
}

/* falling flowers: fall (outer) > sway (middle) > flutter (inner) */
.flower {
    position: fixed; top: 0; z-index: 6; pointer-events: none; opacity: 0;
    animation-name: fall; animation-timing-function: linear;
    animation-iteration-count: infinite;
    filter: drop-shadow(0 5px 6px rgba(90, 10, 25, .28));
}
.flower.once { animation-iteration-count: 1; animation-fill-mode: both; }
.sway {
    display: block; width: 100%; height: 100%; perspective: 500px;
    animation-name: sway; animation-timing-function: ease-in-out;
    animation-iteration-count: infinite; animation-direction: alternate;
}
.petal {
    display: block; width: 100%; height: 100%; transform-style: preserve-3d;
    animation-name: flutter; animation-timing-function: ease-in-out;
    animation-iteration-count: infinite; animation-direction: alternate;
}
@keyframes fall {
    0%   { transform: translateY(-14vh); opacity: 0; }
    6%   { opacity: 1; }
    94%  { opacity: 1; }
    100% { transform: translateY(114vh); opacity: 0; }
}
@keyframes sway {
    from { transform: translateX(calc(var(--dx) * -1)); }
    to   { transform: translateX(var(--dx)); }
}
@keyframes flutter {
    from { transform: rotateX(15deg) rotateY(-50deg) rotateZ(-30deg); }
    to   { transform: rotateX(165deg) rotateY(70deg) rotateZ(45deg); }
}

/* hero */
.hero {
    position: relative; z-index: 1; text-align: center;
    padding: 70px 24px 58px; margin-bottom: 22px; border-radius: 32px;
    background: linear-gradient(135deg, rgba(255,255,255,.75), rgba(255,236,242,.85));
    border: 1px solid #f3d3df;
    box-shadow: 0 18px 50px rgba(209, 51, 74, .12);
}
.hero h1 {
    font-size: clamp(40px, 7vw, 74px); line-height: 1.05; margin: 0;
    letter-spacing: -1.5px;
    background: linear-gradient(100deg, #4a2236 10%, #d1334a 50%, #c9a15a 90%);
    background-size: 200% auto;
    -webkit-background-clip: text; background-clip: text;
    -webkit-text-fill-color: transparent;
    animation: shine 7s linear infinite;
}
@keyframes shine { to { background-position: 200% center; } }
.hero p { color: #8a6377; font-size: 18px; margin: 16px 0 0; }

/* gate (first screen) */
.gate {
    position: relative; z-index: 1; text-align: center;
    max-width: 640px; margin: 7vh auto 0; padding: 56px 34px 44px;
    border-radius: 34px;
    background: linear-gradient(160deg, rgba(255,255,255,.9), rgba(255,233,240,.92));
    border: 1px solid #f1cddb;
    box-shadow: 0 24px 70px rgba(209, 51, 74, .18);
}
.gate .seal {
    font-size: 108px; line-height: 1; margin: 0 auto 14px; width: fit-content;
    background: linear-gradient(145deg, #ff6b7d 0%, #e0102d 50%, #99001a 100%);
    -webkit-background-clip: text; background-clip: text;
    -webkit-text-fill-color: transparent;
    filter: drop-shadow(0 12px 18px rgba(200, 16, 46, .45));
    animation: heartbeat 1.7s ease-in-out infinite;
}
@keyframes heartbeat {
    0%, 100% { transform: scale(1); }
    14% { transform: scale(1.16); }
    28% { transform: scale(1); }
    42% { transform: scale(1.11); }
    70% { transform: scale(1); }
}
@keyframes beat { 0%,100% { transform: scale(1); } 50% { transform: scale(1.09); } }
.gate h1 { font-size: clamp(28px, 5vw, 40px); margin: 0 0 18px; line-height: 1.2; }
.gate p { font-family: 'Playfair Display', serif; font-style: italic; font-size: 18px; line-height: 1.9; color: #7a5568; margin: 0; }
.gate .l { display: block; opacity: 0; animation: lineIn 1.1s ease forwards; }
.gate .l:nth-child(1) { animation-delay: .6s; }
.gate .l:nth-child(2) { animation-delay: 1.9s; }
.gate .l:nth-child(3) { animation-delay: 3.4s; }
.gate .l:nth-child(4) { animation-delay: 4.7s; }
@keyframes lineIn { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }

/* cards */
.soft-card {
    position: relative; z-index: 1;
    background: rgba(255,255,255,.8); border: 1px solid #f3d6e1;
    border-radius: 24px; padding: 26px 28px;
    box-shadow: 0 10px 30px rgba(120, 60, 85, .07);
    color: #6b4b5c; line-height: 1.75;
}
.soft-card h3 { margin-top: 0; }

/* buttons */
.stButton > button {
    border-radius: 999px; border: 1px solid #ecc3d3; background: #fff;
    color: #a8263f; font-weight: 600; padding: .55rem 1.4rem;
    transition: transform .2s ease, box-shadow .2s ease, background .2s ease;
}
.stButton > button:hover {
    transform: translateY(-2px); border-color: #d1334a; color: #d1334a;
    box-shadow: 0 8px 20px rgba(209, 51, 74, .2);
}
.stButton > button[kind="primary"], button[data-testid="stBaseButton-primary"] {
    background: linear-gradient(135deg, #e04a62, #b3203a); color: #fff; border: none;
    box-shadow: 0 10px 26px rgba(179, 32, 58, .35);
}
.stButton > button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover { color: #fff; }

/* tabs */
.stTabs [data-baseweb="tab-list"] { gap: 8px; justify-content: center; border-bottom: none; }
.stTabs [data-baseweb="tab"] {
    background: rgba(255,255,255,.7); border: 1px solid #f0d3df;
    border-radius: 999px; padding: 8px 22px; color: #8a6377;
}
.stTabs [aria-selected="true"] { background: #d1334a !important; color: #fff !important; border-color: #d1334a; }
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] { display: none; }

/* chat */
div[data-testid="stChatMessage"] {
    background: rgba(255,255,255,.85); border: 1px solid #f3d6e1;
    border-radius: 20px; padding: 14px; margin-bottom: 10px;
}
.chat-head { text-align: center; margin-bottom: 18px; }
.chat-head .bear { font-size: 52px; animation: beat 2.4s ease-in-out infinite; display: inline-block; }
.chat-head h3 { margin: 6px 0 4px; }
.chat-head p { color: #8a6377; margin: 0; }

.counter-note { text-align: center; color: #8a6377; margin: 0 0 6px; }

@media (prefers-reduced-motion: reduce) {
    .fh, .hero h1, .gate .seal, .chat-head .bear { animation: none; }
    .flower { display: none; }
    .gate .l { opacity: 1; animation: none; }
}
</style>
"""
    + FLOWER_STYLE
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
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600&family=DM+Sans:wght@500&display=swap" rel="stylesheet">
<style>
body{margin:0;background:transparent;font-family:'DM Sans',sans-serif;text-align:center}
.row{display:flex;justify-content:center;gap:14px;flex-wrap:wrap;padding:6px 0}
.box{min-width:92px;padding:16px 10px 12px;border-radius:22px;background:rgba(255,255,255,.85);
  border:1px solid #f3d6e1;box-shadow:0 10px 26px rgba(120,60,85,.09)}
.num{font-family:'Playfair Display',serif;font-size:42px;color:#d1334a;line-height:1}
.lab{font-size:13px;color:#8a6377;margin-top:8px}
.msg{font-family:'Playfair Display',serif;font-size:34px;color:#d1334a;padding:18px 0}
.cap{color:#8a6377;font-size:15px;margin-bottom:10px}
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
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600&family=DM+Sans:wght@400;500&display=swap" rel="stylesheet">
<style>
*{box-sizing:border-box}
body{margin:0;padding:8px 4px 16px;background:transparent;font-family:'DM Sans',sans-serif}
.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.flip{height:150px;perspective:900px;cursor:pointer;outline:none}
.in{position:relative;width:100%;height:100%;transition:transform .7s cubic-bezier(.2,.8,.2,1);transform-style:preserve-3d}
.flip.on .in,.flip:focus-visible .in{transform:rotateY(180deg)}
.f{position:absolute;inset:0;border-radius:22px;backface-visibility:hidden;display:flex;
  flex-direction:column;align-items:center;justify-content:center;text-align:center;padding:18px}
.front{background:linear-gradient(145deg,#e04a62,#b3203a);color:#fff;box-shadow:0 12px 28px rgba(166,63,95,.32)}
.front span{font-family:'Playfair Display',serif;font-size:21px}
.front small{margin-top:10px;opacity:.75;font-size:12px}
.back{background:#fff;color:#6b4b5c;border:1px solid #f0cfdc;transform:rotateY(180deg);
  font-size:15px;line-height:1.6;box-shadow:0 12px 28px rgba(120,60,85,.12)}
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
    st.markdown(make_flowers(30), unsafe_allow_html=True)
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
    st.stop()


# ==================================================
# MAIN SITE
# ==================================================

st.markdown(
    f"""
<div class="hero">
    <h1>Welcome to Nabuverse ♡</h1>
    <p>Memories, smiles, little surprises, and you.</p>
</div>
""",
    unsafe_allow_html=True,
)

if not st.session_state.get("nabu_shower_done"):
    st.session_state["nabu_shower_done"] = True
    st.markdown(make_flowers(34, once=True), unsafe_allow_html=True)

# Balloons the first time she opens the site on her birthday
if date.today() == BIRTHDAY and not st.session_state.get("nabu_celebrated"):
    st.session_state["nabu_celebrated"] = True
    st.balloons()

home, memories, chat = st.tabs(["🏡 Home", "📸 Memories", "💬 Chat with me"])

with home:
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
    "<p style='text-align:center;color:#a17b8d;margin-top:40px;position:relative;z-index:1'>"
    "Made with a little code and a lot of heart ♡</p>",
    unsafe_allow_html=True,
)
