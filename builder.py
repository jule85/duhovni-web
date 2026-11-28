import os
import glob
import json
import shutil
import datetime
import re
import time
from google import genai

# 1. Postavke datuma (hrvatsko vrijeme)
danas = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1)))
datum_str = danas.strftime("%Y-%m-%d")
datum_hr = danas.strftime("%d. %m. %Y.")

os.makedirs("arhiva", exist_ok=True)

if os.path.exists("index.html"):
    with open("index.html", "r", encoding="utf-8") as f:
        stari_sadrzaj = f.read()
    match = re.search(r'<meta name="datum" content="([^"]+)">', stari_sadrzaj)
    if match and match.group(1) != datum_str:
        shutil.copy("index.html", f"arhiva/{match.group(1)}.html")

# 2. Gemini API
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

prompt = f"""
Danas je datum: {datum_hr}.
Ti si vrhunski katolički duhovni pisac. Za datum {datum_hr} pripremi dnevni duhovni sadržaj na hrvatskom jeziku.
Vrati ISKLJUČIVO validan JSON objekt (bez markdown oznaka) sa sljedećim ključevima:
{{
  "liturgijsko_vrijeme": "npr. Došašće / Korizma / Vrijeme kroz godinu / Svetkovina",
  "boja_hex": "hex boja prikladna za današnji liturgijski dan (npr. #7c3aed za došašće/korizmu, #d97706 za svetkovine, #059669 za vrijeme kroz godinu, #dc2626 za mučenike)",
  "svetac_naslov": "Ime sveca ili blagdana dana",
  "svetac_podnaslov": "Kratka odrednica (npr. Mučenik, I. stoljeće)",
  "svetac_tekst": "Inspirativni životopis i glavna poruka (120-160 riječi)",
  "molitva_tekst": "Duboka, osobna molitva dana (100-140 riječi)",
  "razmatranje_tekst": "Kontemplativno razmatranje za svakodnevni život (150-190 riječi)",
  "krepost_naziv": "Naziv jedne kreposti (npr. Poniznost / Strpljivost / Sabranost)",
  "krepost_izazov": "Konkretan, mali praktični izazov kako tu krepost uvježbati baš danas (70-100 riječi)",
  "ispit_savjesti": [
    "Prvo konkretno pitanje za večernji ispit savjesti?",
    "Drugo konkretno pitanje?",
    "Treće konkretno pitanje?"
  ],
  "zahvala_tekst": "Kratak, snažan poticaj na čemu danas zahvaliti Bogu (60-90 riječi)"
}}
"""

modeli = ["gemini-3.8-flash", "gemini-3.8-flash-lite", "gemini-3.8-flash", "gemini-3.8-flash-lite"]
response = None

for pokusaj, naziv_modela in enumerate(modeli, start=1):
    try:
        print(f"Pokušaj {pokusaj}: spajanje na {naziv_modela}...")
        response = client.models.generate_content(
            model=naziv_modela,
            contents=prompt,
        )
        break
    except Exception as e:
        print(f"Model trenutno zauzet ({e}), čekam 15 sekundi...")
        if pokusaj == len(modeli):
            raise
        time.sleep(15)

sirovi_json = response.text.strip()
sirovi_json = re.sub(r'^```json\s*', '', sirovi_json)
sirovi_json = re.sub(r'\s*```$', '', sirovi_json)
podaci = json.loads(sirovi_json)

# 3. Izbornik arhive
arhivske_datoteke = sorted(glob.glob("arhiva/*.html"), reverse=True)
opcije_izbornika = f'<option value="/index.html" selected>Danas · {datum_hr}</option>\n'
for putanja in arhivske_datoteke:
    ime = os.path.basename(putanja)
    d = ime.replace(".html", "")
    if d != datum_str:
        opcije_izbornika += f'<option value="/arhiva/{ime}">{d}</option>\n'

ispit_html = "".join([f'<li class="question-item">{q}</li>' for q in podaci["ispit_savjesti"]])

