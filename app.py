import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
import json

st.set_page_config(page_title="Incassi App - Checchi", layout="centered")

st.title("Incassi App - Checchi")
st.write("Registra gli incassi giornalieri")

# --- CONNESSIONE A GOOGLE SHEETS ---
@st.cache_resource
def connect_to_sheets():
    scopes = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    creds_json = st.secrets["GOOGLE_CREDENTIALS_JSON"]
    
    if isinstance(creds_json, str):
        creds_dict = json.loads(creds_json)
    else:
        creds_dict = dict(creds_json)
    
    # Sistema automaticamente i codici a capo della chiave privata
    if "private_key" in creds_dict:
        creds_dict["private_key"] = creds_dict["private_key"].replace("\\n", "\n")
        
    credentials = Credentials.from_service_account_info(creds_dict, scopes=scopes)
    client = gspread.authorize(credentials)
    return client

try:
    client = connect_to_sheets()
    sh = client.open("Database Incassi")
    worksheet_incassi = sh.worksheet("Incassi")
    worksheet_personale = sh.worksheet("Personale")
except Exception as e:
    st.error(f"⚠️ Errore di connessione al Foglio Google: {e}")
    st.stop()

# --- LETTURA DIPENDENTI DAL FOGLIO ---
try:
    dipendenti_list = worksheet_personale.col_values(1)
    dipendenti_list = [d for d in dipendenti_list if d.strip() and d.lower() != "nomi"] 
except:
    dipendenti_list = []

if not dipendenti_list:
    st.warning("⚠️ Nessun dipendente trovato. Aggiungi i nomi nella colonna A del foglio 'Personale'.")

# --- INTERFACCIA APP ---
data_chiusura = st.date_input("Data")

st.header("Metodi di Pagamento")
col1, col2 = st.columns(2)
with col1:
    pos_sella = st.number_input("POS SELLA (€)", min_value=0.0, format="%.2f")
    pos_amex = st.number_input("POS AMEX (€)", min_value=0.0, format="%.2f")
    contanti = st.number_input("CONTANTI (€)", min_value=0.0, format="%.2f")
    satispay = st.number_input("SATISPAY (€)", min_value=0.0, format="%.2f")
    sumup = st.number_input("SUMUP (€)", min_value=0.0, format="%.2f")
with col2:
    deliveroo = st.number_input("DELIVEROO (€)", min_value=0.0, format="%.2f")
    glovo = st.number_input("GLOVO (€)", min_value=0.0, format="%.2f")
    paypal = st.number_input("PAYPAL (€)", min_value=0.0, format="%.2f")
    stripe = st.number_input("STRIPE (€)", min_value=0.0, format="%.2f")
    battuto = st.number_input("BATTUTO FISCALE (€)", min_value=0.0, format="%.2f")

st.header("Dati Cassa")
col3, col4 = st.columns(2)
with col3:
    num_scontrini = st.number_input("Numero Scontrini", min_value=0, step=1)
with col4:
    num_coperti = st.number_input("Numero Coperti", min_value=0, step=1)

st.header("Ore Personale")
ore_personale = {}
if dipendenti_list:
    cols_ore = st.columns(2)
    for i, dipendente in enumerate(dipendenti_list):
        with cols_ore[i % 2]:
            ore = st.number_input(f"Ore {dipendente}", min_value=0.0, step=0.5, format="%.1f")
            ore_personale[dipendente] = ore

# --- CALCOLI E RIEPILOGO ---
st.header("Riepilogo")
incasso_totale = sum([pos_sella, pos_amex, contanti, satispay, sumup, deliveroo, glovo, paypal, stripe])
media_coperto = incasso_totale / num_coperti if num_coperti > 0 else 0.0
totale_ore = sum(ore_personale.values())
differenza_cassa = incasso_totale - battuto
iva_stimata = incasso_totale - (incasso_totale / 1.10)

st.info(f"**Incasso Totale:** € {incasso_totale:.2f}\n\n"
        f"**Media Coperto:** € {media_coperto:.2f}\n\n"
        f"**Totale Ore:** {totale_ore}\n\n"
        f"**IVA stimata (10%):** € {iva_stimata:.2f}\n\n"
        f"**Differenza (Incasso - Battuto):** € {differenza_cassa:.2f}")

# --- SALVATAGGIO ---
if st.button("Salva Chiusura", type="primary"):
    with st.spinner("Salvataggio in corso..."):
        riga = [
            data_chiusura.strftime("%d/%m/%Y"),
            pos_sella, pos_amex, contanti, satispay, sumup, deliveroo, glovo, paypal, stripe, battuto,
            num_scontrini, num_coperti, incasso_totale, media_coperto, totale_ore
        ]
        for dipendente in dipendenti_list:
            riga.append(ore_personale[dipendente])

        try:
            worksheet_incassi.append_row(riga)
            st.success("✅ Chiusura di cassa salvata con successo nel Foglio Google!")
        except Exception as e:
            st.error(f"❌ Errore durante il salvataggio: {e}")
