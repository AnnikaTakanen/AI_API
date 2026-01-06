# streamlit run app.py
# OpenAI gpt-image-1: prompt + negatiivinen prompt (prompt engineering)
import os
import base64
from datetime import datetime
import streamlit as st
from openai import OpenAI
from dotenv import load_dotenv

# Asetukset
st.set_page_config(page_title="DALL·E 3 Kuvageneraattori", page_icon="🎨", layout="centered")
load_dotenv()

try:
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
except Exception:
    st.error("Error: OPENAI_API_KEY puuttuu. Lisää .env tiedostoon OPENAI_API_KEY=sk-...")
    st.stop()

# Tyylit, pidetty ennallaan
st.markdown("""
<style>
/* ... CSS-tyylisi pysyvät samoina ... */
:root {
    --background-color: #FFFFFF;
    --primary-text-color: #2D3748;
    --secondary-text-color: #2D3748;
    --accent-color: #805AD5;
    --accent-color-hover: #6B46C1;
    --secondary-accent-color: #ED8936;
}
.stApp { background-color: var(--background-color); }
h1 { color: var(--primary-text-color); text-align: center; }
p { color: var(--secondary-text-color); text-align: center; font-size: 18px; }
.stButton > button {
    background-color: var(--accent-color);
    color: white;
    border: none;
    padding: 12px 24px;
    border-radius: 8px;
    font-weight: bold;
    border: 2px solid var(--accent-color);
}
.stButton > button:hover {
    background-color: var(--accent-color-hover);
    color: white;
    border: 2px solid var(--accent-color-hover);
}
.stButton:nth-child(2) > button {
    background-color: white;
    color: var(--accent-color);
}
.stButton:nth-child(2) > button:hover {
    background-color: #F7FAFC;
    color: var(--accent-color-hover);
}
/* Kohdistetaan sääntö erikseen latausnappiin */
[data-testid="stDownloadButton"] > button {
    background-color: var(--accent-color);
    color: white;
    border: 2px solid var(--accent-color);
}

[data-testid="stDownloadButton"] > button:hover {
    background-color: var(--accent-color-hover);
    color: white;
    border: 2px solid var(--accent-color-hover);
</style>
""", unsafe_allow_html=True)

# Otsikko
st.title("DALL·E 3 Kuvageneraattori")
st.write("Toteuta ideasi kuviksi.")

# Session state
if "image_bytes" not in st.session_state:
    st.session_state.image_bytes = None
if "filename" not in st.session_state:
    st.session_state.filename = None


# Kontti syötteille
with st.container(border=True):
    st.header("1. Määrittele kuva 📝")
    prompt = st.text_area(
        "Syötä kuvaus (prompt):",
        placeholder="Esim. Hopeinen sormus, ammattimainen tuotekuva, studiovalot",
        height=100,
        key="prompt_input"
    )
    negative_prompt = st.text_area(
        "Mitä kuvassa EI SAA olla (negative prompt):",
        placeholder="Esim. Tekstiä, heijastuksia, ihmisen käsiä",
        height=100,
        key="negative_prompt_input"
    )

# Kontti asetuksille
with st.container(border=True):
    st.header("2. Valitse asetukset ⚙️")
    
    col1, col2 = st.columns(2)
    with col1:
        ratio_label = st.selectbox(
            "Kuvasuhde",
            ["Neliö 1024×1024", "Pysty 1024×1792", "Vaaka 1792×1024"]
        )
    with col2:
        quality = st.selectbox("Laatu", ["standard", "high"])

    size_map = {
        "Neliö 1024×1024": "1024x1024",
        "Pysty 1024×1792": "1024x1792",
        "Vaaka 1792×1024": "1792x1024",
    }
    size = size_map[ratio_label]

st.divider()

# Aputoiminnot 
def build_prompt(main: str, negative: str) -> str:
    main = (main or "").strip()
    negative = (negative or "").strip()
    if not main:
        return ""
    if not negative:
        return main
    return (
        f"{main}\n\n"
        f"IMPORTANT: Avoid the following elements in the image: {negative}. "
        f"Do not include text, watermarks, or any visual artifacts mentioned in the exclusion list."
    )

def safe_filename(text: str) -> str:
    base = "".join(c if c.isalnum() or c in "-_ " else "_" for c in text.strip())[:40].strip()
    if not base:
        base = "image"
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    return f"dalle3_{size}_{base}_{ts}.png"

# Generointi ja tyhjennys 
def generate_image():
    if not prompt.strip():
        st.error("Virhe: Syötä kuvaus ennen kuvan luomista.")
        return
    full_prompt = build_prompt(prompt, negative_prompt)
    if not full_prompt:
        st.error("Virhe: Tyhjä prompt.")
        return
    try:
        with st.spinner("Luodaan kuvaa... 🎨"):
            resp = client.images.generate(
                model="dall-e-3",          
                prompt=full_prompt,
                size=size,
                quality=quality,
                n=1,
                response_format="b64_json" 
                
            )
        
        b64 = resp.data[0].b64_json
        img_bytes = base64.b64decode(b64)
        st.session_state.image_bytes = img_bytes
        st.session_state.filename = safe_filename(prompt)
       
    except Exception as e:
        st.error(f"Virhe kuvan luomisessa: {e}")
        st.session_state.image_bytes = None
        st.session_state.filename = None


def clear_image():
    st.session_state.image_bytes = None
    st.session_state.filename = None
    st.session_state.prompt_input = ""
    st.session_state.negative_prompt_input = ""

# --- Nappien asettelu ---
st.header("3. Toiminnot ✨")
col1, col2 = st.columns(2)
with col1:
    st.button("Luo kuva", on_click=generate_image, use_container_width=True, type="primary")
with col2:
    st.button("Tyhjennä kuva", on_click=clear_image, use_container_width=True)



# --- Tulos näytetään omassa kontissa ---
st.divider()
st.header("4. Tulos 🖼️")

with st.container(border=True):
    if st.session_state.image_bytes:
        st.image(st.session_state.image_bytes, use_container_width=True, caption=st.session_state.filename) 
        st.download_button(
            "Lataa kuva",
            data=st.session_state.image_bytes,
            file_name=st.session_state.filename or "dalle3-image.png",
            mime="image/png",
            use_container_width=True,
            type="primary"
        )
    else:
        st.info("Valmis kuva ilmestyy tähän.")