# 4. Nadograđeni Focus-Intensive HTML predložak
html_template = """<!DOCTYPE html>
<html lang="hr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="datum" content="__DATUM_STR__">
<title>__SVETAC_NASLOV__ · Dnevni Fokus</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,400&family=Plus+Jakarta+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #09090b;
    --surface: rgba(24, 24, 27, 0.55);
    --border: rgba(255, 255, 255, 0.08);
    --text: #f4f4f5;
    --muted: #a1a1aa;
    --accent: __ACCENT__;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    background: var(--bg);
    color: var(--text);
    font-family: 'Plus Jakarta Sans', sans-serif;
    min-height: 100vh;
    overflow-x: hidden;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    transition: background 0.8s ease;
  }

  /* Ambientalna liturgijska aura */
  .aura {
    position: fixed;
    top: 50%;
    left: 50%;
    width: 65vw;
    height: 65vw;
    max-width: 750px;
    max-height: 750px;
    transform: translate(-50%, -50%);
    background: radial-gradient(circle, var(--accent) 0%, transparent 70%);
    opacity: 0.16;
    filter: blur(80px);
    pointer-events: none;
    z-index: 0;
    animation: breathe 9s ease-in-out infinite;
    transition: opacity 0.8s ease;
  }
  @keyframes breathe {
    0%, 100% { transform: translate(-50%, -50%) scale(0.92); opacity: 0.14; }
    50% { transform: translate(-50%, -50%) scale(1.12); opacity: 0.24; }
  }

  /* Vodič za disanje (vidljiv samo u načinu Sabranosti) */
  .breath-guide {
    display: none;
    flex-direction: column;
    align-items: center;
    gap: 10px;
    margin-bottom: 24px;
    animation: fadeIn 0.8s ease forwards;
  }
  .breath-ring {
    width: 38px;
    height: 38px;
    border-radius: 50%;
    border: 1.5px solid var(--accent);
    box-shadow: 0 0 20px var(--accent);
    animation: breathCycle 12s ease-in-out infinite;
  }
  .breath-label {
    font-size: 11px;
    letter-spacing: 0.22em;
    text-transform: uppercase;
    color: var(--muted);
  }
  @keyframes breathCycle {
    0%, 100% { transform: scale(0.65); opacity: 0.45; }
    33% { transform: scale(1.25); opacity: 1; }
    66% { transform: scale(1.25); opacity: 0.9; }
  }
  @keyframes fadeIn {
    from { opacity: 0; transform: translateY(-6px); }
    to { opacity: 1; transform: translateY(0); }
  }

  header {
    position: relative;
    z-index: 10;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 20px 28px;
    transition: all 0.5s ease;
  }
  .liturgy-badge {
    font-size: 12px;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--muted);
    display: flex;
    align-items: center;
    gap: 10px;
    transition: opacity 0.4s ease;
  }
  .liturgy-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--accent);
    box-shadow: 0 0 12px var(--accent);
  }
  .controls { display: flex; gap: 10px; align-items: center; }
  select, .btn-pill {
    background: var(--surface);
    backdrop-filter: blur(12px);
    border: 1px solid var(--border);
    color: var(--text);
    padding: 8px 14px;
    border-radius: 999px;
    font-size: 13px;
    cursor: pointer;
    transition: all 0.25s ease;
    outline: none;
  }
  select:hover, .btn-pill:hover {
    border-color: rgba(255,255,255,0.25);
    background: rgba(39, 39, 42, 0.8);
  }

  /* STANJE DUBOKE SABRANOSTI (FOCUS MODE) */
  body.focus-active {
    background: #040405;
  }
  body.focus-active .aura {
    opacity: 0.28;
    animation-duration: 12s;
  }
  body.focus-active .liturgy-badge,
  body.focus-active select,
  body.focus-active footer {
    opacity: 0;
    pointer-events: none;
    transform: translateY(8px);
  }
  body.focus-active .breath-guide {
    display: flex;
  }
  body.focus-active main {
    max-width: 780px;
  }
  body.focus-active .content-body {
    background: transparent;
    border-color: transparent;
    box-shadow: none;
    backdrop-filter: none;
    padding: 12px 0;
    font-size: clamp(1.2rem, 2.6vw, 1.45rem);
    line-height: 2;
    text-align: center;
  }
  body.focus-active .eyebrow,
  body.focus-active h1,
  body.focus-active .subtitle {
    text-align: center;
  }
  body.focus-active .question-item {
    border-left: none;
    padding-left: 0;
    padding-bottom: 14px;
    border-bottom: 1px solid rgba(255,255,255,0.08);
  }
  body.focus-active #focusBtn {
    border-color: var(--accent);
    color: var(--text);
    background: rgba(255,255,255,0.04);
  }

  main {
    position: relative;
    z-index: 5;
    max-width: 720px;
    width: 100%;
    margin: 0 auto;
    padding: 20px 24px;
    flex: 1;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    transition: max-width 0.5s ease;
  }
  .slide {
    display: none;
    width: 100%;
    animation: revealText 0.75s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }
  .slide.active { display: block; }
  @keyframes revealText {
    0% { opacity: 0; transform: translateY(18px); filter: blur(8px); }
    100% { opacity: 1; transform: translateY(0); filter: blur(0); }
  }
  .eyebrow {
    font-size: 12px;
    text-transform: uppercase;
    letter-spacing: 0.18em;
    color: var(--accent);
    margin-bottom: 14px;
    font-weight: 600;
  }
  h1 {
    font-family: 'Cormorant Garamond', serif;
    font-size: clamp(2.2rem, 5vw, 3.4rem);
    font-weight: 600;
    line-height: 1.1;
    margin-bottom: 10px;
  }
  .subtitle {
    color: var(--muted);
    font-size: 15px;
    margin-bottom: 28px;
    font-style: italic;
  }
  .content-body {
    font-size: clamp(1.05rem, 2.2vw, 1.22rem);
    line-height: 1.85;
    color: #e4e4e7;
    font-weight: 300;
    background: var(--surface);
    backdrop-filter: blur(16px);
    border: 1px solid var(--border);
    padding: 32px;
    border-radius: 24px;
    box-shadow: 0 24px 60px rgba(0,0,0,0.45);
    transition: all 0.5s ease;
  }
  .prayer-style {
    font-family: 'Cormorant Garamond', serif;
    font-size: clamp(1.35rem, 2.8vw, 1.65rem);
    line-height: 1.75;
    font-style: italic;
  }
  .question-list {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 18px;
  }
  .question-item {
    padding-left: 20px;
    border-left: 2px solid var(--accent);
    font-size: 1.1rem;
    line-height: 1.6;
  }
  footer {
    position: relative;
    z-index: 10;
    padding: 24px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 16px;
    transition: all 0.5s ease;
  }
  .nav-bar { display: flex; align-items: center; gap: 16px; }
  .nav-btn {
    background: rgba(255,255,255,0.06);
    border: 1px solid var(--border);
    color: var(--text);
    padding: 12px 24px;
    border-radius: 999px;
    font-size: 14px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.25s ease;
  }
  .nav-btn.primary {
    background: var(--text);
    color: #09090b;
    border-color: var(--text);
  }
  .nav-btn:hover { transform: translateY(-2px); }
  .step-dots { display: flex; gap: 8px; }
  .dot {
    width: 28px;
    height: 3px;
    border-radius: 2px;
    background: rgba(255,255,255,0.15);
    cursor: pointer;
    transition: all 0.3s ease;
  }
  .dot.active { background: var(--accent); width: 44px; }
  @media (max-width: 600px) {
    .content-body { padding: 22px; border-radius: 18px; }
    header { padding: 16px; }
  }
</style>
</head>
<body>
  <div class="aura"></div>
  <header>
    <div class="liturgy-badge">
      <span class="liturgy-dot"></span>
      <span>__LITURGIJA__ · __DATUM_HR__</span>
    </div>
    <div class="controls">
      <button class="btn-pill" onclick="toggleFocus()" id="focusBtn">◉ Sabranost</button>
      <select onchange="if(this.value) window.location.href=this.value;" aria-label="Arhiva">
        __OPCIJE_IZBORNIKA__
      </select>
    </div>
  </header>

  <main>
    <div class="breath-guide" id="breathGuide">
      <div class="breath-ring"></div>
      <div class="breath-label" id="breathText">Udahni polako</div>
    </div>

    <section class="slide active">
      <div class="eyebrow">01 · Svetac dana</div>
      <h1>__SVETAC_NASLOV__</h1>
      <div class="subtitle">__SVETAC_PODNASLOV__</div>
      <div class="content-body">__SVETAC_TEKST__</div>
    </section>

    <section class="slide">
      <div class="eyebrow">02 · Molitva dana</div>
      <h1>Tišina srca</h1>
      <div class="subtitle">Udahni polako prije nego što izgovoriš riječi</div>
      <div class="content-body prayer-style">__MOLITVA_TEKST__</div>
    </section>

    <section class="slide">
      <div class="eyebrow">03 · Razmatranje</div>
      <h1>Riječ za današnji korak</h1>
      <div class="subtitle">Što ti Bog danas želi progovoriti kroz svakodnevicu</div>
      <div class="content-body">__RAZMATRANJE_TEKST__</div>
    </section>

    <section class="slide">
      <div class="eyebrow">04 · Krepost dana</div>
      <h1>__KREPOST_NAZIV__</h1>
      <div class="subtitle">Praktični izazov za današnji dan</div>
      <div class="content-body">__KREPOST_IZAZOV__</div>
    </section>

    <section class="slide">
      <div class="eyebrow">05 · Ispit savjesti</div>
      <h1>Pogled u nutrinu</h1>
      <div class="subtitle">Zastani na trenutak uz svako pitanje</div>
      <div class="content-body">
        <ul class="question-list">__ISPIT_HTML__</ul>
      </div>
    </section>

    <section class="slide">
      <div class="eyebrow">06 · Zahvala dana</div>
      <h1>Dar koji često ne primijetimo</h1>
      <div class="subtitle">Prepoznaj milost današnjeg trenutka</div>
      <div class="content-body">__ZAHVALA_TEKST__</div>
    </section>
  </main>

  <footer>
    <div class="nav-bar">
      <button class="nav-btn" onclick="changeSlide(-1)">← Natrag</button>
      <button class="nav-btn primary" onclick="changeSlide(1)" id="nextBtn">Dalje →</button>
    </div>
    <div class="step-dots" id="dots"></div>
  </footer>

  <script>
    const slides = document.querySelectorAll('.slide');
    const dotsContainer = document.getElementById('dots');
    const nextBtn = document.getElementById('nextBtn');
    const breathText = document.getElementById('breathText');
    let current = 0;
    let breathTimer = null;

    slides.forEach((_, idx) => {
      const d = document.createElement('div');
      d.className = 'dot' + (idx === 0 ? ' active' : '');
      d.onclick = () => goToSlide(idx);
      dotsContainer.appendChild(d);
    });

    function goToSlide(index) {
      slides[current].classList.remove('active');
      dotsContainer.children[current].classList.remove('active');
      current = (index + slides.length) % slides.length;
      slides[current].classList.add('active');
      dotsContainer.children[current].classList.add('active');
      nextBtn.textContent = current === slides.length - 1 ? 'Ispočetka ↺' : 'Dalje →';
    }

    function changeSlide(dir) { goToSlide(current + dir); }

    function startBreathCycle() {
      const faze = ['Udahni polako...', 'Zadrži tišinu...', 'Izdahni mirno...'];
      let korak = 0;
      breathText.textContent = faze[0];
      breathTimer = setInterval(() => {
        korak = (korak + 1) % faze.length;
        breathText.textContent = faze[korak];
      }, 4000);
    }

    function toggleFocus() {
      const active = document.body.classList.toggle('focus-active');
      const btn = document.getElementById('focusBtn');
      if (active) {
        btn.textContent = '✕ Izađi iz sabranosti';
        startBreathCycle();
      } else {
        btn.textContent = '◉ Sabranost';
        clearInterval(breathTimer);
      }
    }

    document.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowRight') changeSlide(1);
      if (e.key === 'ArrowLeft') changeSlide(-1);
      if (e.key.toLowerCase() === 'f') toggleFocus();
      if (e.key === 'Escape' && document.body.classList.contains('focus-active')) toggleFocus();
    });
  </script>
</body>
</html>"""

