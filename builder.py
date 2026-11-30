import os
import glob
import json
import shutil
import datetime
import re
import time
from zoneinfo import ZoneInfo
from google import genai

# 1. Postavke datuma (automatsko hrvatsko ljetno/zimsko vrijeme)
danas = datetime.datetime.now(ZoneInfo("Europe/Zagreb"))
datum_str = danas.strftime("%Y-%m-%d")
datum_hr = danas.strftime("%d. %m. %Y.")

os.makedirs("arhiva", exist_ok=True)

# Provjera je li današnja stranica već objavljena (preskače samo kod automatskog crona)
rucno_pokretanje = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"

if os.path.exists("index.html"):
    with open("index.html", "r", encoding="utf-8") as f:
        stari_sadrzaj = f.read()
    match = re.search(r'<meta name="datum" content="([^"]+)">', stari_sadrzaj)
    if match:
        if match.group(1) == datum_str:
            if not rucno_pokretanje:
                print(f"Stranica za {datum_hr} već postoji. Preskačem ponovno generiranje.")
                exit(0)
        else:
            arhiva_putanja = f"arhiva/{match.group(1)}.html"
            if not os.path.exists(arhiva_putanja):
                shutil.copy("index.html", arhiva_putanja)

# 2. Gemini API - glavni model + dinamičko otkrivanje rezervnih flash modela
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

modeli = [
    "gemini-3.8-flash",
    "gemini-4-hydrogen",
    "gemini-3.7-flash",
    "gemini-3.6-flash",
    "gemini-4-carbon",
    "gemini-2.5-flash",
]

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

