import argparse, os, sys, csv, io
from pathlib import Path
from urllib.parse import urlparse
import requests
from dotenv import load_dotenv
from markitdown import MarkItDown
from openai import OpenAI

# Ladataan.env muuttujan, api-vaimet jne.
load_dotenv()
DEFAULT_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini") # Oletusmalli 
API = os.getenv("OPENAI_API_KEY") # OpenAI API-avain, hakee .env tiedostosta
md = MarkItDown() # MarkItDown, puretaan HTML/pdf/docx/xlsx/pptx jne. markdowniksi

#onko jo annettu URL?
def is_url(s: str) -> bool:
    u = urlparse(s)
    return u.scheme in ("http", "https") and bool(u.netloc)
#hae URL ja pura sisältö
def fetch_url(url: str) -> str:
    headers = {"User-Agent": "llm-cli/1.0 (+https://example.local)"}
    try:
        r = requests.get(url, timeout=20, headers=headers)
        r.raise_for_status()
        html = r.text
    except requests.RequestException as e:
        raise RuntimeError(f"URL-virhe {url}: {e}")

    # yrita siisti readability + html2text
    try:
        from readability import Document
        import html2text
        doc = Document(html)
        summary_html = doc.summary()
        txt = html2text.html2text(summary_html).strip()
        if txt and len(txt.split()) > 30:
            return f"[Lähde: {url}]\n\n" + txt
    except Exception:
        pass

    # 2) BeautifulSoup jos 1. ei toiminut
    try:
        from bs4 import BeautifulSoup
        soup = BeautifulSoup(html, "lxml")
        candidate = None
        for tagname in ("article", "main"):
            node = soup.find(tagname)
            if node:
                text = node.get_text(separator="\n", strip=True)
                if len(text.split()) > 50:
                    candidate = text
                    break
        if not candidate:
            paragraphs = soup.find_all("p")
            if paragraphs:
                parents = {}
                for p in paragraphs:
                    parent = p.find_parent()
                    if parent is None:
                        continue
                    parents.setdefault(parent, 0)
                    parents[parent] += len(p.get_text(" ", strip=True))
                best_parent = max(parents.items(), key=lambda kv: kv[1])[0]
                candidate = best_parent.get_text(separator="\n", strip=True)
        if candidate and len(candidate.split()) > 30:
            import re
            candidate = re.sub(r"\n{3,}", "\n\n", candidate)
            return f"[Lähde: {url}]\n\n" + candidate
    except Exception:
        pass

    # 3) Jos mikaan ei toiminut, palauta raakaa HTML:ää (rajoita 20 000 merkkiin)
    try:
        from bs4 import BeautifulSoup
        text_only = ' '.join(BeautifulSoup(html, "lxml").stripped_strings)
        return f"[Lähde: {url}]\n\n" + text_only[:20000]
    except Exception:
        return f"[Lähde: {url}]\n\n" + html[:20000]

def read_text_file(p: Path) -> str:
    return f"[Lähde: {p.name}]\n\n" + p.read_text(encoding="utf-8", errors="ignore")

def read_csv_markdown(p: Path, max_rows: int = 200) -> str:
    with p.open("r", encoding="utf-8", errors="ignore", newline="") as f:
        reader = csv.reader(f)
        rows = []
        for i, row in enumerate(reader):
            rows.append(row)
            if i >= max_rows:
                break
    if not rows:
        return f"[Lähde: {p.name}]\n\n(ei rivejä)"
    out = io.StringIO()
    header = rows[0]
    print(f"[Lähde: {p.name}]\n", file=out)
    print("| " + " | ".join(header) + " |", file=out)
    print("| " + " | ".join(["---"] * len(header)) + " |", file=out)
    for row in rows[1:]:
        print("| " + " | ".join(row) + " |", file=out)
    if len(rows) > max_rows:
        print(f"\n(Huom. näytetään vain {max_rows} riviä)", file=out)
    return out.getvalue()

#lue docx tiedosto
def read_docx_file(p: Path) -> str:
    try:
        from docx import Document
        doc = Document(str(p))
        txt = "\n".join([para.text for para in doc.paragraphs if para.text.strip()])
        return f"[Lähde: {p.name}]\n\n" + txt
    except Exception as e:
        return f"[Lähde: {p.name}] (DOCX-luku epäonnistui: {e})\n"
    
