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

# Arhiviraj jučerašnji index.html ako postoji i ako je od drugog dana
if os.path.exists("index.html"):
    with open("index.html", "r", encoding="utf-8") as f:
        stari_sadrzaj = f.read()
    match = re.search(r'<meta name="datum" content="([^"]+)">', stari_sadrzaj)
    if match and match.group(1) != datum_str:
        shutil.copy("index.html", f"arhiva/{match.group(1)}.html")

# 2. Gemini API - generira strukturirani sadržaj i liturgijsku boju dana
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

prompt = f"""
Danas je datum: {datum_hr}.
Ti si vrhunski katolički duhovni pisac. Za datum {datum_hr} pripremi dnevni duhovni sadržaj na hrvatskom jeziku.
Vrati ISKLJUČIVO validan JSON objekt (bez markdown oznaka ```json) sa sljedećim ključevima:
{{
  "liturgijsko_vrijeme": "npr. Došašće / Korizma / Vrijeme kroz godinu / Svetkovina",
  "boja_hex": "hex boja prikladna za današnji liturgijski dan (npr. #7c3aed za došašće/korizmu, #d97706 za svetkovine, #059669 za vrijeme kroz godinu, #dc2626 za mučenike)",
  "svetac_naslov": "Ime sveca ili blagdana dana",
  "svetac_podnaslov": "Kratka odrednica (npr. Mučenik, I. stoljeće)",
  "svetac_tekst": "Inspirativni životopis i glavna poruka (120-160 riječi)",
  "molitva_tekst": "Duboka, osobna molitva dana (100-140 riječi)",
  "razmatranje_tekst": "Kontemplativno razmatranje za svakodnevni život (150-190 riječi)",
  "ispit_savjesti": [
    "Prvo konkretno pitanje za večernji ispit savjesti?",
    "Drugo konkretno pitanje?",
    "Treće konkretno pitanje?"
  ],
  "zahvala_tekst": "Kratak, snažan poticaj na čemu danas zahvaliti Bogu (60-90 riječi)",
  "krepost_naziv": "Naziv jedne kreposti (npr. Poniznost / Strpljivost / Sabranost)",
  "krepost_izazov": "Konkretan, mali praktični izazov kako tu krepost uvježbati baš danas (70-100 riječi)"
}}
"""

# Automatski ponovni pokušaj (retry) i prebacivanje na rezervni model u slučaju gužve (503)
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

# 3. Izrada izbornika arhive
arhivske_datoteke = sorted(glob.glob("arhiva/*.html"), reverse=True)
opcije_izbornika = f'<option value="/index.html" selected>Danas · {datum_hr}</option>\n'
for putanja in arhivske_datoteke:
    ime = os.path.basename(putanja)
    d = ime.replace(".html", "")
    if d != datum_str:
        opcije_izbornika += f'<option value="/arhiva/{ime}">{d}</option>\n'

ispit_html = "".join([f'<li class="question-item">{q}</li>' for q in podaci["ispit_savjesti"]])
accent = podaci.get("boja_hex", "#d97706")

# 4. Vrhunski Focus-Intensive animirani HTML predložak
html_template = f"""<!DOCTYPE html>
<html lang="hr">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="datum" content="{datum_str}">
<title>{podaci["svetac_naslov"]} · Dnevni Fokus</title>
<link rel="preconnect" href="[https://fonts.googleapis.com](https://fonts.googleapis.com)">
<link href="[https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,400&family=Plus+Jakarta+Sans:wght@300;400;500;600&display=swap](https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,500;0,600;1,400&family=Plus+Jakarta+Sans:wght@300;400;500;600&display=swap)" rel="stylesheet">
<style>
  :root {{
    --bg: #09090b;
    --surface: rgba(24, 24, 27, 0.55);
    --border: rgba(255, 255, 255, 0.08);
    --text: #f4f4