response = None
for pokusaj, naziv_modela in enumerate(modeli[:6], start=1):
    try:
        print(f"Pokušaj {pokusaj}: spajanje na {naziv_modela}...")
        response = client.models.generate_content(
            model=naziv_modela,
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        break
    except Exception as e:
        print(f"Model {naziv_modela} trenutno nedostupan ({e}), čekam 20 sekundi...")
        if pokusaj == min(len(modeli), 6):
            raise
        time.sleep(20)

sirovi_json = response.text.strip()
sirovi_json = re.sub(r'^```json\s*', '', sirovi_json)
sirovi_json = re.sub(r'\s*```$', '', sirovi_json)
podaci = json.loads(sirovi_json)

ispit_html = "".join([f'<li class="question-item">{q}</li>' for q in podaci["ispit_savjesti"]])
accent = podaci.get("boja_hex", "#d97706")

# 3. Mobile-First Focus-Intensive HTML predložak
html_template = """<!DOCTYPE html>
<html lang="hr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="datum" content="__DATUM_STR__">
<title>__SVETAC_NASLOV__ · Dnevni duhovni kutak</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,400&family=Plus+Jakarta+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
<style>
  :root {
    --bg: #09090b;
    --surface: rgba(24, 24, 27, 0.58);
    --border: rgba(255, 255, 255, 0.08);
    --text: #f4f4f5;
    --muted: #a1a1aa;
    --accent: __ACCENT__;
  }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  html { scroll-behavior: smooth; }
  body {
    background: var(--bg);
    color: var(--text);
    font-family: 'Plus Jakarta Sans', sans-serif;
    min-height: 100vh;
    overflow-x: hidden;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    transition: background 0.6s ease;
  }

  .aura {
    position: fixed;
    top: 50%;
    left: 50%;
    width: 70vw;
    height: 70vw;
    max-width: 750px;
    max-height: 750px;
    transform: translate(-50%, -50%);
    background: radial-gradient(circle, var(--accent) 0%, transparent 70%);
    opacity: 0.16;
    filter: blur(80px);
    pointer-events: none;
    z-index: 0;
    animation: breathe 9s ease-in-out infinite;
    transition: opacity 0.6s ease;
  }
  @keyframes breathe {
    0%, 100% { transform: translate(-50%, -50%) scale(0.92); opacity: 0.14; }
    50% { transform: translate(-50%, -50%) scale(1.12); opacity: 0.24; }
  }

  /* FIKSNA TRAKA SABRANOSTI (uvijek vidljiva na vrhu dok skrolaš) */
  .focus-bar {
    display: none;
    position: fixed;
    top: 0;
    left: 0;
    right: 0;
    z-index: 100;
    background: rgba(6, 6, 8, 0.85);
    backdrop-filter: blur(14px);
    -webkit-backdrop-filter: blur(14px);
    border-bottom: 1px solid rgba(255, 255, 255, 0.08);
    padding: 12px 18px;
    align-items: center;
    justify-content: flex-start;
    gap: 16px;
  }
  .breath-inline {
    display: flex;
    align-items: center;
    gap: 12px;
  }
  .breath-ring {
    width: 24px;
    height: 24px;
    border-radius: 50%;
    border: 1.5px solid var(--accent);
    box-shadow: 0 0 14px var(--accent);
    animation: breathCycle 12s ease-in-out infinite;
    flex-shrink: 0;
  }
  .breath-label {
    font-size: 12px;
    letter-spacing: 0.14em;
    text-transform: uppercase;
    color: var(--text);
    opacity: 0.85;
  }
  @keyframes breathCycle {
    0%, 100% { transform: scale(0.68); opacity: 0.45; }
    33% { transform: scale(1.22); opacity: 1; }
    66% { transform: scale(1.22); opacity: 0.9; }
  }

  header {
    position: relative;
    z-index: 10;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 12px;
    padding: 16px 20px;
    transition: opacity 0.4s ease;
  }
  .liturgy-badge {
    font-size: 11px;
    letter-spacing: 0.13em;
    text-transform: uppercase;
    color: var(--muted);
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .liturgy-dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--accent);
    box-shadow: 0 0 12px var(--accent);
    flex-shrink: 0;
  }
  .controls {
    display: flex;
    gap: 8px;
    align-items: center;
    flex-wrap: wrap;
  }
  .btn-pill {
    background: var(--surface);
    backdrop-filter: blur(12px);
    border: 1px solid var(--border);
    color: var(--text);
    padding: 8px 14px;
    border-radius: 999px;
    font-size: 13px;
    text-decoration: none;
    cursor: pointer;
    transition: all 0.25s ease;
    display: inline-flex;
    align-items: center;
    gap: 6px;
  }
  .btn-pill:hover {
    border-color: rgba(255,255,255,0.28);
    background: rgba(39, 39, 42, 0.85);
  }
  .btn-exit {
    border-color: var(--accent);
    background: rgba(255,255,255,0.06);
  }

  /* STANJE DUBOKE SABRANOSTI */
  body.focus-active {
    background: #040405;
  }
  body.focus-active .aura {
    opacity: 0.26;
    animation-duration: 12s;
  }
  body.focus-active header,
  body.focus-active footer {
    display: none;
  }
  body.focus-active .focus-bar {
    display: flex;
  }
  body.focus-active main {
    padding-top: 84px;
    padding-bottom: 48px;
    max-width: 760px;
  }
  body.focus-active .content-body {
    background: transparent;
    border-color: transparent;
    box-shadow: none;
    backdrop-filter: none;
    padding: 8px 0;
    font-size: clamp(1.18rem, 4.2vw, 1.42rem);
    line-height: 1.95;
  }
  body.focus-active .question-item {
    border-left: 2px solid var(--accent);
    padding-left: 16px;
  }

  main {
    position: relative;
    z-index: 5;
    max-width: 720px;
    width: 100%;
    margin: 0 auto;
    padding: 12px 18px 24px;
    flex: 1;
    display: flex;
    flex-direction: column;
    justify-content: center;
  }
  .slide {
    display: none;
    width: 100%;
    animation: revealText 0.65s cubic-bezier(0.16, 1, 0.3, 1) forwards;
  }
  .slide.active { display: block; }
  @keyframes revealText {
    0% { opacity: 0; transform: translateY(14px); filter: blur(6px); }
    100% { opacity: 1; transform: translateY(0); filter: blur(0); }
  }
  .eyebrow {
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.18em;
    color: var(--accent);
    margin-bottom: 10px;
    font-weight: 600;
  }
  h1 {
    font-family: 'Cormorant Garamond', serif;
    font-size: clamp(2rem, 7vw, 3.2rem);
    font-weight: 600;
    line-height: 1.12;
    margin-bottom: 8px;
  }
  .subtitle {
    color: var(--muted);
    font-size: 15px;
    margin-bottom: 22px;
    font-style: italic;
  }
  .content-body {
    font-size: 1.1rem;
    line-height: 1.8;
    color: #e4e4e7;
    font-weight: 300;
    background: var(--surface);
    backdrop-filter: blur(16px);
    border: 1px solid var(--border);
    padding: 24px 20px;
    border-radius: 20px;
    box-shadow: 0 20px 50px rgba(0,0,0,0.45);
    transition: all 0.4s ease;
  }
  .question-list {
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 18px;
  }
  .question-item {
    padding-left: 16px;
    border-left: 2px solid var(--accent);
    font-size: 1.08rem;
    line-height: 1.65;
  }

  footer {
    position: relative;
    z-index: 10;
    padding: 18px 18px 28px;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 16px;
  }
  .nav-bar {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 12px;
    width: 100%;
    max-width: 420px;
  }
  .nav-btn {
    flex: 1;
    background: rgba(255,255,255,0.07);
    border: 1px solid var(--border);
    color: var(--text);
    padding: 14px 20px;
    border-radius: 999px;
    font-size: 15px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.2s ease;
  }
  .nav-btn.primary {
    background: var(--text);
    color: #09090b;
    border-color: var(--text);
  }
  .nav-btn:active { transform: scale(0.97); }
  .step-dots { display: flex; gap: 8px; }
  .dot {
    width: 26px;
    height: 4px;
    border-radius: 2px;
    background: rgba(255,255,255,0.16);
    cursor: pointer;
    transition: all 0.3s ease;
  }
  .dot.active { background: var(--accent); width: 42px; }
  .ai-disclaimer {
    margin-top: 8px;
    max-width: 560px;
    text-align: center;
    font-size: 11.5px;
    line-height: 1.55;
    color: var(--muted);
    opacity: 0.65;
    font-weight: 300;
  }
  @media (min-width: 768px) {
    header { padding: 22px 32px; }
    .content-body { padding: 34px; font-size: 1.18rem; border-radius: 24px; }
    .focus-bar { padding: 14px 32px; }
  }
</style>
</head>
<body>
  <div class="aura"></div>

  <!-- FIKSNA TRAKA ZA SABRANOST -->
  <div class="focus-bar" id="focusBar">
    <button class="btn-pill btn-exit" onclick="toggleFocus()">✕ Izađi iz sabranosti</button>
    <div class="breath-inline">
      <div class="breath-ring"></div>
      <div class="breath-label" id="breathText">Udahni polako...</div>
    </div>
  </div>

  <header>
    <div class="liturgy-badge">
      <span class="liturgy-dot"></span>
      <span>__LITURGIJA__ · __DATUM_HR__</span>
    </div>
    <div class="controls">
      <button class="btn-pill" onclick="toggleFocus()" id="focusBtn">◉ Sabranost</button>
      <a class="btn-pill" href="/index.html">Danas</a>
      <a class="btn-pill" href="/arhiva.html">Arhiva</a>
    </div>
  </header>

  <main>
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
      <div class="content-body">__MOLITVA_TEKST__</div>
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
    <p class="ai-disclaimer">
      Autonomno AI generirani duhovni kutak • Sadržaj stvara umjetna inteligencija u svrhu inspiracije. AI može napraviti pogrešku; informacije nisu zamjena za osobni duhovni savjet.
    </p>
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
      window.scrollTo({ top: 0, behavior: 'smooth' });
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
      if (active) {
        startBreathCycle();
        window.scrollTo({ top: 0, behavior: 'smooth' });
      } else {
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
    "__ACCENT__": accent,
    "__LITURGIJA__": podaci["liturgijsko_vrijeme"],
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

index_html = gotov_html.replace(
    f"<title>{podaci['svetac_naslov']} · Dnevni duhovni kutak</title>",
    "<title>Dnevni duhovni kutak</title>"
)

with open("index.html", "w", encoding="utf-8") as f:
    f.write(index_html)

with open(f"arhiva/{datum_str}.html", "w", encoding="utf-8") as f:
    f.write(gotov_html)

# 4. Automatska izrada zasebne stranice arhiva.html
arhivske_datoteke = sorted(glob.glob("arhiva/*.html"), reverse=True)
kartice_arhive = ""

for putanja in arhivske_datoteke:
    ime_dat = os.path.basename(putanja)
    d_str = ime_dat.replace(".html", "")
    try:
        d_obj = datetime.datetime.strptime(d_str, "%Y-%m-%d")
        d_prikaz = d_obj.strftime("%d. %m. %Y.")
    except ValueError:
        d_prikaz = d_str

    naslov = "Dnevno razmatranje"
    try:
        with open(putanja, "r", encoding="utf-8") as f:
            sadrzaj = f.read()
        t_match = re.search(r"<title>(.*?) · Dnevni duhovni kutak</title>", sadrzaj)
        if t_match:
            naslov = t_match.group(1)
    except Exception:
        pass

    oznaka_danas = ' <span class="badge-today">Danas</span>' if d_str == datum_str else ""
    link = "/index.html" if d_str == datum_str else f"/arhiva/{ime_dat}"
    kartice_arhive += f"""
    <a class="archive-card" href="{link}">
      <div class="archive-date">{d_prikaz}{oznaka_danas}</div>
      <div class="archive-title">{naslov}</div>
    </a>"""

arhiva_html = f"""<!DOCTYPE html>
<html lang="hr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Dnevni duhovni kutak</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600&family=Plus+Jakarta+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
<style>
  :root {{
    --bg: #09090b;
    --surface: rgba(24, 24, 27, 0.65);
    --border: rgba(255, 255, 255, 0.08);
    --text: #f4f4f5;
    --muted: #a1a1aa;
    --accent: {accent};
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: var(--bg);
    color: var(--text);
    font-family: 'Plus Jakarta Sans', sans-serif;
    min-height: 100vh;
    padding: 20px 18px 48px;
  }}
  .wrap {{ max-width: 720px; margin: 0 auto; }}
  header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 32px;
  }}
  h1 {{
    font-family: 'Cormorant Garamond', serif;
    font-size: clamp(2rem, 6vw, 2.8rem);
    font-weight: 600;
  }}
  .btn-pill {{
    background: var(--surface);
    border: 1px solid var(--border);
    color: var(--text);
    padding: 10px 18px;
    border-radius: 999px;
    font-size: 14px;
    text-decoration: none;
  }}
  .grid {{
    display: grid;
    grid-template-columns: 1fr;
    gap: 12px;
  }}
  .archive-card {{
    display: block;
    text-decoration: none;
    color: var(--text);
    background: var(--surface);
    border: 1px solid var(--border);
    padding: 18px 20px;
    border-radius: 16px;
    transition: border-color 0.2s ease, transform 0.2s ease;
  }}
  .archive-card:hover {{
    border-color: var(--accent);
    transform: translateY(-2px);
  }}
  .archive-date {{
    font-size: 12px;
    letter-spacing: 0.12em;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 6px;
    display: flex;
    align-items: center;
    gap: 8px;
  }}
  .badge-today {{
    background: var(--accent);
    color: #09090b;
    padding: 2px 8px;
    border-radius: 999px;
    font-weight: 600;
    font-size: 10px;
  }}
  .archive-title {{
    font-family: 'Cormorant Garamond', serif;
    font-size: 1.45rem;
    font-weight: 600;
  }}
  .ai-disclaimer {{
    margin: 40px auto 0;
    max-width: 560px;
    text-align: center;
    font-size: 11.5px;
    line-height: 1.55;
    color: var(--muted);
    opacity: 0.65;
    font-weight: 300;
  }}
</style>
</head>
<body>
  <div class="wrap">
    <header>
      <h1>Arhiva dana</h1>
      <a class="btn-pill" href="/index.html">← Danas</a>
    </header>
    <div class="grid">
      {kartice_arhive}
    </div>
    <footer class="ai-disclaimer">
      Autonomno AI generirani duhovni kutak • Sadržaj stvara umjetna inteligencija u svrhu inspiracije. AI može napraviti pogrešku; informacije nisu zamjena za osobni duhovni savjet.
    </footer>
  </div>
</body>
</html>"""

with open("arhiva.html", "w", encoding="utf-8") as f:
    f.write(arhiva_html)

print(f"Uspješno generiran Focus UX i arhiva.html za {datum_hr}!")
