"""Testy części aplikacji, które nie wymagają modelu językowego.

Uruchomienie: pytest
"""

from agent import przygotuj_wynik, wyczysc_kod, wykonaj_kod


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
    result, summary, blad = wykonaj_kod("result = gminy.groupby('rodzaj').size()")
    assert przygotuj_wynik(result)["typ"] == "tabela"


def test_kod_nie_psuje_danych():
    wykonaj_kod("gminy.drop(gminy.index, inplace=True)\nresult = 0")
    result, summary, blad = wykonaj_kod("result = len(gminy)")
    assert result == 2477
