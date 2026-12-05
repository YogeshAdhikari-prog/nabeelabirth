from datetime import date
from pathlib import Path
from io import BytesIO
import streamlit as st
from PIL import Image

try:
    import fitz  # PyMuPDF
except ImportError:
    fitz = None

try:
    from google import genai
except ImportError:
    genai = None

# -------------------- PAGE CONFIG --------------------
st.set_page_config(page_title="Nabuverse 💗", page_icon="💗", layout="wide")
ROOT = Path(__file__).parent
ASSETS = ROOT / "assets"
PHOTO_DIR = ASSETS / "photos"
PDF_DIR = ASSETS / "pdfs"
STICKER_DIR = ASSETS / "stickers"
BIRTHDAY = date(2026, 12, 23)

# -------------------- STYLE --------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600;700&display=swap');
.stApp { background: radial-gradient(circle at 8% 4%,#ffe4ef 0,transparent 32%), radial-gradient(circle at 92% 12%,#f2e5ff 0,transparent 30%), linear-gradient(135deg,#fff9fc,#fff1f6); }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
h1,h2,h3 { font-family:'Playfair Display',serif !important; color:#75425d; }
.block-container { max-width:1100px; padding-top:2rem; padding-bottom:4rem; }
.hero { text-align:center; padding:3rem 1.2rem; border:1px solid #f2d5e2; border-radius:28px; background:rgba(255,255,255,.78); box-shadow:0 18px 55px #96506e16; }
.hero h1 { font-size:clamp(2.5rem,7vw,4.8rem); margin:.35rem 0; }
.hero p { color:#805b70; font-size:1.05rem; }
.pill { display:inline-block; padding:.45rem .9rem; border-radius:99px; background:#ffe4ef; color:#96506e; font-weight:700; font-size:.8rem; }
.note { text-align:center; color:#956f83; font-size:.9rem; }
.stButton>button { border:0; border-radius:999px; color:white; background:linear-gradient(110deg,#e88fb5,#a978c8); font-weight:700; }
</style>
""", unsafe_allow_html=True)

# -------------------- HELPERS --------------------
def secret(name: str, default: str = "") -> str:
    try:
        return str(st.secrets.get(name, default))
    except Exception:
        return default


def choose_sticker(user_text: str, reply: str) -> str | None:
    """Choose a sticker using the conversation's meaning, not at random."""
    text = f"{user_text} {reply}".lower()
    rules = [
        (("good night", "gn ", "sleep", "sweet dreams", "bedtime"), "04_good_night.png"),
        (("miss you", "missing you", "wish you were", "thinking of you"), "06_miss_you.png"),
        (("love you", "i love", "love", "adore", "beautiful", "special"), "18_i_love_you.png"),
        (("kiss", "muah", "mwah", "😘", "💋"), "09_muah.png"),
        (("coffee", "tea", "caffeine", "drink"), "10_coffee_for_nabu.png"),
        (("sorry", "sad", "upset", "cry", "stress", "anxious", "bad day", "it's okay", "you got this"), "11_relax_ive_got_you.png"),
        (("haha", "lol", "😂", "🤣", "joke", "funny", "laugh"), "16_haha.png"),
        (("really", "what?!", "shocked", "surprise", "wow", "omg"), "08_nice.png"),
        (("hmm", "think", "wonder", "maybe", "why", "how"), "07_hmm.png"),
        (("cool", "😎", "smooth", "flirt", "rizz", "handsome"), "03_too_cool.png"),
        (("take care", "stay safe", "get well", "health"), "19_take_care_nabu.png"),
        (("together", "always", "forever", "us", "team"), "17_strong_together.png"),
        (("hey", "hello", "hi ", "hii", "good morning"), "01_hey_nabu.png"),
        (("boring", "ugh", "annoy", "seriously"), "14_boring.png"),
        (("great", "nice one", "well done", "proud", "congrats", "success"), "15_youre_special.png"),
    ]
    for keywords, filename in rules:
        if any(word in text for word in keywords):
            path = STICKER_DIR / filename
            if path.exists():
                return str(path)
    fallback = STICKER_DIR / "02_youre_mine.png"
    return str(fallback) if fallback.exists() else None


def generate_reply(user_prompt: str, previous_messages: list[dict]) -> str:
    api_key = secret("GEMINI_API_KEY")
    model = secret("GEMINI_MODEL", "gemini-2.5-flash")
    if not api_key:
        return "My AI brain needs its key first 😅 Add GEMINI_API_KEY in Streamlit Secrets."
    if genai is None:
        return "The Gemini library is missing. Add google-genai to requirements.txt and reboot the app."

    system_prompt = """You are Yogesh AI, an AI character created for Nabuverse, Nabeela's birthday website.
Your vibe: cute + romantic + funny, confident and cheeky, with a masculine, relaxed, witty style.
Speak naturally in English or Hinglish depending on how Nabu speaks. Keep replies conversational and usually concise.
You may tease and flirt lightly, but never be possessive, controlling, pressuring, or explicit.
When she is sad, anxious, or upset, stop flirting and respond gently and supportively.
You are an AI inspired by Yogesh, not the real Yogesh. Never pretend to be him or invent memories, events, feelings, or promises.
Do not mention stickers; the app chooses a matching sticker separately.
"""
    transcript = []
