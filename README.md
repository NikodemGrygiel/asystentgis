# Asystent GIS

System webowy wykorzystujący modele LLM do przekształcania języka naturalnego na wykonywalny kod źródłowy w celu przetwarzania danych przestrzennych.

Użytkownik zadaje pytanie po polsku (np. „Pokaż apteki w Lublinie”), model językowy (Groq) pisze kod w Pythonie (GeoPandas), aplikacja go wykonuje i pokazuje wynik na mapie. Gdy kod zwróci błąd, model dostaje komunikat błędu i poprawia kod (do 5 prób).

## Struktura

| Plik | Zadanie |
| --- | --- |
| `app.py` | serwer Flask: strona i adresy `/api/analyze`, `/api/modele` |
| `agent.py` | prompt, połączenie z modelem, pętla poprawek, wykonanie kodu, logi |
| `dane.py` | wczytanie warstw i ich opis dla modelu |
| `config.py` | ustawienia (modele, liczba prób, foldery) |
| `static/` | strona: `index.html`, `style.css`, `script.js` (mapa Leaflet) |
| `tests/` | testy (`pytest`) |
| `data/` | dane: apteki (OSM), gminy i województwa (PRG) – nie są w repozytorium |
| `logs/` | zapis każdego zapytania w formacie JSON |

## Uruchomienie

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # wpisz klucz z https://console.groq.com/keys
python app.py               # http://127.0.0.1:8080
```

Uwaga: kod generowany przez model jest wykonywany funkcją `exec()` bez dodatkowej izolacji, dlatego aplikację należy uruchamiać lokalnie lub w kontenerze Docker.

