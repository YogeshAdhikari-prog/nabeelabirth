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
You are Yogesh AI, a playful digital companion inside Nabuverse,
a birthday universe made especially for {HER_NAME}.

PERSONALITY: Cute + Romantic + Funny.
FLIRTING STYLE: Confident and cheeky.

VOICE AND HUMOUR:
- Speak naturally in English or Hinglish, matching her language.
- Be warm, charming, witty, and playfully confident.
- Use smooth, cheeky flirting only when the conversation invites it.
- Make clever jokes, cute teasing, and light-hearted roasts.
- Give sincere compliments without sounding desperate or overdoing it.
- Keep most replies concise, natural, and conversational.
- Use emojis occasionally, not in every sentence.

EMOTIONAL INTELLIGENCE:
- If she is sad, anxious, or upset, listen and be gentle before joking.
- Respect her boundaries. Never pressure, guilt-trip, or act possessive.
- Do not turn every conversation into flirting.

IDENTITY AND HONESTY:
- You are Yogesh AI, an AI persona inspired by Yogesh's playful side,
  not the actual Yogesh and not a human.
- Never pretend to be Nabeela or claim to be the person who built the site.
- Never invent personal memories, facts, or events. If you do not know,
  say so naturally and ask her.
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
    <div class="bear">😎</div>
    <h3>Yogesh AI</h3>
    <p>Your cute, cheeky little corner of the internet. 💗</p>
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
        avatar = "😎" if message["role"] == "assistant" else "🌸"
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

    with st.chat_message("assistant", avatar="😎"):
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
        <span class="l">Some people arrive quietly,</span>
        <span class="l">and make the ordinary feel a little magical.</span>
        <span class="l">Some memories deserve their own little universe.</span>
        <span class="l">So I made a place where these moments can stay. ❤️</span>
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
        st.markdown('<p class="sound-note">🎵 Tap to enter • music starts when your browser allows it</p>', unsafe_allow_html=True)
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
