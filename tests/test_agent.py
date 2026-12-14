# testy części aplikacji, które nie wymagają modelu językowego.

# uruchomienie: pytest


import config
from agent import DANE, przygotuj_wynik, wyczysc_kod, wykonaj_kod
from dane import opisz_dane


def test_usuwanie_znacznikow_markdown():
    assert wyczysc_kod("```python\nresult = 1\n```") == "result = 1"


def test_wynik_liczbowy():
    result, summary, blad = wykonaj_kod("result = len(wojewodztwa)")
    assert blad is None and result == 16


def test_brak_zmiennej_result_to_blad():
    result, summary, blad = wykonaj_kod("x = 1")
    assert "result" in blad


def test_blad_w_kodzie_jest_zwracany():
    result, summary, blad = wykonaj_kod("result = gminy['nie_ma_takiej_kolumny']")
    assert "KeyError" in blad


def test_lublin_na_mapie():
    result, summary, blad = wykonaj_kod("result = gminy[gminy['nazwa'] == 'Lublin']")
    wynik = przygotuj_wynik(result)
    assert wynik["typ"] == "mapa" and len(wynik["dane"]["features"]) == 1


def test_tabela():
    result, summary, blad = wykonaj_kod("result = gminy.groupby(gminy['teryt'].str[-1]).size()")
    assert przygotuj_wynik(result)["typ"] == "tabela"


def test_kod_nie_psuje_danych():
    wykonaj_kod("gminy.drop(gminy.index, inplace=True)\nresult = 0")
    result, summary, blad = wykonaj_kod("result = len(gminy)")
    assert result == 2477


def test_pusty_wynik_na_mapie():
    # np. "gminy na granicy z Chinami" - model zwraca pustą tabelę gmin
    result, summary, blad = wykonaj_kod("result = gminy.iloc[0:0]")
    wynik = przygotuj_wynik(result)
    assert wynik["typ"] == "mapa" and wynik["dane"]["features"] == []


def test_wszystkie_warstwy_z_konfiguracji_sa_wczytane():
    assert set(DANE) == set(config.WARSTWY)


def test_uwagi_z_konfiguracji_trafiaja_do_promptu():
    assert "24/7" in opisz_dane(DANE)
