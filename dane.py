# wczytywanie danych i ich opis - wszystko na podstawie sekcji "warstwy" z konfiguracja.yaml

import geopandas as gpd

from config import FOLDER_DANYCH, UKLAD, WARSTWY


def wczytaj_dane():
    # wczytuje każdą warstwę opisaną w konfiguracji i sprowadza ją do wspólnej postaci
    dane = {}
    for nazwa, ustawienia in WARSTWY.items():
        warstwa = gpd.read_file(FOLDER_DANYCH / ustawienia["plik"])

        # zostawiamy tylko wybrane kolumny i nadajemy im nowe nazwy
        kolumny = ustawienia["kolumny"]
        warstwa = warstwa[list(kolumny) + ["geometry"]].rename(columns=kolumny)

        # np. apteki zapisane jako obrys budynku zamieniamy na punkty
        if ustawienia.get("na_punkty"):
            warstwa["geometry"] = warstwa.geometry.representative_point()

        # wspólny układ współrzędnych dla wszystkich warstw
        dane[nazwa] = warstwa.to_crs(UKLAD)
    return dane


def opisz_dane(dane):
    # opis danych dla modelu: opis warstwy, kolumny z przykładami i uwagi z konfiguracji
    opis = ""
    for nazwa_warstwy, warstwa in dane.items():
        ustawienia = WARSTWY[nazwa_warstwy]
        opis += f"\n{nazwa_warstwy} - {ustawienia['opis']}, liczba obiektów: {len(warstwa)}\n"

        opis += "  kolumny:\n"
        for kolumna in warstwa.columns:
            if kolumna == "geometry":
                continue
            przyklady = warstwa[kolumna].dropna().astype(str).unique()[:3]
            opis += f"    - {kolumna}, np. {', '.join(przyklady)}\n"

        uwagi = ustawienia.get("uwagi", [])
        if uwagi:
            opis += "  uwagi:\n"
            for uwaga in uwagi:
                opis += f"    - {uwaga}\n"
    return opis


def opis_dla_uzytkownika(dane):
    # krótka lista warstw do pokazania w panelu na stronie
    return [
        {
            "nazwa": nazwa,
            "opis": WARSTWY[nazwa]["opis"],
            "liczba": len(warstwa),
            "kolumny": [k for k in warstwa.columns if k != "geometry"],
        }
        for nazwa, warstwa in dane.items()
    ]
