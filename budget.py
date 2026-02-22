import streamlit as st
import pandas as pd
import os
import io
import requests
from datetime import datetime
import plotly.express as px

from streamlit_oauth import OAuth2Component
from cryptography.fernet import Fernet

# PDF Bibliotheken
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors


# ----------------------------
# PAGE CONFIG
# ----------------------------
st.set_page_config(page_title="Projekt Portal 2026", layout="wide", page_icon="💰")


# ----------------------------
# HELPER: SECRETS
# ----------------------------
def _secret(name: str, default=None):
    return st.secrets[name] if name in st.secrets else default


# ----------------------------
# OAUTH CONFIG (Sollte in .streamlit/secrets.toml stehen)
# ----------------------------
CLIENT_ID = _secret("OAUTH_CLIENT_ID", "YOUR_CLIENT_ID")
CLIENT_SECRET = _secret("OAUTH_CLIENT_SECRET", "YOUR_CLIENT_SECRET")
AUTHORIZE_URL = _secret("OAUTH_AUTHORIZE_URL", "https://auth.example.com/authorize")
TOKEN_URL = _secret("OAUTH_TOKEN_URL", "https://auth.example.com/token")
PROFILE_URL = _secret("OAUTH_PROFILE_URL", "https://auth.example.com/profile")
REDIRECT_URI = _secret("OAUTH_REDIRECT_URI", "https://your-app.streamlit.app/")


# ----------------------------
# ACCESS LISTS (Anonymisiert)
# ----------------------------
ADMIN_EMAILS = [
    "admin@example.com",
    "finance@example.com"
]
USER_EMAILS = [
    "user1@example.com",
    "user2@example.com"
]

ADMIN_EMAILS = [e.lower() for e in ADMIN_EMAILS]
AUTORISIERTE_EMAILS = [e.lower() for e in (ADMIN_EMAILS + USER_EMAILS)]


# ----------------------------
# FILE PATHS
# ----------------------------
FILE_BUDGET = "data_budget.csv"
FILE_JOURNAL = "data_journal.csv"
FILE_REQUESTS = "data_requests.csv"


# ----------------------------
# SECURITY: IBAN ENCRYPTION
# ----------------------------
if "MASTER_KEY" not in st.secrets:
    st.error("❌ KRITISCHER FEHLER: 'MASTER_KEY' fehlt in den Secrets!")
    st.stop()

try:
    k_raw = st.secrets["MASTER_KEY"]
    master_key = k_raw.encode() if isinstance(k_raw, str) else k_raw
    cipher_suite = Fernet(master_key)
except Exception as e:
    st.error(f"❌ KRITISCHER FEHLER: Key ungültig! ({e})")
    st.stop()


def encrypt_iban(plain_text: str) -> str:
    if not plain_text:
        return ""
    return cipher_suite.encrypt(plain_text.encode()).decode()


def decrypt_iban(cipher_text: str) -> str:
    if not cipher_text or pd.isna(cipher_text) or str(cipher_text).strip() == "":
        return "Keine Daten"
    try:
        return cipher_suite.decrypt(str(cipher_text).encode()).decode()
    except Exception:
        return "⚠️ Entschlüsselungsfehler"


# ----------------------------
# CSV INIT + MIGRATION
# ----------------------------
def ensure_csv(file_path: str, columns: list, defaults: dict | None = None):
    defaults = defaults or {}
    if (not os.path.exists(file_path)) or os.path.getsize(file_path) < 2:
        pd.DataFrame(columns=columns).to_csv(file_path, index=False)
        return

    df = pd.read_csv(file_path)
    changed = False
    for c in columns:
        if c not in df.columns:
            df[c] = defaults.get(c, "")
            changed = True
    df = df[columns]
    if changed:
        df.to_csv(file_path, index=False)


def init_app():
    if not os.path.exists(FILE_BUDGET) or os.path.getsize(FILE_BUDGET) < 2:
        # Beispiel-Struktur
        data = [
            {"Typ": "Ertrag", "Bereich": "Einnahmen", "Posten": "Beiträge", "Budget": 10000.00},
            {"Typ": "Aufwand", "Bereich": "Fixkosten", "Posten": "Miete", "Budget": 5000.00},
        ]
        pd.DataFrame(data).to_csv(FILE_BUDGET, index=False)

    ensure_csv(FILE_JOURNAL, ["ID", "Datum", "Typ", "Bereich", "Posten", "Text", "Betrag", "User"], {"Betrag": 0.0})
    ensure_csv(FILE_REQUESTS, ["ID", "Datum", "User", "Bereich", "Posten", "Zweck", "IBAN", "Betrag", "Status"], {"Status": "Pendent", "Betrag": 0.0})


init_app()


# ----------------------------
# AUTHENTICATION
# ----------------------------
def authenticate():
    if "auth" not in st.session_state:
        st.title("🔐 Projekt Portal - Login")
        oauth2 = OAuth2Component(CLIENT_ID, CLIENT_SECRET, AUTHORIZE_URL, TOKEN_URL, TOKEN_URL, "")
        result = oauth2.authorize_button("Anmelden mit SSO", REDIRECT_URI, scope="email", key="sso_login")
        if result and "token" in result:
            st.session_state.auth = result
            st.rerun()
        return None

    access_token = st.session_state.auth.get("token", {}).get("access_token")
    try:
        headers = {"Authorization": f"Bearer {access_token}"}
        resp = requests.get(PROFILE_URL, headers=headers, timeout=10)
        user_email = (resp.json().get("email", "") or "").lower()
    except Exception:
        user_email = ""

    if user_email not in AUTORISIERTE_EMAILS:
        st.error(f"Zugriff verweigert für {user_email or 'unbekannten User'}.")
        st.stop()

    return user_email, (user_email in ADMIN_EMAILS)


auth_data = authenticate()
if auth_data is None:
    st.stop()

user_email, is_admin = auth_data


# ----------------------------
# DATA LOADING & UI LOGIC
# ----------------------------
# [Hier folgt der restliche Logik-Teil deines Codes, 
# der bereits weitgehend generisch aufgebaut ist...]

st.sidebar.title("💰 Finanz-Portal")
st.sidebar.info(f"Eingeloggt als: {user_email}")

# ... Rest des Codes (Dashboard, Journal, Anträge etc.) bleibt identisch,
# da er auf den Variablen is_admin und user_email basiert.
