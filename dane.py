"""Wczytanie danych przestrzennych i przygotowanie ich opisu dla modelu."""

import geopandas as gpd

from config import FOLDER_DANYCH


def wczytaj_dane():
    """Wczytuje trzy warstwy i sprowadza je do wspólnej postaci."""

    # --- Apteki (OpenStreetMap) ---
    apteki = gpd.read_file(FOLDER_DANYCH / "apteki_lubelskie.geojson")
    apteki = apteki[["name", "opening_hours", "addr:city", "addr:street", "geometry"]]
    apteki = apteki.rename(columns={
        "name": "nazwa",
        "opening_hours": "godziny_otwarcia",
        "addr:city": "miejscowosc",
        "addr:street": "ulica",
    })
    # Kilka aptek zapisano jako obrys budynku – zamieniamy je na punkty
    apteki["geometry"] = apteki.geometry.representative_point()

    # --- Gminy (Państwowy Rejestr Granic) ---
    gminy = gpd.read_file(FOLDER_DANYCH / "gminy.shp")
    gminy = gminy[["JPT_KOD_JE", "JPT_NAZWA_", "geometry"]]
    gminy = gminy.rename(columns={"JPT_KOD_JE": "teryt", "JPT_NAZWA_": "nazwa"})
    # Kod TERYT: 2 cyfry województwo, 2 powiat, 2 gmina, 1 rodzaj gminy
    gminy["teryt_woj"] = gminy["teryt"].str[:2]
    gminy["teryt_pow"] = gminy["teryt"].str[:4]
    gminy["rodzaj"] = gminy["teryt"].str[-1].map(
        {"1": "miejska", "2": "wiejska", "3": "miejsko-wiejska"}
    )

    # --- Województwa (Państwowy Rejestr Granic) ---
    wojewodztwa = gpd.read_file(FOLDER_DANYCH / "wojewodztwa.shp")
    wojewodztwa = wojewodztwa[["JPT_KOD_JE", "JPT_NAZWA_", "geometry"]]
    wojewodztwa = wojewodztwa.rename(columns={"JPT_KOD_JE": "teryt", "JPT_NAZWA_": "nazwa"})

    # Wspólny układ współrzędnych w metrach (PL-1992), żeby bufory i odległości były w metrach
    return {
        "apteki": apteki.to_crs(2180),
        "gminy": gminy.to_crs(2180),
        "wojewodztwa": wojewodztwa.to_crs(2180),
    }


def opisz_dane(dane):
    """Tworzy krótki opis warstw do promptu: liczba obiektów, kolumny i przykładowe wartości."""
    opis = ""
    for nazwa_warstwy, warstwa in dane.items():
        opis += f"\n{nazwa_warstwy}: {len(warstwa)} obiektów, kolumny:\n"
        for kolumna in warstwa.columns:
            if kolumna == "geometry":
                continue
            przyklady = warstwa[kolumna].dropna().astype(str).unique()[:3]
            opis += f"  - {kolumna}, np. {', '.join(przyklady)}\n"
    return opis