#lue pdf tiedosto
def read_pdf_file(p: Path, max_pages: int = 10) -> str:
    try:
        import pdfplumber
        txt = []
        with pdfplumber.open(str(p)) as pdf:
            for i, page in enumerate(pdf.pages):
                if i >= max_pages:
                    txt.append(f"\n(Huom. vain {max_pages} ensimmäistä sivua näytetään)")
                    break
                txt.append(page.extract_text() or "")
        return f"[Lähde: {p.name}]\n\n" + "\n".join(txt)
    except Exception as e:
        return f"[Lähde: {p.name}] (PDF-luku epäonnistui: {e})\n"
    
#muunna markitdownilla muut tiedostot
def convert_with_markitdown(p: Path) -> str:
    try:
        return f"[Lähde: {p.name}]\n\n" + md.convert(str(p)).text
    except Exception as e:
        try:
            return read_text_file(p)
        except Exception:
            raise RuntimeError(f"MarkItDown-virhe {p}: {e}")
#lue mikä tahansa lähde: URL, txt, csv, docx, pdf, muut
def read_any(src: str) -> str:
    if is_url(src):
        return fetch_url(src)
    p = Path(src)
    if not p.exists():
        raise FileNotFoundError(f"Tiedostoa ei löydy: {src}")
    ext = p.suffix.lower()
    if ext in (".txt", ".md", ".markdown"):
        return read_text_file(p)
    if ext == ".csv":
        return read_csv_markdown(p)
    if ext == ".docx":
        return read_docx_file(p)
    if ext == ".pdf":
        return read_pdf_file(p)
    
    # Muut tuetaan MarkItDownilla: .pptx, .xlsx, .html, jne.
    return convert_with_markitdown(p)

# Pääohjelma, jossa komentorivin argparser ja ohjelman logiikka
def main():
    ap = argparse.ArgumentParser(description="Lyhyt CLI joka syöttää lähteitä LLM:lle")
    ap.add_argument("sources", nargs="+", help="Tiedostopolku tai URL, yksi tai useampi")
    ap.add_argument("-q", "--query", help="Kysely LLM:lle. Oletus on tiivistelmä.")
    ap.add_argument("-f", "--file", help="Kirjoita tulos tähän tiedostoon")
    ap.add_argument("--dry-run", action="store_true", help="Älä kutsu LLM:ää. Tulosta vain koottu teksti.")
    ap.add_argument("-m", "--model", default=DEFAULT_MODEL, help=f"LLM-malli. Oletus {DEFAULT_MODEL}.")
    ap.add_argument("--examples", action="store_true", help="Näytä tiiviit esimerkit ja poistu")
    args = ap.parse_args()

    # --examples tulostaa vain esimerkit ja lopettaa
    if args.examples:
        print("""
Usage examples:

# Help
python llm_cli.py -h

# Summarize (default)
python llm_cli.py artikkeli.txt

# From URL
python llm_cli.py "https://example.com"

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
        """)
        sys.exit(0)

  # Luetaan kaikki syötteet (tiedostot/urlit) tekstiksi
    try:
        parts = [read_any(s) for s in args.sources]
    except Exception as e:
        print(f"Virhe lähteitä luettaessa: {e}", file=sys.stderr)
        sys.exit(2)

    corpus = "\n\n".join(parts)

    # --dry-run: tulosta pelkkä teksti, ei kutsua LLM:lle
    if args.dry_run:
        if args.file:
            Path(args.file).write_text(corpus, encoding="utf-8")
            print(f"OK dry-run: {args.file}")
        else:
            print(corpus)
        sys.exit(0)
   # Jos API puuttuu, ei voi käyttää LLM:ää
    if not API:
        print("Aseta OPENAI_API_KEY .env tiedostoon tai käytä --dry-run", file=sys.stderr)
        sys.exit(1)

    # Jos kysymystä ei anneta, oletuksena "Tiivistä lyhyesti tärkeimmät kohdat suomeksi."
    query = args.query or "Tiivistä lyhyesti tärkeimmät kohdat suomeksi."
    messages = [
        {"role": "system", "content": "Vastaa vain annettujen lähteiden perusteella."},
        {"role": "user", "content": f"{corpus}\n\nKysymys:\n{query}"}
    ]
    # Kutsu OpenAI:n LLM:ää (esim. GPT-4o-mini) ja pyydä vastaus
    try:
        client = OpenAI()
        resp = client.chat.completions.create(
            model=args.model,
            messages=messages,
            temperature=0.2,
        )
        text = resp.choices[0].message.content
    except Exception as e:
        print(f"LLM-kutsu epäonnistui: {e}", file=sys.stderr)
        sys.exit(1)
    # Tulosta vastaus ruudulle tai tiedostoon
    if args.file:
        Path(args.file).write_text(text, encoding="utf-8")
        print(f"OK: {args.file}")
    else:
        print(text)

if __name__ == "__main__":
    main()
