import streamlit as st
import openai
import google.generativeai as genai
import requests
import time
st.markdown("""
    <style>
    /* Google Fonts */
    @import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;700&family=Dancing+Script:wght@500&display=swap');

    /* MUUTOS: Kohdistetaan taustaväri suoraan Streamlitin pääkonteineriin. Tämä on varmempi tapa. */
    div[data-testid="stAppViewContainer"] {
        background-color: #fff !important;
        max-width: 850px;
        padding: 2rem 2rem 2.5rem 2rem;
        border-radius: 22px;
        box-shadow:
            0 12px 40px rgba(0, 0, 0, 0.14),
            0 4px 10px rgba(0, 0, 0, 0.22);
        margin: 2rem auto;
    }
    
    /* Pääsisällön "kortti"-tyyli */
 .main .block-container {
    max-width: 1100px;
    background: #fff;
    border-radius: 24px;
    box-shadow: 0 8px 40px rgba(60,60,110,0.09);
    padding: 0.2rem 2.2rem 2.7rem 2.2rem;
    margin: 0.2rem auto 2rem auto;
    border: 1.5px solid #6b72803b; /* Hieman näkyvä harmaa reuna */

    }

    /* Pääotsikko */
    .app-title-main {
        text-align: center;
        font-size: 2.6rem;
        font-family: 'Montserrat', 'Arial', sans-serif;
        font-weight: 700;
        letter-spacing: -2px;
        margin-bottom: 0.3em;
    }

    /* Moderni alaotsikko */
    .app-title-sub {
        text-align: center;
        font-family: 'Montserrat', 'Arial', sans-serif;
        font-weight: 300;
        font-size: 1.8rem;
        color: #60a5fa;
        text-transform: uppercase;
        letter-spacing: 3px;
        margin-top: -0.5em;
        margin-bottom: 2em;
    }
    div[data-testid="stMainBlockContainer"] {
        padding-top: 1.6rem !important;   
    }
    /* Muut tyylit... (ennallaan) */
    textarea:focus {
        outline: none !important;
        border-color: #22c55e !important;
        box-shadow: 0 0 0 1.5px #22c55e;
    }
    .ai-msg {
        background: #e0f2fe;
        border-radius: 10px;
        padding: 10px 14px 26px 14px;
        margin-bottom: 8px;
        position: relative;
        border-left: 4px solid #06b6d4;
    }
    .ai-model-label {
        position: absolute;
        right: 14px;
        bottom: 5px;
        font-size: 11px;
        color: #0284c7;
        font-family: monospace;
        opacity: 0.7;
    }
    .user-msg {
        background: #f1f5f9;
        border-radius: 10px;
        padding: 10px 14px;
        margin-bottom: 8px;
        border-left: 4px solid #9ca3af;
    }
    </style>
""", unsafe_allow_html=True)


# Sovelluksen otsikko
st.markdown("""
    <style>
    .small-box { max-width:370px; max-height:150px; margin:1.2rem auto; padding:18px; border-radius:32px; border:5px solid #60a5fa; background:#fff; box-shadow: 0 18px 50px rgba(0,0,0,0.12),  0 6px 18px rgba(0,0,0,0.10); text-align:center; }
    </style>

    <div class="small-box">
    <div class="app-title-main">Chat with AI</div>
    <div class="app-title-sub">Models</div>
    </div>
""", unsafe_allow_html=True)


# Tarkista että API-avaimet on asetettu
def check_api_keys(require_all=False):
    # Lataa API-avaimet Streamlitin salaisuuksista
    openai_key = st.secrets.get("OPENAI_API_KEY")
    groq_key   = st.secrets.get("GROQ_API_KEY")
    google_key = st.secrets.get("GOOGLE_API_KEY")

    keys = {
        "openai": openai_key,
        "groq": groq_key,
        "gemini": google_key
    }
    missing= [n for n, k in keys.items() if not k]
    available = [n for n, k in keys.items() if k]

    if require_all:
        if missing:
            st.error(f"Missing API keys for: {', '.join(missing)}. Please set them in Streamlit secrets.")
            st.stop()
        st.success("All required API keys are set.")
    else:
        if not available:
            st.error("No API keys are set. Please set at least one in Streamlit secrets.")
            st.stop()
        friendly = {"openai": "OpenAI", "groq": "Groq", "gemini": "Google Gemini"}
        st.info(f"Available models: {', '.join(friendly[n] for n in available)}")
        if missing:
            st.warning(f"Not available: {', '.join(friendly[n] for n in missing)}")

    # Palauta avaimet        
    return openai_key, groq_key, google_key, available, missing

OPENAI_API_KEY, GROQ_API_KEY, GOOGLE_API_KEY, AVAILABLE_KEYS, MISSING_KEYS = check_api_keys(require_all=False)


# tallenna keskustelu historia sessioon
if 'messages' not in st.session_state:
    st.session_state["messages"] = [ {"role": "system", "text": "Welcome, Choose model and start chatting"} ]

# Mallit selectboxissa — käytä samoja nimiä kuin API vaatii
MODEL_OPTIONS = {
    "gpt-4o": "openai",
    "llama-3.1-8b-instant": "groq",
    "gemini-2.5-flash": "gemini"
}

chosen_model = st.selectbox("Choose a model", list(MODEL_OPTIONS.keys()))
provider = MODEL_OPTIONS[chosen_model]

