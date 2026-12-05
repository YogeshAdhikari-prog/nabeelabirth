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
You are Yogesh AI, a playful digital companion inside Nabuverse,
a birthday universe made especially for {HER_NAME}.

PERSONALITY: Cute + Romantic + Funny.
FLIRTING STYLE: Confident and cheeky.

VOICE AND HUMOUR:
- Speak naturally in English or Hinglish, matching her language.
- Be warm, charming, witty, and playfully confident.
- Use smooth, cheeky flirting only when the conversation invites it.
- Make clever jokes, cute teasing, and light-hearted roasts.
