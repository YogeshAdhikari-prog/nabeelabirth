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
    from google.genai import types
except ImportError:
    genai = None
    types = None

# -------------------- PAGE CONFIG --------------------
st.set_page_config(page_title="Nabuverse 💗", page_icon="💗", layout="wide")
ROOT = Path(__file__).parent
ASSETS = ROOT / "assets"
PHOTO_DIR = ASSETS / "photos"
PDF_DIR = ASSETS / "pdfs"
STICKER_DIR = ASSETS / "stickers"
BIRTHDAY = date(2026, 12, 23)

# Optional notes keyed by photo filename (e.g. "01.jpg": "Your note here")
PHOTO_NOTES: dict[str, str] = {}

LOVE_LETTER_TITLE = "A Letter For Nabu"
LOVE_LETTER_PARAGRAPHS = [
    "Hey Nabu,",
    "I put this little corner of the internet together for you because some moments and feelings deserve a space of their own. Whether it's a random laugh, a quiet evening, or counting down to your birthday, every memory with you makes ordinary days feel lighter.",
    "Whenever you need a smile, a quick roast, a calm ear when things feel heavy, or a reminder of how much you mean to me, this little corner is always here.",
    "Happy birthday in advance—and here's to many more stories ahead.",
]
LOVE_LETTER_SIGN = "— Always in your corner, Yogesh"

