"""Ustawienia aplikacji – wszystkie w jednym miejscu."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Folder, w którym leży projekt
FOLDER_PROJEKTU = Path(__file__).parent

# Klucz API wczytywany z pliku .env (plik .env nie trafia do gita)
load_dotenv(FOLDER_PROJEKTU / ".env")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL = "https://api.groq.com/openai/v1"

# Modele do wyboru w aplikacji (pierwszy jest domyślny)
MODELE = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]

# Ile razy model może poprawiać swój kod
MAX_PROB = 5

# Foldery z danymi i logami
FOLDER_DANYCH = FOLDER_PROJEKTU / "data"
FOLDER_LOGOW = FOLDER_PROJEKTU / "logs"