zamjene = {
    "__DATUM_STR__": datum_str,
    "__DATUM_HR__": datum_hr,
    "__ACCENT__": podaci.get("boja_hex", "#d97706"),
    "__LITURGIJA__": podaci["liturgijsko_vrijeme"],
    "__OPCIJE_IZBORNIKA__": opcije_izbornika,
    "__SVETAC_NASLOV__": podaci["svetac_naslov"],
    "__SVETAC_PODNASLOV__": podaci["svetac_podnaslov"],
    "__SVETAC_TEKST__": podaci["svetac_tekst"],
    "__MOLITVA_TEKST__": podaci["molitva_tekst"],
    "__RAZMATRANJE_TEKST__": podaci["razmatranje_tekst"],
    "__KREPOST_NAZIV__": podaci["krepost_naziv"],
    "__KREPOST_IZAZOV__": podaci["krepost_izazov"],
    "__ISPIT_HTML__": ispit_html,
    "__ZAHVALA_TEKST__": podaci["zahvala_tekst"],
}

gotov_html = html_template
for kljuc, vrijednost in zamjene.items():
    gotov_html = gotov_html.replace(kljuc, str(vrijednost))

with open("index.html", "w", encoding="utf-8") as f:
    f.write(gotov_html)

with open(f"arhiva/{datum_str}.html", "w", encoding="utf-8") as f:
    f.write(gotov_html)

print(f"Uspješno generiran Focus UX za {datum_hr}!")
