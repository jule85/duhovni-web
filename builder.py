import os
import glob
import shutil
import datetime
import re
from google import genai

# 1. Postavke datuma (hrvatsko vrijeme)
danas = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=1)))
datum_str = danas.strftime("%Y-%m-%d")
datum_hr = danas.strftime("%d. %m. %Y.")

# 2. Kreiraj mapu za arhivu ako ne postoji
os.makedirs("arhiva", exist_ok=True)

# 3. Ako postoji stari index.html, spremi ga u arhivu pod njegovim datumom
if os.path.exists("index.html"):
    with open("index.html", "r", encoding="utf-8") as f:
        stari_sadrzaj = f.read()
    match = re.search(r'<meta name="datum" content="([^"]+)">', stari_sadrzaj)
    if match:
        stari_datum = match.group(1)
        if stari_datum != datum_str:
            shutil.copy("index.html", f"arhiva/{stari_datum}.html")

# 4. Povezivanje s besplatnim Gemini API-jem
client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])

prompt = f"""
Danas je datum: {datum_hr}.
Ti si vrhunski web dizajner i katolički duhovni pisac.
Izradi kompletnu, samostalnu, estetski predivnu i responzivnu HTML5 stranicu (sav CSS mora biti unutar <style> taga, bez vanjskih datoteka osim eventualno Google Fonts).

Sadržaj na hrvatskom jeziku mora obuhvatiti točno ovih 6 cjelina za današnji datum ({datum_hr}):
1. SVETAC DANA: Tko se slavi na datum {datum_hr} u Katoličkoj Crkvi, kratki inspirativni životopis i njegova glavna poruka.
2. MOLITVA DANA: Duboka, iskrena molitva povezana sa svecem ili liturgijskim vremenom dana.
3. RAZMATRANJE DANA: Kratko, duboko duhovno razmatranje za svakodnevni život (150-200 riječi).
4. ISPIT SAVJESTI DANA: 3 do 4 konkretna pitanja koja si osoba može postaviti navečer.
5. ZAHVALA DANA: Konkretan poticaj na čemu danas zahvaliti Bogu.
6. KREPOST DANA: Odaberi jednu konkretnu krepost (npr. strpljivost, poniznost, velikodušnost, blagost, razboritost...) i napiši jedan mali, praktični izazov kako tu krepost uvježbati baš danas.

DIZAJN I STIL:
- Prilagodi paletu boja i vizualni ugođaj liturgijskom vremenu ili karakteru današnjeg sveca (npr. ljubičasta za korizmu/došašće, crvena za mučenike, zlatna/bijela za svetkovine, smirena zelena/bež za vrijeme kroz godinu).
- Svaki dan napravi malo drugačiji, svjež i moderan raspored kartica ili tipografiju, ali zadrži vrhunsku čitljivost na mobitelu i računalu.
- U <head> obavezno stavi točno ovu oznaku: <meta name="datum" content="{datum_str}">
- Na vrh stranice ostavi dovoljno prostora da plutajući gumb za arhivu u gornjem desnom kutu ne prekriva naslov.

Vrati ISKLJUČIVO čisti HTML kod (od <!DOCTYPE html> do </html>), bez ikakvog dodatnog teksta ili markdown oznaka.
"""

response = client.models.generate_content(
    model="gemini-3.8-flash",
    contents=prompt,
)

novi_html = response.text.strip()
novi_html = re.sub(r'^```html\s*', '', novi_html)
novi_html = re.sub(r'\s*```$', '', novi_html)

# 5. Izrada izbornika (Menu) za sve spremljene datume u arhivi
arhivske_datoteke = sorted(glob.glob("arhiva/*.html"), reverse=True)
opcije_izbornika = f'<option value="/index.html" selected>Danas ({datum_hr})</option>\n'

for putanja in arhivske_datoteke:
    ime_datoteke = os.path.basename(putanja)
    d_str = ime_datoteke.replace(".html", "")
    if d_str != datum_str:
        opcije_izbornika += f'<option value="/arhiva/{ime_datoteke}">{d_str}</option>\n'

izbornik_html = f"""
<div style="position: fixed; top: 16px; right: 16px; z-index: 9999; background: rgba(255,255,255,0.94); backdrop-filter: blur(8px); padding: 8px 14px; border-radius: 30px; box-shadow: 0 4px 15px rgba(0,0,0,0.15); border: 1px solid rgba(0,0,0,0.1); font-family: sans-serif; font-size: 14px; display: flex; align-items: center; gap: 8px;">
  <span>📅</span>
  <select onchange="if(this.value) window.location.href=this.value;" style="border: none; background: transparent; font-weight: 600; color: #222; cursor: pointer; outline: none;">
    {opcije_izbornika}
  </select>
</div>
"""

novi_html = re.sub(r'(<body[^>]*>)', r'\1\n' + izbornik_html, novi_html, count=1, flags=re.IGNORECASE)

# 6. Spremi kao novi index.html i u arhivu
with open("index.html", "w", encoding="utf-8") as f:
    f.write(novi_html)

with open(f"arhiva/{datum_str}.html", "w", encoding="utf-8") as f:
    f.write(novi_html)

print(f"Uspješno generirana stranica za {datum_hr}!")
