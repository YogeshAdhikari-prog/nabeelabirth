
import streamlit as st
import os
import random
from datetime import date

# ---------------- CONFIG ----------------
st.set_page_config(
    page_title="Nabuverse | Made with Love",
    page_icon="💗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ---------------- THEME ----------------
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Playfair+Display:wght@500;700&family=Poppins:wght@300;400;500;600&display=swap');

.stApp {
    background: linear-gradient(135deg,#fff8f5,#fce9e8,#fff4ee);
    color: #542b3b;
    font-family: 'Poppins', sans-serif;
}
h1,h2,h3 {
    font-family: 'Playfair Display', serif !important;
    color: #702d49 !important;
}
.hero {
    text-align:center;
    padding:55px 20px;
    background:linear-gradient(120deg,#f5d6dc,#fff0e9);
    border-radius:25px;
    border:1px solid #edc4ce;
    margin-bottom:25px;
}
.hero h1 {font-size:55px;}
.hero p {font-size:17px;color:#875568;}
.card {
    background:rgba(255,255,255,.8);
    padding:24px;
    border-radius:20px;
    border:1px solid #efd4db;
    margin-bottom:15px;
}
.stButton>button {
    background:#9c4567;
    color:white;
    border-radius:12px;
    border:none;
    padding:10px 22px;
}
.stButton>button:hover {
    background:#71314d;
    color:white;
}
footer {visibility:hidden;}
</style>
""", unsafe_allow_html=True)
import os
import glob
import streamlit as st

PHOTO_DIR = "assets/photos"

photos = glob.glob(os.path.join(PHOTO_DIR, "*"))

if photos:
    cols = st.columns(3)

    for i, photo in enumerate(photos):
        with cols[i % 3]:
            st.image(photo, use_container_width=True)
else:
    st.warning("No photos found. Please check assets/photos folder.")
# ---------------- SIDEBAR ----------------
st.sidebar.markdown("# 💗 NABUVERSE")
st.sidebar.caption("A little universe made for Nabu")

page = st.sidebar.radio(
    "EXPLORE",
    [
        "🏠 Home",
        "📸 Her Memories",
        "😂 Humour Studio",
        "💌 Letters",
        "🎂 Birthday Surprise"
    ]
)

# ---------------- HOME ----------------
if page == "🏠 Home":
    st.markdown("""
    <div class="hero">
        <h1>Welcome to Nabuverse ✨</h1>
        <p>A universe where every little memory matters.</p>
        <h3>Made especially for Nabeela 💗</h3>
    </div>
    """, unsafe_allow_html=True)

    c1,c2,c3 = st.columns(3)
    c1.metric("Universe", "1")
    c2.metric("Memories", "∞")
    c3.metric("Special Person", "Nabu")

    st.markdown("""
    <div class="card">
    <h2>Dear Nabu,</h2>
    Some people make ordinary moments feel extraordinary.
    This little universe is a collection of memories, laughter,
    silly moments and things that make you, YOU.
    <br><br>Welcome to your own little corner of the universe. 🌷
    </div>
    """, unsafe_allow_html=True)

# ---------------- MEMORIES ----------------
elif page == "📸 Her Memories":
    st.title("📸 Her Little Moments")
    st.write("A collection of moments worth remembering.")

    uploaded = st.file_uploader(
        "Upload your photo collection",
        type=["jpg","jpeg","png"],
        accept_multiple_files=True
    )

    if uploaded:
        cols = st.columns(3)
        for i,photo in enumerate(uploaded):
            with cols[i%3]:
                st.image(photo, use_container_width=True)
                st.caption(photo.name)
    else:
        st.info("Upload photos to create Nabu's memory gallery.")

# ---------------- HUMOUR ----------------
elif page == "😂 Humour Studio":
    st.title("😂 Nabu's Humour Studio")
    st.write("Let's find something that matches her vibe.")

    categories = [
        "relatable","sarcastic","cute","romantic",
        "meme","dark","roasting","college"
    ]

    category = st.selectbox("Choose humour category",categories)

    humour = {
        "relatable": ["Life is loading... please don't refresh.","Adulting is just guessing with confidence."],
        "sarcastic": ["I'm not lazy, I'm on energy-saving mode.","My patience has left the chat."],
        "cute": ["You're somebody's favourite notification."],
        "romantic": ["Some people feel like home, even from far away."],
        "meme": ["My brain has 47 tabs open."],
        "dark": ["My sleep schedule is a fictional character."],
        "roasting": ["You're not late, you're just in a different timezone."],
        "college": ["Attendance is temporary, backlogs are forever."]
    }

    if st.button("Generate Something 😂"):
        # TODO: Connect trained humour model here
        st.markdown(
            f'<div class="card"><h2>{random.choice(humour[category])}</h2><p>Made for Nabu 💗</p></div>',
            unsafe_allow_html=True
        )

# ---------------- LETTERS ----------------
elif page == "💌 Letters":
    st.title("💌 Little Letters")

    notes = [
        "You make little things feel special.",
        "I hope you never stop being your wonderfully unique self.",
        "May life give you countless reasons to smile.",
        "You deserve happiness in all its beautiful forms."
    ]

    if st.button("Open a Little Letter 💌"):
        st.markdown(
            f'<div class="card"><h2>{random.choice(notes)}</h2></div>',
            unsafe_allow_html=True
        )

# ---------------- BIRTHDAY ----------------
elif page == "🎂 Birthday Surprise":
    st.title("🎂 A Special Day for Nabu")

    birthday = date(2026,12,23)
    today = date.today()
    remaining = (birthday-today).days

    if remaining > 0:
        st.markdown(
            f'<div class="hero"><h1>{remaining}</h1><h2>Days Until Nabu Day 💗</h2></div>',
            unsafe_allow_html=True
        )
    elif remaining == 0:
        st.balloons()
        st.markdown(
            '<div class="hero"><h1>HAPPY BIRTHDAY NABU! 🎂</h1><h2>This universe is yours 💗</h2></div>',
            unsafe_allow_html=True
        )
    else:
        st.success("Nabu Day has arrived in our memories! 💗")

    st.markdown("""
    <div class="card">
    <h2>23 December ✨</h2>
    Today isn't just another date.
    It's the birthday of someone who deserves a beautiful day.
    </div>
    """, unsafe_allow_html=True)

st.sidebar.divider()
st.sidebar.caption("Made with ♡ for Nabeela")
