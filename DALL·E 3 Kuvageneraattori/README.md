DALL·E 3 Kuvageneraattori

Tämä on Streamlit-sovellus, joka hyödyntää OpenAI:n DALL·E 3 -rajapintaa kuvien luomiseen tekstikehotteiden perusteella. Projekti on toteutettu osana kurssin tehtävänantoa.

Toiminnallisuudet

Tekstipohjainen kuvanluonti: Luo kuvia yksityiskohtaisten kuvausten perusteella.
Negatiivinen prompt: Määrittele elementtejä, joita et halua kuvaan.
Asetukset: Valitse kuvasuhde (neliö, pysty, vaaka) ja kuvanlaatu (standard/hd).
Lataustoiminto: Lataa generoitu kuva suoraan omalle koneellesi PNG-muodossa.
Moderni käyttöliittymä: Selkeä ja helppokäyttöinen käyttöliittymä, joka on rakennettu Streamlitillä.

Asennus ja käyttöönotto

    Kloonaa repositorio:
    git clone <repositorion-url>
    cd gaia_assignment13

    Luo ja aktivoi virtuaaliympäristö:
    python3 -m venv venv
    source venv/bin/activate

    Asenna vaaditut kirjastot:
    pip install -r requirements.txt
    (Huom: Sinun täytyy luoda requirements.txt-tiedosto komennolla pip freeze > requirements.txt)

    Määrittele API-avain:
    Luo projektiin .env-tiedosto.
    Lisää tiedostoon avaimesi muodossa: OPENAI_API_KEY="sk-..."

Käyttö

Käynnistä Streamlit-sovellus komennolla:
streamlit run app.py

Sovelluksen pitäisi aueta automaattisesti selaimeesi.
