# agent: model językowy pisze kod, aplikacja go wykonuje - w razie błędu model poprawia kod

import json
import time
import traceback
from datetime import datetime

import geopandas as gpd
import pandas as pd
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from openai import RateLimitError

import config
from dane import opisz_dane, wczytaj_dane

# najpierw wczytujemy dane 
DANE = wczytaj_dane()


def wyczysc_kod(odpowiedz):
    # usuwa zbędne '''python''' - modele lubią to dodawać
    kod = odpowiedz.replace("```python", "").replace("```", "")
    return kod.strip()


def wykonaj_kod(kod):
    #Wykonuje kod modelu na kopiach danych. Zwraca (result, summary, błąd).
    zmienne = {"gpd": gpd, "pd": pd}
    for nazwa, warstwa in DANE.items():
        zmienne[nazwa] = warstwa.copy()   # kopia, żeby kod nie zepsuł danych na kolejne pytania

    try:
        exec(kod, zmienne)
    except Exception:
        # ostatnie linie komunikatu wystarczą modelowi do poprawki
        return None, None, traceback.format_exc()[-1500:]

    if "result" not in zmienne:
        return None, None, "Kod nie przypisał wyniku do zmiennej result."
    return zmienne["result"], zmienne.get("summary"), None


def przygotuj_wynik(result):
    # zamienia wynik na dane, które przeglądarka sobie wyświetli
    if isinstance(result, gpd.GeoDataFrame):
        if result.crs is None:
            raise ValueError("Wynik nie ma układu współrzędnych (crs).")
        # zamiana na 4326 bo leaflet tego potrzebuje
        mapa = result.to_crs(4326).drop(columns=["index_right"], errors="ignore")
        return {"typ": "mapa", "dane": json.loads(mapa.to_json())}

    if isinstance(result, pd.Series):
        result = result.reset_index()
    if isinstance(result, pd.DataFrame):
        tabela = pd.DataFrame(result).drop(columns=["geometry", "index_right"], errors="ignore")
        return {"typ": "tabela", "dane": json.loads(tabela.head(100).to_json(orient="split", index=False))}

    return {"typ": "tekst", "dane": str(result)}


def wyslij_do_modelu(llm, wiadomosci):
    # wysyła rozmowę do modelu; przy limicie zapytań Groq (błąd 429) czeka 10 s i próbuje jeszcze raz
    try:
        return llm.invoke(wiadomosci)
    except RateLimitError:
        time.sleep(10)
        return llm.invoke(wiadomosci)


def zapisz_log(log):
    # zapisuje wszystkie zapytania do folderu z logami
    config.FOLDER_LOGOW.mkdir(exist_ok=True)
    nazwa_pliku = datetime.now().strftime("%Y-%m-%d_%H-%M-%S") + ".json"
    with open(config.FOLDER_LOGOW / nazwa_pliku, "w", encoding="utf-8") as plik:
        json.dump(log, plik, ensure_ascii=False, indent=2)


def zapytaj(pytanie, model=config.MODELE[0]):
    # główna funkcja - pętla samonaprawcza - zwraca słownik z wynikiem dla przeglądarki
    if model not in config.MODELE:
        model = config.MODELE[0]

    llm = ChatOpenAI(model=model, base_url=config.GROQ_URL, api_key=config.GROQ_API_KEY,
                     temperature=0, timeout=30, max_retries=1)

    wiadomosci = [
        SystemMessage(content=config.PROMPT.replace("{opis_danych}", opisz_dane(DANE))),
        HumanMessage(content=pytanie),
    ]
    log = {"czas": datetime.now().isoformat(timespec="seconds"), "pytanie": pytanie,
           "model": model, "proby": []}
    start = time.time()
    kod, blad = "", None

    for proba in range(1, config.MAX_PROB + 1):
        #1 model odpowiada - pisze kod
        try:
            odpowiedz = wyslij_do_modelu(llm, wiadomosci)
        except RateLimitError:
            blad = "Przekroczono limit zapytań do modelu (darmowe konto Groq). Odczekaj minutę i spróbuj ponownie."
            break
        except Exception as e:
            blad = f"Błąd połączenia z modelem: {e}"
            break
        kod = wyczysc_kod(odpowiedz.content)

        #2 aplikacja wykonuje ten kod
        result, summary, blad = wykonaj_kod(kod)
        if blad is None:
            try:
                wynik = przygotuj_wynik(result)
            except Exception as e:
                blad = str(e)

        log["proby"].append({"proba": proba, "kod": kod.splitlines(), "blad": blad,
                             "tokeny": odpowiedz.usage_metadata})

        #3 jeśli sukces - koniec pętli
        if blad is None:
            log.update(status="sukces", liczba_prob=proba, czas_s=round(time.time() - start, 2))
            zapisz_log(log)
            return {"status": "sukces", "kod": kod, "summary": summary, "model": model, **wynik}

        #4 jeśli błąd - model dostaje swój kod i komunikat błędu
        wiadomosci.append(AIMessage(content=kod))
        wiadomosci.append(HumanMessage(content=f"Kod zwrócił błąd:\n{blad}\nPopraw kod."))

    log.update(status="blad", liczba_prob=len(log["proby"]), czas_s=round(time.time() - start, 2))
    zapisz_log(log)
    return {"status": "blad", "kod": kod, "blad": blad, "model": model}
