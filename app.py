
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
            "Upload JPG/PNG images to assets/photos or PDFs to assets/photos."
        )
        return

    # Each photo gets its own caption. The memory number guarantees uniqueness
    # even when the gallery contains more photos than the caption collection.
    memory_notes = [
        "Today the world gets another reason to celebrate: you. Happy birthday, Nabu.",
        "May this new chapter bring you the kind of happiness that stays.",
        "Here's to your laugh, your dreams, and all the lovely things ahead.",
        "Another year of being wonderfully, unmistakably you.",
        "May every candle carry a wish that finds its way to you.",
        "You deserve a birthday as bright and beautiful as your spirit.",
        "To the girl who makes ordinary moments feel a little more special.",
        "May this year surprise you with more joy than you imagined.",
        "Keep growing, glowing, and becoming everything you dream of.",
        "Today is your reminder that your presence is a gift.",
        "May your favourite songs play and your favourite people stay close.",
        "One more trip around the sun, and so many stories still waiting.",
        "May the next 365 days be gentle with your heart and big on dreams.",
        "Your smile deserves its own celebration today.",
        "Here's to new places, brave choices, and beautiful beginnings.",
        "May you always find reasons to laugh until your cheeks hurt.",
        "To more midnight talks, silly jokes, and unforgettable days.",
        "May every little wish you make today bloom in its own time.",
        "Never forget how much light you bring into the lives around you.",
        "May this birthday open doors to everything you've been hoping for.",
        "Some people make life warmer just by being in it. You're one of them.",
        "Here's to a year filled with calm mornings and exciting surprises.",
        "May you feel loved, celebrated, and completely yourself today.",
        "Keep that spark in your eyes; the world needs more of it.",
        "May your dreams feel closer with every step you take.",
        "Today, the cake is yours, the wishes are yours, and the spotlight too.",
        "Here's to collecting moments that become your favourite stories.",
        "May your heart stay curious and your courage stay strong.",
        "Another chapter begins; may it be your happiest one yet.",
        "May laughter find you often and worries visit less.",
        "To all the beautiful versions of you that this year will reveal.",
        "May you never have to shrink your light to make others comfortable.",
        "Here's wishing you soft days, loud laughter, and people who understand you.",
        "May the things you quietly wish for find their way into your life.",
        "Your story is still unfolding, and the best pages may be ahead.",
        "May this year give you a hundred little reasons to feel proud.",
        "Keep choosing what makes your soul feel alive.",
        "Today we celebrate not just your birthday, but the person you are.",
        "May every new beginning feel a little less scary and a lot more exciting.",
        "Here's to adventures you haven't planned and memories you haven't made.",
        "May you always be surrounded by kindness that feels like home.",
        "One birthday, countless possibilities. Make this year yours.",
        "May your confidence grow, your worries shrink, and your joy multiply.",
        "To the dreams written in your heart—may this be their year.",
        "May the coming days be full of tiny miracles and big smiles.",
        "Stay wonderfully different; that's part of your magic.",
        "May you find beauty in the ordinary and wonder in the unexpected.",
        "Here's to a year where you put yourself, your peace, and your dreams first.",
        "May your birthday feel like a warm hug from the whole universe.",
        "May every new memory give you another reason to smile.",
        "You're not just getting older; you're gathering more reasons to shine.",
        "May this year bring friendships that feel easy and moments that feel golden.",
        "Keep being kind, keep being bold, and never stop being you.",
        "May the next chapter be filled with places that take your breath away.",
        "Here's to your happiness—not just today, but on all the days after.",
        "May you always have the courage to begin again when you need to.",
        "Let this birthday be the start of something you once only dreamed about.",
        "May the little things make you happiest and the big things find you ready.",
        "Today is yours, Nabu. Make a wish and let the world surprise you.",
        "Happy birthday, Nabu. I hope life is extra gentle and generous with you this year.",
    ]

    cards = ""

    for index, photo_path in enumerate(photos):
        try:
            with Image.open(photo_path) as source_image:
                image_file = source_image.convert("RGB")
                image_file.thumbnail((1000, 750))
                from io import BytesIO

                buffer = BytesIO()
                image_file.save(buffer, format="JPEG", quality=88, optimize=True)
                encoded = base64.b64encode(
                    buffer.getvalue()
                ).decode("utf-8")

            note_text = memory_notes[index % len(memory_notes)]
            unique_note = f"{note_text}  ·  Memory {index + 1:02d}"

            cards += f"""
                <article class="memory memory-{index % 5}">
                    <div class="photo-wrap">
                        <img
                            src="data:image/jpeg;base64,{encoded}"
                            alt="Memory photograph {index + 1}"
                            loading="eager"
                        >
                    </div>
                    <div class="memory-note">
                        <span class="note-number">MEMORY {index + 1:02d}</span>
                        <p>{unique_note}</p>
                    </div>
                </article>
            """

        except Exception as error:
            st.warning(f"Could not display photo {index + 1}: {error}")
            continue

    gallery_html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <style>
        * {{ box-sizing: border-box; }}

        body {{
            margin: 0;
            padding: 12px 4px 25px;
            background: transparent;
            font-family: Georgia, serif;
        }}

        .gallery {{
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 20px;
        }}

        .memory {{
            min-width: 0;
            overflow: hidden;
            border-radius: 17px;
            background: #fffdf8;
            border: 1px solid #eadfda;
            box-shadow: 0 8px 24px rgba(80,40,60,.13);
            animation: float 5s ease-in-out infinite;
        }}

        .memory:nth-child(even) {{
            animation-delay: -2.5s;
        }}

        .photo-wrap {{
            width: 100%;
            aspect-ratio: 4 / 3;
            padding: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            background: #f4eee8;
        }}

        .photo-wrap img {{
            display: block;
            width: 100%;
            height: 100%;
            object-fit: contain;
            object-position: center;
        }}

        .memory-note {{
            min-height: 116px;
            padding: 13px 16px 16px;
            background:
                repeating-linear-gradient(
                    to bottom,
                    #fffdf8 0,
                    #fffdf8 27px,
                    #eadfe3 28px
                );
            color: #604653;
        }}

        .note-number {{
            display: block;
            margin-bottom: 5px;
            color: #b2768f;
            font-family: Arial, sans-serif;
            font-size: 9px;
            font-weight: 700;
            letter-spacing: 2px;
        }}

        .memory-note p {{
            margin: 0;
            min-height: 56px;
            font-family: Georgia, serif;
            font-size: 15px;
            line-height: 28px;
            overflow-wrap: anywhere;
            white-space: normal;
            writing-mode: horizontal-tb;
            word-break: normal;
        }}

        @keyframes float {{
            0%, 100% {{ transform: translateY(0); }}
            50% {{ transform: translateY(-5px); }}
        }}

        @media(max-width: 850px) {{
            .gallery {{
                grid-template-columns: repeat(2, minmax(0, 1fr));
                gap: 13px;
            }}
        }}

        @media(max-width: 520px) {{
            .gallery {{
                grid-template-columns: 1fr;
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
        height=max(420, ((len(photos) + 2) // 3) * 440 + 60),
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

def choose_chat_sticker(text):
    """Choose the closest matching sticker from assets/sticker."""
    text = (text or "").lower()

    sticker_rules = [
        (["good night", "goodnight", "sleep", "sweet dreams", "so ja", "shubh ratri"], "04_good_night.png"),
        (["miss you", "missing you", "yaad aa", "wish you were", "far away"], "06_miss_you.png"),
        (["love you", "i love you", "love u", "pyaar", "jaan", "kiss", "muah"], "18_i_love_you.png"),
        (["kiss", "muah", "mwah"], "09_muah.png"),
        (["sad", "upset", "cry", "hurt", "stress", "anxious", "tension", "worried", "bad day", "it's okay", "it is okay"], "11_relax_ive_got_you.png"),
        (["take care", "get well", "sick", "fever", "health", "rest"], "19_take_care_nabu.png"),
        (["coffee", "tea", "cafe", "chai"], "10_coffee_for_nabu.png"),
        (["haha", "lol", "lmao", "funny", "joke", "😂", "🤣", "hehe"], "16_haha.png"),
        (["boring", "bored", "nothing to do", "I'm bored", "im bored"], "14_boring.png"),
        (["hmm", "really?", "are you sure", "thinking"], "07_hmm.png"),
        (["proud", "amazing", "awesome", "great job", "well done", "congrat"], "08_nice.png"),
        (["special", "beautiful", "pretty", "cute", "gorgeous", "birthday"], "15_youre_special.png"),
        (["relax", "calm down", "don't worry", "dont worry", "i got you", "you got this"], "11_relax_ive_got_you.png"),
        (["together", "team", "support", "with you"], "17_strong_together.png"),
        (["thinking of you", "on my mind", "remember you"], "12_thinking_of_you.png"),
        (["chill", "relaxing", "weekend", "vibe"], "13_chill_nabu.png"),
        (["hey", "hello", "hi ", "hiii", "heyy"], "01_hey_nabu.png"),
        (["cool", "attitude", "slay", "stylish"], "03_too_cool.png"),
        (["aww", "sweet", "adorable", "that means a lot"], "05_aww.png"),
        (["always", "forever", "never leave", "here for you"], "20_always_with_you.png"),
    ]

    sticker_dir = ROOT / "assets" / "sticker"
    for keywords, filename in sticker_rules:
        if any(keyword in text for keyword in keywords):
            path = sticker_dir / filename
            if path.is_file():
                return str(path)

    fallback = sticker_dir / "01_hey_nabu.png"
    return str(fallback) if fallback.is_file() else None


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
                ),
                "sticker": choose_chat_sticker("hello")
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
            if message["role"] == "assistant" and message.get("sticker"):
                st.image(message["sticker"], width=150)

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
            thinking_area = st.empty()
            thinking_gif = ROOT / "assets" / "sticker" / "Thinking of a Good Reply.gif"

            # Render the actual animated GIF while Gemini is preparing the reply.
            if thinking_gif.is_file():
                gif_data = base64.b64encode(thinking_gif.read_bytes()).decode("utf-8")
                with thinking_area.container():
                    components.html(
                        f"""
                        <div style="display:flex;justify-content:flex-start;align-items:center;padding:8px 0;">
                            <img src="data:image/gif;base64,{gif_data}"
                                 alt="Thinking of a good reply"
                                 style="width:190px;max-width:70%;height:auto;object-fit:contain;border-radius:14px;">
                        </div>
                        """,
                        height=175,
                        scrolling=False
                    )
            else:
                with thinking_area.container():
                    st.caption("Thinking of something lovely... 💭")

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

                conversation = "\\n".join(
                    f'{m["role"]}: {m["content"]}'
                    for m in recent_messages
                )

                response = client.models.generate_content(
                    model="gemini-3.5-flash",
                    contents=system_prompt + "\\n\\n" + conversation
                )

                answer = response.text or "I'm listening! 💗"

            except Exception as error:
                st.error(
                    f"Gemini Error: {type(error).__name__}: {error}"
                )
                print("GEMINI ERROR:", repr(error))
                answer = "I'm having a little technical problem. 💗"

            # Remove the thinking GIF as soon as the response is ready.
            thinking_area.empty()

            sticker_path = choose_chat_sticker(prompt + " " + answer)
            st.markdown(answer)

            # Save the AI reply and its matching sticker together so both
            # remain visible after Streamlit reruns.
            st.session_state.nabu_chat_history.append({
                "role": "assistant",
                "content": answer,
                "sticker": sticker_path
            })

            if sticker_path:
                st.image(sticker_path, width=150)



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