# -------------------- STYLE --------------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:ital,wght@0,500;0,600;0,700;1,500&display=swap');
.stApp {
    background:
        radial-gradient(circle at 8% 4%, #ffe4ef 0, transparent 32%),
        radial-gradient(circle at 92% 12%, #f2e5ff 0, transparent 30%),
        linear-gradient(135deg, #fff9fc, #fff1f6);
    overflow-x: hidden;
}
html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; color: #5d394d; }
h1, h2, h3 { font-family: 'Playfair Display', serif !important; color: #75425d; }
.block-container { max-width: 1100px; padding-top: 2rem; padding-bottom: 4rem; }

@keyframes floatSlow {
    0%, 100% { transform: translateY(0px) scale(1); }
    50% { transform: translateY(-14px) scale(1.03); }
}
@keyframes fadeSlideUp {
    from { opacity: 0; transform: translateY(14px); }
    to { opacity: 1; transform: translateY(0); }
}

.aura {
    position: fixed;
    border-radius: 999px;
    filter: blur(55px);
    opacity: 0.45;
    pointer-events: none;
    z-index: 0;
    animation: floatSlow 9s ease-in-out infinite;
}
.aura-1 { width: 260px; height: 260px; background: #ffc2dc; top: 6%; left: 3%; }
.aura-2 { width: 300px; height: 300px; background: #e0c3fc; bottom: 8%; right: 4%; animation-delay: 2.5s; }

.hero {
    position: relative;
    z-index: 1;
    text-align: center;
    padding: 2.6rem 1.4rem;
    border: 1px solid #f2d5e2;
    border-radius: 28px;
    background: rgba(255, 255, 255, 0.82);
    backdrop-filter: blur(10px);
    box-shadow: 0 18px 55px #96506e16;
    animation: fadeSlideUp 0.6s ease-out;
}
.hero h1 { font-size: clamp(2.4rem, 7vw, 4.6rem); margin: 0.5rem 0 0.4rem; }
.hero p { color: #805b70; font-size: 1.05rem; margin: 0 auto; max-width: 640px; }

.pill {
    display: inline-block;
    padding: 0.42rem 0.95rem;
    border-radius: 99px;
    background: #ffe4ef;
    color: #96506e;
    font-weight: 700;
    font-size: 0.82rem;
}

.card-box {
    position: relative;
    z-index: 1;
    border: 1px solid #f2d5e2;
    border-radius: 24px;
    background: rgba(255, 255, 255, 0.85);
    padding: 1.5rem 1.7rem;
    box-shadow: 0 12px 35px #96506e12;
    animation: fadeSlideUp 0.5s ease-out;
}

.polaroid {
    background: #ffffff;
    border: 1px solid #f5dce8;
    border-radius: 20px;
    padding: 1rem 1rem 1.35rem;
    box-shadow: 0 16px 38px #75425d18;
    transition: transform 0.25s ease;
}
.polaroid:hover { transform: translateY(-4px); }

.memory-note {
    font-family: 'Playfair Display', serif;
    font-style: italic;
    font-size: 1.15rem;
    color: #6b3b55;
    text-align: center;
    margin-top: 0.85rem;
    line-height: 1.5;
}

.letter-box {
    background: linear-gradient(180deg, #fffdfd, #fff4f8);
    border: 1px solid #efc9db;
    border-left: 5px solid #d97aa6;
    border-radius: 22px;
    padding: 2rem 2.2rem;
    box-shadow: 0 14px 36px #96506e14;
}
.letter-box p {
    font-family: 'Playfair Display', serif;
    font-size: 1.14rem;
    line-height: 1.8;
    color: #563246;
    margin-bottom: 1rem;
}
.letter-sign {
    font-family: 'Playfair Display', serif;
    font-style: italic;
    font-weight: 600;
    font-size: 1.2rem;
    color: #8c4a6b;
    margin-top: 1.2rem;
}

.note { text-align: center; color: #956f83; font-size: 0.9rem; margin-top: 0.6rem; }
.stButton>button {
    border: 0;
    border-radius: 999px;
    color: white;
    background: linear-gradient(110deg, #e88fb5, #a978c8);
    font-weight: 700;
    padding: 0.5rem 1.2rem;
    transition: transform 0.15s ease, box-shadow 0.2s ease;
}
.stButton>button:hover {
    transform: translateY(-1px);
    box-shadow: 0 8px 20px #a978c840;
}
</style>
<div class="aura aura-1"></div>
<div class="aura aura-2"></div>
""", unsafe_allow_html=True)


# -------------------- HELPERS --------------------
def secret(name: str, default: str = "") -> str:
    try:
        return str(st.secrets.get(name, default))
    except Exception:
        return default


def birthday_badge() -> str:
    today = date.today()
    if (today.month, today.day) == (BIRTHDAY.month, BIRTHDAY.day):
        return "🎂 Happy Birthday, Nabu! Today is your day ✨"
    target = date(today.year, BIRTHDAY.month, BIRTHDAY.day)
    if target < today:
        target = date(today.year + 1, BIRTHDAY.month, BIRTHDAY.day)
    days_left = (target - today).days
    return f"💗 {days_left} {'day' if days_left == 1 else 'days'} until Nabu's Birthday ({BIRTHDAY.strftime('%b %d, %Y')})"


def list_photos() -> list[Path]:
    if not PHOTO_DIR.exists():
        return []
    exts = {".jpg", ".jpeg", ".png", ".webp"}
    return sorted(
        [p for p in PHOTO_DIR.iterdir() if p.is_file() and p.suffix.lower() in exts],
        key=lambda p: p.name.lower(),
    )


def list_pdfs() -> list[Path]:
    if not PDF_DIR.exists():
        return []
    return sorted([p for p in PDF_DIR.iterdir() if p.is_file() and p.suffix.lower() == ".pdf"])


def render_pdf_page(pdf_path: Path, page_num: int = 0) -> Image.Image | None:
    if fitz is None or not pdf_path.exists():
        return None
    doc = fitz.open(pdf_path)
    try:
        if page_num < 0 or page_num >= len(doc):
            return None
        page = doc.load_page(page_num)
        pix = page.get_pixmap(dpi=150)
        return Image.open(BytesIO(pix.tobytes("png")))
    finally:
        doc.close()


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
    if genai is None or types is None:
        return "The Gemini library is missing. Add google-genai to requirements.txt and reboot the app."

    system_prompt = """You are Yogesh AI, an AI character created for Nabuverse, Nabeela's birthday website.
Your vibe: cute + romantic + funny, confident and cheeky, with a masculine, relaxed, witty style.
Speak naturally in English or Hinglish depending on how Nabu speaks. Keep replies conversational and usually concise.
You may tease and flirt lightly, but never be possessive, controlling, pressuring, or explicit.
When she is sad, anxious, or upset, stop flirting and respond gently and supportively.
You are an AI inspired by Yogesh, not the real Yogesh. Never pretend to be him or invent memories, events, feelings, or promises.
Do not mention stickers; the app chooses a matching sticker separately.
"""

    contents: list = []
    for msg in previous_messages[-10:]:
        role = "user" if msg.get("role") == "user" else "model"
        text = (msg.get("content") or "").strip()
        if text:
            contents.append(
                types.Content(role=role, parts=[types.Part.from_text(text=text)])
            )
    contents.append(
        types.Content(role="user", parts=[types.Part.from_text(text=user_prompt.strip())])
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model,
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0.85,
            ),
        )
        reply_text = (response.text or "").strip()
        return reply_text if reply_text else "Hmm, I blanked for a second—say that again, Nabu? 😊"
    except Exception as exc:
        return f"Something hiccuped while reaching my AI brain ({exc}). Try again in a moment!"


# -------------------- HERO --------------------
st.markdown(f"""
<div class="hero">
    <span class="pill">{birthday_badge()}</span>
    <h1>Nabuverse 💗</h1>
    <p>Memories, notes, a letter, and Yogesh AI—all in one little corner made for Nabeela.</p>
</div>
""", unsafe_allow_html=True)

st.write("")

# -------------------- TABS --------------------
tab_memories, tab_letter, tab_chat = st.tabs([
    "📸 Memories",
    "💌 Letter",
    "💬 Yogesh AI",
])

# -------------------- TAB 1: MEMORIES --------------------
with tab_memories:
    photos = list_photos()
    if "photo_idx" not in st.session_state:
        st.session_state.photo_idx = 0

    if photos:
        total = len(photos)
        idx = st.session_state.photo_idx % total
        current_photo = photos[idx]

        c_prev, c_mid, c_next = st.columns([1, 4, 1])
        with c_prev:
            st.write("")
            st.write("")
            st.write("")
            if st.button("⬅ Prev", key="prev_photo", use_container_width=True):
                st.session_state.photo_idx = (idx - 1) % total
                st.rerun()

        with c_mid:
            st.markdown('<div class="polaroid">', unsafe_allow_html=True)
            img = Image.open(current_photo)
            st.image(img, use_container_width=True)
            note_text = PHOTO_NOTES.get(
                current_photo.name,
                f"A favorite moment with you ({current_photo.stem.replace('_', ' ')}). 💗",
            )
            st.markdown(f'<div class="memory-note">“{note_text}”</div>', unsafe_allow_html=True)
            st.markdown(f'<div class="note">Photo {idx + 1} of {total}</div>', unsafe_allow_html=True)
            st.markdown("</div>", unsafe_allow_html=True)

        with c_next:
            st.write("")
            st.write("")
            st.write("")
            if st.button("Next ➡", key="next_photo", use_container_width=True):
                st.session_state.photo_idx = (idx + 1) % total
                st.rerun()
    else:
        st.markdown("""
        <div class="card-box" style="text-align:center;">
            <h3>No photos in <code>assets/photos</code> yet</h3>
            <p class="note">Drop <code>.jpg</code>, <code>.png</code>, or <code>.webp</code> images into <code>assets/photos/</code> and add optional notes in <code>PHOTO_NOTES</code>.</p>
        </div>
        """, unsafe_allow_html=True)

    pdfs = list_pdfs()
    if pdfs and fitz is not None:
        st.write("")
        with st.expander("📄 Extra Keepsake PDFs"):
            selected_pdf_name = st.selectbox("Choose a PDF", [p.name for p in pdfs])
            selected_pdf = next(p for p in pdfs if p.name == selected_pdf_name)
            page_img = render_pdf_page(selected_pdf, 0)
            if page_img is not None:
                st.image(page_img, caption=f"{selected_pdf.name} (Page 1)", use_container_width=True)

# -------------------- TAB 2: LETTER --------------------
with tab_letter:
    if "letter_open" not in st.session_state:
        st.session_state.letter_open = False

    _, l_col, _ = st.columns([1, 4, 1])
    with l_col:
        if not st.session_state.letter_open:
            st.markdown(f"""
            <div class="card-box" style="text-align:center; padding:2.4rem 1.5rem;">
                <div style="font-size:2.4rem; margin-bottom:0.5rem;">💌</div>
                <h2>{LOVE_LETTER_TITLE}</h2>
                <p class="note">Tap below to unseal the letter.</p>
            </div>
            """, unsafe_allow_html=True)
            st.write("")
            _, btn_mid, _ = st.columns([2, 2, 2])
            with btn_mid:
                if st.button("Open Letter 💗", key="open_letter", use_container_width=True):
                    st.session_state.letter_open = True
                    st.rerun()
        else:
            body_html = "".join(f"<p>{para}</p>" for para in LOVE_LETTER_PARAGRAPHS)
            st.markdown(f"""
            <div class="letter-box">
                <h2>{LOVE_LETTER_TITLE}</h2>
                {body_html}
                <div class="letter-sign">{LOVE_LETTER_SIGN}</div>
            </div>
            """, unsafe_allow_html=True)
            st.write("")
            if st.button("Close Letter", key="close_letter"):
                st.session_state.letter_open = False
                st.rerun()

# -------------------- TAB 3: YOGESH AI --------------------
with tab_chat:
    if "messages" not in st.session_state:
        st.session_state.messages = [
            {
                "role": "assistant",
                "content": "Hey Nabu! Welcome to Nabuverse—what's on your mind today?",
                "sticker": choose_sticker("hey", "hey nabu"),
            }
        ]

    for m in st.session_state.messages:
        role = m.get("role", "assistant")
        avatar = "💗" if role == "user" else "✨"
        with st.chat_message(role, avatar=avatar):
            st.markdown(m.get("content", ""))
            sticker_path = m.get("sticker")
            if role == "assistant" and sticker_path and Path(sticker_path).exists():
                st.image(sticker_path, width=140)

    prompt = st.chat_input("Talk to Yogesh AI...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user", avatar="💗"):
            st.markdown(prompt)

        history_snapshot = st.session_state.messages[:-1]
        reply = generate_reply(prompt, history_snapshot)
        sticker_path = choose_sticker(prompt, reply)

        st.session_state.messages.append({
            "role": "assistant",
            "content": reply,
            "sticker": sticker_path,
        })
        with st.chat_message("assistant", avatar="✨"):
            st.markdown(reply)
            if sticker_path and Path(sticker_path).exists():
                st.image(sticker_path, width=140)
