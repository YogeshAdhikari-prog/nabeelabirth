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

def make_flowers(count, once=False):
    """Flowers that drift down the screen. once=True plays a single shower."""
    rng = random.Random()
    petals = []
    for _ in range(count):
        flower = rng.choice(["🌸", "🌹", "🌷", "🌺", "🌼", "💮", "🌹"])
        petals.append(
            f'<span class="flower{" once" if once else ""}" '
            f'style="left:{rng.randint(0, 96)}%;font-size:{rng.randint(22, 42)}px;'
            f"animation-duration:{rng.uniform(7, 12):.1f}s;"
            f"animation-delay:{rng.uniform(0, 7):.1f}s;"
            f'--dx:{rng.randint(-90, 90)}px">{flower}</span>'
        )
    return '<div aria-hidden="true">' + "".join(petals) + "</div>"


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

/* falling flowers */
.flower {
    position: fixed; top: 0; z-index: 6; pointer-events: none; opacity: 0;
    animation-name: fall; animation-timing-function: ease-in-out;
    animation-iteration-count: infinite;
    filter: drop-shadow(0 4px 6px rgba(120, 20, 40, .25));
}
.flower.once { animation-iteration-count: 1; animation-fill-mode: both; }
@keyframes fall {
    0%   { transform: translate3d(0, -12vh, 0) rotate(0deg); opacity: 0; }
    8%   { opacity: 1; }
    50%  { transform: translate3d(var(--dx), 52vh, 0) rotate(200deg); }
    92%  { opacity: 1; }
    100% { transform: translate3d(calc(var(--dx) * -.6), 112vh, 0) rotate(380deg); opacity: 0; }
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
    + f'<div aria-hidden="true">{HEARTS}</div>',
    unsafe_allow_html=True,
)


# ==================================================
# PHOTOS (JPG / PNG / WEBP + pages from PDFs)
# ==================================================

import json

