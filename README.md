# Asystent GIS

System webowy wykorzystujący modele LLM do przekształcania języka naturalnego na wykonywalny kod źródłowy w celu przetwarzania danych przestrzennych.

Użytkownik zadaje pytanie po polsku (np. „Pokaż apteki w Lublinie”), model językowy (Groq) pisze kod w Pythonie (GeoPandas), aplikacja go wykonuje i pokazuje wynik na mapie. Gdy kod zwróci błąd, model dostaje komunikat błędu i poprawia kod (do 5 prób).

## Struktura

| Plik | Zadanie |
| --- | --- |
| `konfiguracja.yaml` | modele, opis warstw danych i prompt – tu opisujesz własne dane |
| `app.py` | serwer Flask: strona i adresy `/api/analyze`, `/api/info` |
| `agent.py` | połączenie z modelem, pętla poprawek, wykonanie kodu, logi |
| `dane.py` | wczytanie warstw z konfiguracji i ich opis dla modelu i użytkownika |
| `config.py` | ustawienia techniczne (klucz API, foldery) i wczytanie `konfiguracja.yaml` |
| `static/` | strona: `index.html`, `style.css`, `script.js` (mapa Leaflet) |
| `tests/` | testy (`pytest`) |
| `data/` | dane: apteki (OSM), gminy i województwa (PRG) – nie są w repozytorium |
| `logs/` | zapis każdego zapytania w formacie JSON |

## Własne dane

Aplikacja nie ma w kodzie nic o konkretnych danych. Aby użyć innych danych:

1. wrzuć pliki (GeoJSON, SHP, GPKG…) do folderu `data/`,
2. w `konfiguracja.yaml` w sekcji `warstwy` dopisz dla każdej warstwy: plik, opis, kolumny (nazwa w pliku → nowa nazwa) i ewentualne uwagi dla modelu,
3. uruchom aplikację ponownie.

## Uruchomienie

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # wpisz klucz z https://console.groq.com/keys
python app.py               # http://127.0.0.1:8080
```

Uwaga: kod generowany przez model jest wykonywany funkcją `exec()` bez dodatkowej izolacji, dlatego aplikację należy uruchamiać lokalnie lub w kontenerze Docker.

