"""Agent: model językowy pisze kod, aplikacja go wykonuje, a w razie błędu model poprawia kod."""

import json
import time
import traceback
from datetime import datetime

import geopandas as gpd
import pandas as pd
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

import config
from dane import opisz_dane, wczytaj_dane

# Dane wczytujemy raz, przy starcie aplikacji
DANE = wczytaj_dane()

PROMPT = """Jesteś asystentem GIS. Zamieniasz pytanie użytkownika na kod w Pythonie (GeoPandas).

Dane są już wczytane jako zmienne typu GeoDataFrame, wszystkie w układzie EPSG:2180 (metry):
{opis_danych}
Ważne informacje o danych:
- apteki dotyczą tylko województwa lubelskiego; apteki całodobowe mają godziny_otwarcia == '24/7',
- województwo lubelskie: teryt_woj == '06', powiat lubelski: teryt_pow == '0609', miasto Lublin: teryt_pow == '0663',
- nazwy gmin się powtarzają (np. miejska i wiejska gmina Biłgoraj) – gdy użytkownik podaje nazwę miasta, wybierz rodzaj == 'miejska',
- nazwy województw są pisane małymi literami, np. 'lubelskie'.

Zasady:
1. Nie wczytuj plików – używaj zmiennych apteki, gminy, wojewodztwa. Biblioteki gpd i pd są już zaimportowane.
2. Wynik przypisz do zmiennej result:
   - GeoDataFrame, gdy wynik ma być pokazany na mapie,
   - liczba lub tekst, gdy pytanie dotyczy jednej wartości,
   - DataFrame, gdy wynikiem jest tabela (np. ranking).
3. Do zmiennej summary przypisz jedno zdanie po polsku z odpowiedzią.
4. Pokazując obiekty w gminie lub buforze, dołącz do wyniku także granicę gminy/bufora (pd.concat).
5. Nazwy porównuj dokładnie (==), nie używaj .str.contains() – 'Lublin' nie może zwrócić 'Lubliniec'.
6. Odpowiedz wyłącznie kodem w Pythonie, bez znaczników Markdown i bez wyjaśnień.
"""


def wyczysc_kod(odpowiedz):
    """Usuwa znaczniki Markdown (```python ... ```), które modele często dodają."""
    kod = odpowiedz.replace("```python", "").replace("```", "")
    return kod.strip()


def wykonaj_kod(kod):
    """Wykonuje kod modelu na kopiach danych. Zwraca (result, summary, błąd)."""
    zmienne = {"gpd": gpd, "pd": pd}
    for nazwa, warstwa in DANE.items():
        zmienne[nazwa] = warstwa.copy()   # kopia, żeby kod nie zepsuł danych na kolejne pytania

    try:
        exec(kod, zmienne)
    except Exception:
        # Ostatnie linie komunikatu wystarczą modelowi do poprawki
        return None, None, traceback.format_exc()[-1500:]

    if "result" not in zmienne:
        return None, None, "Kod nie przypisał wyniku do zmiennej result."
    return zmienne["result"], zmienne.get("summary"), None


def przygotuj_wynik(result):
    """Zamienia result na dane, które przeglądarka potrafi wyświetlić."""
    if isinstance(result, gpd.GeoDataFrame):
        if result.crs is None:
            raise ValueError("Wynik nie ma układu współrzędnych (crs).")
        # Leaflet potrzebuje współrzędnych w stopniach (EPSG:4326)
        mapa = result.to_crs(4326).drop(columns=["index_right"], errors="ignore")
        return {"typ": "mapa", "dane": json.loads(mapa.to_json())}

    if isinstance(result, pd.Series):
        result = result.reset_index()
    if isinstance(result, pd.DataFrame):
        tabela = pd.DataFrame(result).drop(columns=["geometry", "index_right"], errors="ignore")
        return {"typ": "tabela", "dane": json.loads(tabela.head(100).to_json(orient="split", index=False))}

    return {"typ": "tekst", "dane": str(result)}


def zapisz_log(log):
    """Zapisuje przebieg zapytania do pliku logs/RRRR-MM-DD_GG-MM-SS.json."""
    config.FOLDER_LOGOW.mkdir(exist_ok=True)
    nazwa_pliku = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".json"
    with open(config.FOLDER_LOGOW / nazwa_pliku, "w", encoding="utf-8") as plik:
        json.dump(log, plik, ensure_ascii=False, indent=2)


def zapytaj(pytanie, model=config.MODELE[0]):
    """Główna funkcja: pętla samonaprawcza. Zwraca słownik z wynikiem dla przeglądarki."""
    if model not in config.MODELE:
        model = config.MODELE[0]

    llm = ChatOpenAI(model=model, base_url=config.GROQ_URL, api_key=config.GROQ_API_KEY,
                     temperature=0, timeout=60)

    wiadomosci = [
        SystemMessage(content=PROMPT.format(opis_danych=opisz_dane(DANE))),
        HumanMessage(content=pytanie),
    ]
    log = {"czas": datetime.now().isoformat(timespec="seconds"), "pytanie": pytanie,
           "model": model, "proby": []}
    start = time.time()
    kod, blad = "", None

    for proba in range(1, config.MAX_PROB + 1):
        # 1. Model pisze kod
        try:
            odpowiedz = llm.invoke(wiadomosci)
        except Exception as e:
            blad = f"Błąd połączenia z modelem: {e}"
            break
        kod = wyczysc_kod(odpowiedz.content)

        # 2. Aplikacja wykonuje kod
        result, summary, blad = wykonaj_kod(kod)
        if blad is None:
            try:
                wynik = przygotuj_wynik(result)
            except Exception as e:
                blad = str(e)

        log["proby"].append({"proba": proba, "kod": kod, "blad": blad,
                             "tokeny": odpowiedz.usage_metadata})

        # 3. Sukces – koniec pętli
        if blad is None:
            log.update(status="sukces", liczba_prob=proba, czas_s=round(time.time() - start, 2))
            zapisz_log(log)
            return {"status": "sukces", "kod": kod, "summary": summary, "model": model, **wynik}

        # 4. Błąd – model dostaje swój kod i komunikat błędu
        wiadomosci.append(AIMessage(content=kod))
        wiadomosci.append(HumanMessage(content=f"Kod zwrócił błąd:\n{blad}\nPopraw kod."))

    log.update(status="blad", liczba_prob=len(log["proby"]), czas_s=round(time.time() - start, 2))
    zapisz_log(log)
    return {"status": "blad", "kod": kod, "blad": blad, "model": model}