def build_gallery_html(photos, stamps=None):
    """Create a romantic, two-page scrapbook using every available photo."""

    default_notes = [
        "Some moments are too beautiful to be forgotten. ♡",
        "A little memory, a lifetime of smiles.",
        "If happiness had a photograph, it would look like this.",
        "I wish we could pause time right here.",
        "One of my favourite pages in our story.",
        "The smallest moments often become the biggest memories.",
        "A picture full of feelings words cannot explain.",
        "Every memory with you deserves a special place.",
        "This moment will always have a little piece of my heart.",
        "And somehow, every chapter gets more beautiful.",
        "A day worth remembering, a smile worth keeping.",
        "Our story looks beautiful from every angle. ♡",
    ]

    # Convert every photo into an individual scrapbook entry.
    photo_items = []

    for index, photo_path in enumerate(photos):
        try:
            path = Path(photo_path)

            with open(path, "rb") as file:
                encoded = base64.b64encode(file.read()).decode("utf-8")

            extension = path.suffix.lower()
            mime = "image/png" if extension == ".png" else "image/webp" if extension == ".webp" else "image/jpeg"

            # Use your custom caption if you have added one.
            custom_note = CAPTIONS.get(path.name, "").strip()

            note = custom_note or default_notes[index % len(default_notes)]

            photo_items.append({
                "image": f"data:{mime};base64,{encoded}",
                "note": note,
                "name": path.stem.replace("_", " ").replace("-", " ").title()
            })

        except Exception:
            continue

    if not photo_items:
        return """
        <div style="padding:60px;text-align:center;background:#fffaf4;color:#641c25;">
            <h2>Your memory diary is waiting ♡</h2>
            <p>Add photos or PDFs to your assets folders.</p>
        </div>
        """

    # Each diary page holds up to two photos.
    diary_pages = []

    for i in range(0, len(photo_items), 2):
        page_items = photo_items[i:i + 2]
        cards = ""

        for item in page_items:
            safe_note = html.escape(item["note"])
            safe_name = html.escape(item["name"])

            cards += f"""
            <div class="memory-card">
                <div class="tape"></div>
                <div class="photo-frame">
                    <img src="{item['image']}" alt="{safe_name}">
                </div>
                <div class="memory-note">{safe_note}</div>
                <div class="memory-name">{safe_name}</div>
            </div>
            """

        diary_pages.append(f"""
        <div class="paper-page">
            <div class="page-decoration">♡ &nbsp; ♡ &nbsp; ♡</div>
            <div class="page-heading">Little moments</div>
            <div class="photo-layout">{cards}</div>
            <div class="page-footer">Pages of us · {len(diary_pages) + 1}</div>
        </div>
        """)

    # Make sure there are an even number of pages.
    if len(diary_pages) % 2 != 0:
        diary_pages.append("""
        <div class="paper-page ending-page">
            <div class="ending-heart">♡</div>
            <div class="ending-title">To be continued...</div>
            <div class="ending-note">
                Because the best stories are never really finished.
            </div>
            <div class="page-footer">Forever a favourite chapter</div>
        </div>
        """)

    pages_json = json.dumps(diary_pages)

    template = r"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta name="viewport" content="width=device-width, initial-scale=1.0">

    <style>
    * { box-sizing: border-box; }

    body {
        margin: 0;
        padding: 20px 8px;
        background: #4b050b;
        font-family: Georgia, serif;
        color: #5b1720;
    }

    .scrapbook-heading {
        text-align: center;
        color: #f8e8d9;
        margin-bottom: 22px;
    }

    .scrapbook-heading h2 {
        font-family: Georgia, serif;
        font-size: 30px;
        font-weight: normal;
        font-style: italic;
        margin: 0 0 7px;
    }

    .scrapbook-heading p {
        font-size: 12px;
        letter-spacing: 3px;
        color: #e5bdad;
        margin: 0;
    }

    .book-area {
        width: 100%;
        max-width: 1050px;
        margin: auto;
        perspective: 1800px;
    }

    .book {
        position: relative;
        display: flex;
        width: 100%;
        min-height: 610px;
        border-radius: 7px;
        box-shadow: 0 20px 55px rgba(0,0,0,.4);
        transform-style: preserve-3d;
    }

    .paper-page {
        position: relative;
        width: 50%;
        min-height: 610px;
        padding: 27px 22px;
        overflow: hidden;
        background:
            radial-gradient(#e7d8c8 0.6px, transparent 0.6px),
            #fffaf1;
        background-size: 9px 9px;
        border: 1px solid #e5d5c5;
    }

    .paper-page:first-child {
        border-radius: 7px 0 0 7px;
        box-shadow: inset -12px 0 20px rgba(75,5,11,.08);
    }

    .paper-page:last-child {
        border-radius: 0 7px 7px 0;
        box-shadow: inset 12px 0 20px rgba(75,5,11,.08);
    }

    .page-decoration {
        text-align: center;
        font-size: 13px;
        color: #8a2935;
        letter-spacing: 7px;
        margin-bottom: 12px;
    }

    .page-heading {
        text-align: center;
        font-size: 25px;
        font-style: italic;
        color: #651c27;
        margin: 5px 0 23px;
    }

    .photo-layout {
        display: grid;
        grid-template-columns: repeat(2, minmax(0, 1fr));
        align-items: start;
        gap: 17px 12px;
    }

    .memory-card {
        position: relative;
        padding: 8px 8px 12px;
        background: #fff;
        box-shadow: 0 4px 12px rgba(55,20,20,.17);
        transform: rotate(-2deg);
        text-align: center;
    }

    .memory-card:nth-child(even) {
        transform: rotate(2deg);
        margin-top: 18px;
    }

    .tape {
        position: absolute;
        top: -9px;
        left: 35%;
        width: 30%;
        height: 19px;
        background: rgba(185,139,121,.45);
        transform: rotate(-4deg);
        z-index: 2;
    }

    .photo-frame {
        width: 100%;
        height: 185px;
        background: #eee4dc;
        overflow: hidden;
    }

    .photo-frame img {
        width: 100%;
        height: 100%;
        object-fit: cover;
        display: block;
    }

    .memory-note {
        margin-top: 12px;
        color: #67202b;
        font-family: "Segoe Print", "Comic Sans MS", cursive;
        font-size: 12px;
        line-height: 1.6;
        font-style: italic;
        overflow-wrap: anywhere;
    }

    .memory-name {
        color: #a27a70;
        font-size: 9px;
        margin-top: 8px;
        letter-spacing: 1px;
    }

    .page-footer {
        position: absolute;
        bottom: 12px;
        left: 0;
        right: 0;
        text-align: center;
        color: #ad8c80;
        font-size: 10px;
        font-style: italic;
    }

    .ending-page {
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        text-align: center;
    }

    .ending-heart {
        font-size: 75px;
        color: #8c2937;
    }

    .ending-title {
        font-size: 29px;
        font-style: italic;
        margin: 15px;
    }

    .ending-note {
        font-size: 14px;
        line-height: 1.8;
        max-width: 230px;
        color: #906a66;
        font-style: italic;
    }

    /* Animated turning page */
    .turning-page {
        position: absolute;
        top: 0;
        width: 50%;
        height: 100%;
        min-height: 610px;
        z-index: 5;
        overflow: hidden;
        background: #fffaf1;
        backface-visibility: hidden;
        transform-style: preserve-3d;
        display: none;
    }

    .turning-page.forward {
        right: 0;
        transform-origin: left center;
    }

    .turning-page.backward {
        left: 0;
        transform-origin: right center;
    }

    .turning-page.active {
        display: block;
        transition: transform .75s ease-in-out;
    }

    .turning-page.forward.flip {
        transform: rotateY(-180deg);
    }

    .turning-page.backward.flip {
        transform: rotateY(180deg);
    }

    .book-controls {
        display: flex;
        justify-content: center;
        align-items: center;
        gap: 20px;
        margin: 23px 0 8px;
    }

    .book-controls button {
        background: #f8e8d9;
        color: #641c25;
        border: 1px solid #d7b4a5;
        border-radius: 30px;
        padding: 11px 23px;
        font-family: Georgia, serif;
        font-size: 14px;
        cursor: pointer;
        transition: .2s;
    }

    .book-controls button:hover {
        background: white;
        transform: translateY(-2px);
    }

    .book-controls button:disabled {
        opacity: .35;
        cursor: not-allowed;
        transform: none;
    }

    #page-count {
        color: #f4dfd0;
        font-size: 12px;
        min-width: 70px;
        text-align: center;
    }

    @media(max-width: 650px) {
        body { padding: 12px 5px; }

        .book { min-height: 470px; }

        .paper-page {
            min-height: 470px;
            padding: 18px 9px;
        }

        .page-heading { font-size: 17px; margin-bottom: 16px; }

        .photo-layout { grid-template-columns: 1fr; gap: 12px; }

        .photo-frame { height: 125px; }

        .memory-card { padding: 5px 5px 8px; }

        .memory-note { font-size: 10px; margin-top: 7px; }

        .memory-name { font-size: 8px; }

        .turning-page { min-height: 470px; }

        .book-controls { gap: 9px; }

        .book-controls button { padding: 10px 14px; }
    }
    </style>
    </head>

    <body>

    <div class="scrapbook-heading">
        <h2>Pages of Us ♡</h2>
        <p>A LITTLE BOOK OF OUR MEMORIES</p>
    </div>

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

        document.getElementById("page-count").textContent =
            `Spread ${spread + 1} of ${Math.ceil(pages.length / 2)}`;

        document.getElementById("previous").disabled = spread === 0;
        document.getElementById("next").disabled =
            spread >= Math.ceil(pages.length / 2) - 1;
    }

    function flip(direction) {
        if (busy) return;

        const total = Math.ceil(pages.length / 2);
        const nextSpread = spread + direction;

        if (nextSpread < 0 || nextSpread >= total) return;

        busy = true;

        leaf.className = "turning-page";

        if (direction === 1) {
            leaf.classList.add("forward");
            leaf.innerHTML = right.innerHTML;
            leaf.style.transform = "rotateY(0deg)";
        } else {
            leaf.classList.add("backward");
            leaf.innerHTML = left.innerHTML;
            leaf.style.transform = "rotateY(0deg)";
        }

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
        }, 780);
    }

    document.getElementById("next").addEventListener("click", () => flip(1));
    document.getElementById("previous").addEventListener("click", () => flip(-1));

    document.addEventListener("keydown", event => {
        if (event.key === "ArrowRight") flip(1);
        if (event.key === "ArrowLeft") flip(-1);
    });

    let touchStart = 0;

    document.getElementById("book").addEventListener("touchstart", event => {
        touchStart = event.changedTouches[0].screenX;
    }, {passive:true});

    document.getElementById("book").addEventListener("touchend", event => {
        const difference = event.changedTouches[0].screenX - touchStart;

        if (difference < -45) flip(1);
        if (difference > 45) flip(-1);
    }, {passive:true});

    renderSpread();
    </script>

    </body>
    </html>
    """

    return template.replace("__PAGES__", pages_json)


def show_memories():
    st.markdown("## A little book of us ♡")
    st.caption("Turn the pages slowly. Some memories deserve to be revisited. 💗")

    # This function already collects photos and extracted PDF pages.
    photos = get_all_photos()

    if not photos:
        st.info(
            "Your diary is waiting for memories. "
            "Add photos to assets/photos or PDFs to assets/pdfs."
        )
        return

    stamps = tuple(
        (str(p), Path(p).stat().st_mtime_ns)
        for p in photos
    )

    diary = build_gallery_html(tuple(photos), stamps)

    components.html(
        diary,
        height=790,
        scrolling=True
    )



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