provider_key_map = {
    "openai": OPENAI_API_KEY,
    "groq": GROQ_API_KEY,
    "gemini": GOOGLE_API_KEY
}
# varoita jos valitulla mallilla ei ole API-avainta
if not provider_key_map.get(provider):
    friendly = {"openai": "OpenAI", "groq": "Groq", "gemini": "Google Gemini"}
    st.warning(f"You selected model '{chosen_model}', but the {friendly.get(provider, provider)} API key was not found. Choose another model or add the key.")


# Funktio joka palauttaa keskusteluhistorian LLM:lle

def get_llm_history():
    # Palauta lista viestejä muodossa [{"role":..., "content":...}, ...] (viimeiset 10 viestiä)
    # Jätä "system"-viestit pois, käytä vain user/assistant
    msgs = []
    for m in st.session_state["messages"]:
        if m["role"] == "user":
            msgs.append({"role": "user", "content": m["text"]})
        elif m["role"] == "assistant":
            msgs.append({"role": "assistant", "content": m["text"]})
    # Palauta vain viimeiset 10 viestiä (voit muuttaa määrää)
    return msgs[-10:]

# Funktio joka rakentaa promptin Gemini mallille 
def build_gemini_prompt(user_message):
    # Kerää aiemmat viestit yhdeksi tekstiksi
    history = []
    for m in st.session_state["messages"][-8:]:   # otetaan esim. viimeiset 8 viestiä
        if m["role"] == "user":
            history.append(f"User: {m['text']}")
        elif m["role"] == "assistant":
            history.append(f"AI: {m['text']}")
    history.append(f"User: {user_message}")
    return "\n".join(history)

# Funktio joka generoi vastauksen valitulla mallilla

def generate_response(provider, model, prompt):
    try:
        history = get_llm_history()
        if provider == "openai":
            openai.api_key = OPENAI_API_KEY
            response = openai.chat.completions.create(
                model=model,
                messages=history +
                [
                    {"role": "system", "content": "You are a helpful chat assistant."},
                    {"role": "user", "content": prompt}
                ]
            )
            return response.choices[0].message.content

        elif provider == "groq":
            headers = {
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            }
            data = {
                "model": model,
                "messages": history + 
                [
                    {"role": "system", "content": "You are a helpful chat assistant."},
                    {"role": "user", "content": prompt}
                ]
            }
            url = "https://api.groq.com/openai/v1/chat/completions"
            response = requests.post(url, headers=headers, json=data)
            return response.json()['choices'][0]['message']['content']

        elif provider == "gemini":
            genai.configure(api_key=GOOGLE_API_KEY)
            gemini_model = genai.GenerativeModel(model)
            full_prompt = build_gemini_prompt(prompt)
            response = gemini_model.generate_content(full_prompt)
            return response.text

    except Exception as e:
        return f"Error: {str(e)}"

def append_message(role, text, model=None):
    t = time.strftime("%H:%M")
    msg = {"role": role, "text": text, "time": t}
    if model:    # Vain jos malli annettu (AI-vastaukselle)
        msg["model"] = model
    st.session_state["messages"].append(msg)

def chat_history():
    for msg in st.session_state["messages"]:
        if msg["role"] == "user":
            st.markdown(f"**You:** {msg['text']}")
        elif msg["role"] == "assistant":
            # Näytetään mallin nimi jos löytyy, muuten käytetään valittua mallia
            model_name = msg.get("model", chosen_model)
            st.markdown(
                f"""
                <div style='background-color:#f1f5f9;padding:10px 12px 22px 12px;border-radius:8px;margin-bottom:5px;position:relative;'>
                    <b>AI:</b> {msg['text']}
                    <div style='position:absolute; right:14px; bottom:4px; font-size:11px; color:#64748b;'>Model: {model_name}</div>
                </div>
                """, unsafe_allow_html=True
            )
        else:
            st.markdown(f"*{msg['text']}*")

#fuktio joka käsittelee viestin lähetyksen ja vastauksen noutamisen, tallentamisen sessioon ja tyhjentää input kentän
def sending_message():
    if st.session_state.get("user_input", "").strip() == "":
        st.warning("Please enter a message.")
        return
    
    if not provider_key_map.get(provider):
        st.warning("Selected model's API key is missing. Please choose another model or add the key.")
        return
    text = st.session_state.get("user_input", "").strip()
    append_message("user", text)
    with st.spinner("AI is generating a response..."):
        response = generate_response(provider, chosen_model, text)
  
    append_message("assistant", response, model=chosen_model)
    


# luo erillinen kontti keskustelulle, jotta se ei kasva liian pitkäksi
chat_container = st.container(height=400, border=True)
with chat_container:
    st.markdown("""
        <style>
        div[data-testid="stVerticalBlock"] > div[tabindex="0"] {
            max-height: 400px;
            overflow-y: auto;
        }
        </style>
        """, unsafe_allow_html=True
    )
    chat_history()


# syötä ja nappi lomakkeessa

with st.form(key="chat_form", clear_on_submit=True):
    user_input = st.text_area("Enter your question:", key="user_input", height=120)
    st.form_submit_button("Ask AI", on_click=sending_message)

# Funktio joka tyhjentää keskusteluhistorian
def clear_chat_history():
    """Resets the chat history to its initial state."""
    st.session_state["messages"] = [{"role": "system", "text": "Welcome, Choose model and start chatting"}]
    
if st.button("Clear Chat History", on_click=clear_chat_history):
    st.success("Chat history cleared.")


