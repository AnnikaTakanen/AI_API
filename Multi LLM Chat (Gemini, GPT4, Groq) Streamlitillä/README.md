Multi LLM Chat (Gemini, GPT4, Groq) Streamlitillä

Moderni Streamlit web käyttöliittymä, jossa käyttäjä voi valita LLM tarjoajan ja mallin. Tukee useita tarjoajia: Google Gemini, OpenAI GPT4 ja Groq.

1. Avaimet (API keys)

Tämä sovellus ei käytä .env tiedostoa, vaan hakee API avaimet Streamlitin Secretsistä.

Paikallinen testi: Lisää avaimet tiedostoon .streamlit/secrets.toml (älä commitoi)
Streamlit Cloud: Lisää avaimet Streamlit Cloud palvelun Secrets kohtaan

Sisältö esimerkki:

OPENAI_API_KEY = "sk..."
GROQ_API_KEY = "groq..."
GOOGLE_API_KEY = "AIza..."

2. Asennus

python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt

3. Käynnistä sovellus

streamlit run app.py

Käynnistysohje ei vaadi .env eikä python-dotenv komentoa

Avaa selain osoitteeseen jonka Streamlit näyttää, yleensä http://localhost:8501

4.  Käyttö

Valitse ylhäältä haluamasi malli (esim. gpt-4o, llama-3.1-8b-instant, gemini-2.5-flash).

Kirjoita kysymys tekstikenttään.

Paina Ask AI — vastaus ilmestyy chat-historiaan ja sisältää mallin/provider-tiedon.

Paina Tyhjennä chat aloittaaksesi puhtaalta pöydältä.

5.  Testilista

Valitse gpt-4o, lähetä kysymys → saat vastauksen.

Vaihda mallia (Groq/Gemini) → vastaus muuttuu.

Poista/virheellisellä API-avaimella → sovellus näyttää virheilmoituksen eikä kaadu.

Tyhjennä chat → historia ja tekstikenttä nollautuvat.
