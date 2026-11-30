# tutaj są wszystkie ustawienia mojej aplikacji w jednym pliku

import os
from pathlib import Path

from dotenv import load_dotenv

# folder tam gdzie projekt
FOLDER_PROJEKTU = Path(__file__).parent

# klucz API wczytywany z pliku .env (plik .env nie trafia do gita)
load_dotenv(FOLDER_PROJEKTU / ".env")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_URL = "https://api.groq.com/openai/v1"

# modele do wyboru w aplikacji (gpt120b - najlepszy jako domyślny)
MODELE = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]

# maksymalna ilość prób jakie moze wykonac model
MAX_PROB = 5

# folder dane i folder z zapisanymi logami
FOLDER_DANYCH = FOLDER_PROJEKTU / "data"
FOLDER_LOGOW = FOLDER_PROJEKTU / "logs"
