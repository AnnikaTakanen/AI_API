LLM CLI Utility
===============

Tämä komentoriviohjelma tekee tiivistelmän (tai muun vastauksen) syötteistä, jotka voivat olla
- tekstitiedosto (.txt)
- csv-tiedosto (.csv)
- docx-tiedosto (.docx)
- pdf-tiedosto (.pdf)
- verkkosivu (URL, esim. https://yle.fi/...)

Syötteitä voi antaa useita kerralla. Tulos näytetään oletuksena ruudulle, mutta sen voi ohjata tiedostoon.

Asennusohjeet:
--------------

1. Siirry projektikansioon (esim. cd ~/Gaia_assignment4)
2. Luo virtuaaliympäristö ja aktivoi se:
    ```
    python3 -m venv .venv
    source .venv/bin/activate
    ```
3. Asenna tarvittavat kirjastot:
    ```
    pip install -r requirements.txt
    ```
4. Luo projektikansioon `.env`-tiedosto, jossa on rivit:
    ```
    OPENAI_API_KEY=sk-... (oma avain tähän ilman lainausmerkkejä)
    LLM_MODEL=gpt-4o-mini
    ```
   (Voit käyttää myös muita malleja, esim. gpt-3.5-turbo.)


Käyttöesimerkkejä:
------------------

# Help
python llm_cli.py -h

# Summarize (default)
python llm_cli.py artikkeli.txt

# From URL
python llm_cli.py "https://yle.fi/a/74-20182293"

# CSV
python llm_cli.py data.csv

# DOCX / PDF
python llm_cli.py ohje.docx raportti.pdf

# Custom query
python llm_cli.py artikkeli.txt -q "Listaa 3 tärkeintä kohtaa"

# Save output to file
python llm_cli.py artikkeli.txt -f vastaus.txt

# Dry-run (muunnos ilman API-kutsua)
python llm_cli.py artikkeli.txt --dry-run


Poistu virtuaaliympäristöstä:
-----------------------------

Kirjoita komentoriville:

deactivate

ja venv sulkeutuu.
