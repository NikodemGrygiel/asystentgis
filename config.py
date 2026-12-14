# ustawienia techniczne aplikacji + wczytanie pliku konfiguracja.yaml
# (modele, dane i prompt opisujemy w konfiguracja.yaml, nie tutaj)

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

# folder tam gdzie projekt
FOLDER_PROJEKTU = Path(__file__).parent

# klucz API wczytywany z pliku .env (plik .env nie trafia do gita)
load_dotenv(FOLDER_PROJEKTU / ".env")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL = "https://api.groq.com/openai/v1"

# folder z danymi i folder z zapisanymi logami
FOLDER_DANYCH = FOLDER_PROJEKTU / "data"
FOLDER_LOGOW = FOLDER_PROJEKTU / "logs"

# plik konfiguracyjny - zamieniamy go na słownik Pythona
with open(FOLDER_PROJEKTU / "konfiguracja.yaml", encoding="utf-8") as plik:
    KONFIGURACJA = yaml.safe_load(plik)

MODELE = KONFIGURACJA["modele"]
MAX_PROB = KONFIGURACJA["max_prob"]
PRZYKLADY = KONFIGURACJA.get("przyklady", [])
UKLAD = KONFIGURACJA["uklad"]
WARSTWY = KONFIGURACJA["warstwy"]
PROMPT = KONFIGURACJA["prompt"]
