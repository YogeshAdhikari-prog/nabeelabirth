
import os
import glob
import base64
import hashlib
import fitz
from pathlib import Path
from datetime import date

import streamlit as st
import streamlit.components.v1 as components
import fitz  # PyMuPDF
from PIL import Image, UnidentifiedImageError
from google import genai

import streamlit as st
import streamlit.components.v1 as components

def nabuverse_welcome():
    st.markdown("""
    <style>
    .welcome {
        text-align: center;
        padding: 65px 15px 35px;
        background: linear-gradient(135deg,#fff0f5,#fce4ec,#fff7f0);
        border-radius: 25px;
        color: #743c55;
    }
    .welcome h1 {
        font-family: Georgia, serif;
        font-size: 38px;
        color: #b34e78;
    }
    .welcome p {
        font-family: Georgia, serif;
        font-size: 17px;
        line-height: 1.9;
    }
    .welcome .heart {
        font-size: 35px;
        animation: pulse 1.5s infinite;
    }
    @keyframes pulse {
        50% { transform: scale(1.2); }
    }
    </style>

    <div class="welcome">
        <div class="heart">♡</div>
        <h1>A little universe, made just for you</h1>
        <p>
        Some people enter our lives quietly…<br>
        And somehow make everything a little more beautiful.<br><br>
        Some memories deserve more than photographs.<br>
        Some moments deserve to be remembered forever.<br><br>
        And some people…<br>
        make us understand why they call this love.
        </p>
        <h3>Welcome to your little universe, Nabu. ❤️</h3>
        <p>This one's for you. 🌷</p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")
    if st.button("Enter Nabuverse ❤️", use_container_width=True):
        st.session_state["nabu_entered"] = True
        st.rerun()



# --------------------------------------------------
# PAGE CONFIG
# --------------------------------------------------

st.set_page_config(
    page_title="Nabuverse | A Little World of You",
    page_icon="💗",
    layout="wide",
    initial_sidebar_state="collapsed"
)

ROOT = Path(__file__).parent
PHOTO_DIR = ROOT / "assets" / "photos"
PDF_DIR = ROOT / "assets" / "pdfs"
CACHE_DIR = ROOT / ".nabu_photo_cache"

for folder in (PHOTO_DIR, PDF_DIR, CACHE_DIR):
    folder.mkdir(parents=True, exist_ok=True)


# --------------------------------------------------
# DESIGN
# --------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

.stApp {
    background:
        radial-gradient(circle at 10% 5%, #ffe4ed 0, transparent 30%),
        radial-gradient(circle at 90% 20%, #fce8f1 0, transparent 28%),
        #fffaf9;
    color: #392b32;
}

.block-container {
    max-width: 1150px;
    padding-top: 2rem;
    padding-bottom: 4rem;
}

h1, h2, h3 {
    font-family: 'Playfair Display', serif !important;
    color: #593748 !important;
}

.hero {
    text-align: center;
    padding: 65px 20px 55px;
    border-radius: 28px;
    background: linear-gradient(135deg, #f8dce7, #fff0f2, #f9e8df);
    box-shadow: 0 12px 35px rgba(117, 69, 89, .09);
    margin-bottom: 25px;
}

.hero h1 {
    font-size: clamp(42px, 7vw, 76px);
    margin: 0;
    letter-spacing: -2px;
}

.hero p {
    color: #805c6c;
    font-size: 17px;
    margin-top: 12px;
}

.eyebrow {
    color: #a05c7b;
    letter-spacing: 4px;
    text-transform: uppercase;
    font-size: 11px;
    font-weight: 700;
}

.soft-card {
    background: rgba(255,255,255,.78);
    border: 1px solid #f2dce5;
    border-radius: 22px;
    padding: 23px;
    box-shadow: 0 8px 24px rgba(90,50,70,.05);
}

div[data-testid="stChatMessage"] {
    background: rgba(255,255,255,.82);
    border: 1px solid #f2dce5;
    border-radius: 18px;
    padding: 12px;
}

.stChatInput textarea {
    background: white !important;
}

button[kind="primary"] {
    background: #a75f7e !important;
    border: none !important;
}

footer {
    visibility: hidden;
}

#MainMenu {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# PDF PHOTO EXTRACTION
# --------------------------------------------------

def extract_pdf_pages():

    extracted = []

    # Find PDFs anywhere inside the repository
    pdf_files = [
        p for p in ROOT.rglob("*")
        if p.is_file()
        and p.suffix.lower() == ".pdf"
        and ".git" not in p.parts
        and CACHE_DIR not in p.parents
    ]

    for pdf_path in sorted(pdf_files):
        try:
            pdf_bytes = pdf_path.read_bytes()
            pdf_hash = hashlib.md5(pdf_bytes).hexdigest()[:16]

            with fitz.open(
                stream=pdf_bytes,
                filetype="pdf"
            ) as document:

                for page_number, page in enumerate(document):

                    output = CACHE_DIR / (
                        f"{pdf_hash}_page_{page_number + 1}.jpg"
                    )

                    if not output.exists():
                        pix = page.get_pixmap(
                            matrix=fitz.Matrix(2, 2),
                            alpha=False
                        )
                        pix.save(str(output))

                    extracted.append(str(output))

        except Exception as error:
            st.warning(
                f"Could not process {pdf_path.name}: {error}"
            )

    return extracted

# --------------------------------------------------
# FIND VALID PHOTOS
# --------------------------------------------------


def get_all_photos():

    valid_photos = []

    image_extensions = {
        ".jpg", ".jpeg", ".png", ".webp"
    }

    if PHOTO_DIR.exists():

        for file in PHOTO_DIR.rglob("*"):

            if not file.is_file():
                continue

            if file.suffix.lower() not in image_extensions:
                continue

            try:
                with Image.open(file) as img:
                    img.verify()

                valid_photos.append(str(file))

            except (UnidentifiedImageError, OSError):
                continue

    valid_photos.extend(extract_pdf_pages())

    return list(dict.fromkeys(valid_photos))

# --------------------------------------------------
# CINEMATIC MEMORY GALLERY
# --------------------------------------------------

def show_motion_memories(photos):
    st.markdown("## Little Moments, Forever")
    st.caption(
        "Some memories never get old. They just become more precious. 💗"
    )

    if not photos:
        st.info(
            "Your memory gallery is waiting for photos. "
            "Upload JPG/PNG images to assets/photos or PDFs to assets/pdfs."
        )
        return

    cards = ""

    for index, photo_path in enumerate(photos):
        try:
            with Image.open(photo_path) as image_file:
                image_file.thumbnail((900, 900))
                from io import BytesIO

                buffer = BytesIO()
                image_file.save(buffer, format="JPEG", quality=85)
                encoded = base64.b64encode(
                    buffer.getvalue()
                ).decode("utf-8")

            cards += f"""
                <div class="memory memory-{index % 5}">
                    <img src="data:image/jpeg;base64,{encoded}">
                    <div class="memory-overlay">
                        <span>♡</span>
                    </div>
                </div>
            """

        except Exception:
            continue

    gallery_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <style>
        * {{ box-sizing: border-box; }}

        body {{
            margin: 0;
            padding: 12px 4px 25px;
            background: transparent;
            font-family: sans-serif;
        }}

        .gallery {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 17px;
        }}

        .memory {{
            position: relative;
            height: 285px;
            overflow: hidden;
            border-radius: 19px;
            background: #f5dce5;
            box-shadow: 0 8px 24px rgba(80,40,60,.13);
            animation: float 5s ease-in-out infinite;
        }}

        .memory:nth-child(even) {{
            animation-delay: -2.5s;
        }}

        .memory img {{
            width: 100%;
            height: 100%;
            object-fit: cover;
            display: block;
            animation: breathe 12s ease-in-out infinite alternate;
            transition: transform .8s ease, filter .8s ease;
        }}

        .memory:hover img {{
            transform: scale(1.13);
            filter: brightness(.82);
        }}

        .memory-overlay {{
            position: absolute;
            inset: 0;
            display: flex;
            justify-content: center;
            align-items: center;
            color: white;
            font-size: 42px;
            opacity: 0;
            transition: opacity .5s ease;
            pointer-events: none;
        }}

        .memory:hover .memory-overlay {{
            opacity: 1;
        }}

        @keyframes float {{
            0%, 100% {{ transform: translateY(0); }}
            50% {{ transform: translateY(-7px); }}
        }}

        @keyframes breathe {{
            from {{ transform: scale(1); }}
            to {{ transform: scale(1.08); }}
        }}

        @media(max-width: 650px) {{
            .gallery {{
                grid-template-columns: repeat(2, minmax(0, 1fr));
                gap: 10px;
            }}
            .memory {{
                height: 220px;
            }}
        }}
    </style>
    </head>
    <body>
        <div class="gallery">{cards}</div>
    </body>
    </html>
    """

    components.html(
        gallery_html,
        height=max(320, ((len(photos) + 2) // 3) * 305 + 35),
        scrolling=True
    )



# ==========================================
# 💗 NABUVERSE — BEAUTIFUL AI CHATBOT
# ==========================================


def get_gemini_client():
    try:
        api_key = st.secrets.get("GEMINI_API_KEY", "")
        if not api_key:
            return None

        return genai.Client(api_key=api_key)

    except Exception as e:
        st.error(f"Gemini connection error: {e}")
        return None

def show_chatbot():

    st.markdown("""
    <style>
    .chat-heading {
        text-align: center;
        font-size: 34px;
        font-weight: 800;
        color: #bd668b;
        margin-bottom: 5px;
    }

    .chat-subtitle {
        text-align: center;
        color: #a77c91;
        font-size: 14px;
        margin-bottom: 22px;
    }

    .chat-card {
        background: linear-gradient(135deg, #fff0f6, #fff8fb);
        border: 1px solid #f4d5e3;
        border-radius: 22px;
        padding: 20px;
        text-align: center;
        margin-bottom: 18px;
        box-shadow: 0 5px 20px rgba(190, 100, 140, 0.08);
    }

    .chat-avatar {
        font-size: 48px;
        animation: heartbeat 2s infinite;
    }

    @keyframes heartbeat {
        0%, 100% { transform: scale(1); }
        50% { transform: scale(1.12); }
    }

    .chat-card h3 {
        color: #b65d83;
        margin: 8px 0;
    }

    .chat-card p {
        color: #9b7186;
        margin: 0;
        font-size: 13px;
    }

    div[data-testid="stChatMessage"] {
        border-radius: 18px;
        padding: 12px;
        border: 1px solid #f5e0e9;
        background: rgba(255, 244, 249, 0.65);
        margin-bottom: 10px;
    }

    div[data-testid="stChatInput"] {
        border: 1px solid #e9b8cd;
        border-radius: 18px;
    }

    </style>
    """, unsafe_allow_html=True)

    st.markdown(
        '<div class="chat-heading">A Little Someone to Talk To ♡</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        '<div class="chat-subtitle">A tiny universe where every thought matters.</div>',
        unsafe_allow_html=True
    )

    st.markdown("""
    <div class="chat-card">
        <div class="chat-avatar">🧸💗</div>
        <h3>Hello, Sunshine!</h3>
        <p>I'm your little AI companion. Tell me about your day.</p>
    </div>
    """, unsafe_allow_html=True)

    client = get_gemini_client()

    if client is None:
        st.warning(
            "Chatbot is sleeping! Add GEMINI_API_KEY "
            "in Streamlit Cloud → Settings → Secrets."
        )
        return

    if "nabu_chat_history" not in st.session_state:
        st.session_state.nabu_chat_history = [
            {
                "role": "assistant",
                "content": (
                    "Hellooo! 💗 I'm so happy you're here! "
                    "What's happening in your little world today?"
                )
            }
        ]

    # Clear conversation button
    col1, col2 = st.columns([4, 1])

    with col2:
        if st.button("🗑️ Clear", key="clear_nabu_chat"):
            st.session_state.nabu_chat_history = []
            st.rerun()

    # Display conversation
    for message in st.session_state.nabu_chat_history:
        with st.chat_message(
            message["role"],
            avatar="🧸" if message["role"] == "assistant" else "🌸"
        ):
            st.markdown(message["content"])

    # Chat input
    prompt = st.chat_input("Write your heart out... 💌")

    if prompt:

        st.session_state.nabu_chat_history.append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message("user", avatar="🌸"):
            st.markdown(prompt)

        with st.chat_message("assistant", avatar="🧸"):

   
            with st.spinner("Thinking of something lovely... 💭"):
                try:
                    system_prompt = """
                    You are a sweet, intelligent and friendly AI companion
                    inside Nabuverse, a personalized birthday website.

                    Be warm, funny, caring and playful.
                    Speak naturally in English or Hinglish.
                    Use emojis occasionally.
                    Keep replies conversational and thoughtful.
                    Never pretend to be a real human.
                    Never claim to be Nabeela.
                    """

                    recent_messages = st.session_state.nabu_chat_history[-12:]

                    conversation = "\n".join(
                        f'{m["role"]}: {m["content"]}'
                        for m in recent_messages
                    )

                    response = client.models.generate_content(
                       model="gemini-3.5-flash-lite",
                        contents=system_prompt + "\n\n" + conversation
                    )

                    answer = response.text or "I'm listening! 💗"

                except Exception as error:
                    st.error(
                        f"Gemini Error: {type(error).__name__}: {error}"
                    )
                    print("GEMINI ERROR:", repr(error))
                    answer = "I'm having a little technical problem. 💗"

                st.markdown(answer)



# ==========================================
# END OF CHATBOT
# ==========================================



# --------------------------------------------------
# MAIN WEBSITE
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <div class="eyebrow">A little universe made with love</div>
    <h1>Welcome to Nabuverse ♡</h1>
    <p>A place for memories, smiles, little surprises and you.</p>
</div>
""", unsafe_allow_html=True)

birthday = date(2026, 12, 23)
today = date.today()
days_left = (birthday - today).days

if days_left > 0:
    st.markdown(
        f"<p style='text-align:center;color:#98627a;'>"
        f"Counting down to your special day · "
        f"<b>{days_left} days to go</b> 🎂</p>",
        unsafe_allow_html=True
    )
elif days_left == 0:
    st.markdown(
        "<h2 style='text-align:center;'>HAPPY BIRTHDAY! 🎂💗</h2>",
        unsafe_allow_html=True
    )

home, memories, chat = st.tabs([
    "🏡 Home",
    "📸 Memories",
    "💬 Chat with me"
])

with home:
    st.markdown("## Made of little things")
    st.markdown("""
    <div class="soft-card">
        <h3>For the moments worth keeping ♡</h3>
        <p>
        Every photograph has a story. Every smile has a memory.
        This little universe is a collection of moments,
        laughter and things that make life special.
        </p>
        <p><b>Take your time. Explore. This place is yours.</b></p>
    </div>
    """, unsafe_allow_html=True)

    st.write("")
    st.markdown("### A little birthday reminder")
    st.markdown(
        "<div class='soft-card'>"
        "You don't need a special occasion to be celebrated. "
        "You deserve little reasons to smile every day. 💗"
        "</div>",
        unsafe_allow_html=True
    )

with memories:
    photos = get_all_photos()
    show_motion_memories(photos)

with chat:
    show_chatbot()

st.markdown("---")
st.markdown(
    "<p style='text-align:center;color:#a17b8d;'>"
    "Made with a little code and a lot of heart ♡"
    "</p>",
    unsafe_allow_html=True
)
