// mapa
const map = L.map('map').setView([51.25, 22.57], 11);
// przyciski + i - przenosimy na prawą stronę, żeby nie zasłaniał ich panel
map.zoomControl.setPosition('topright');
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap'
}).addTo(map);

let warstwaWyniku = null;

// zabezpieczenie - tekst z wyniku wstawiamy jako tekst, a nie jako kod html
function bezpiecznie(tekst) {
    const div = document.createElement('div');
    div.textContent = tekst ?? '';
    return div.innerHTML;
}

// lista modeli i opis dostępnych danych (z pliku konfiguracja.yaml)
fetch('/api/info')
    .then(odp => odp.json())
    .then(info => {
        const lista = document.getElementById('model');
        info.modele.forEach(m => lista.add(new Option(m, m)));

        document.getElementById('warstwy').innerHTML = info.warstwy.map(w =>
            `<li><strong>${bezpiecznie(w.nazwa)}</strong> – ${bezpiecznie(w.opis)}
             <span class="info">(obiektów: ${w.liczba}; kolumny: ${bezpiecznie(w.kolumny.join(', '))})</span></li>`
        ).join('');

        // przycisk dla każdego przykładowego pytania: wpisuje je w pole i wysyła
        const przyklady = document.getElementById('przyklady');
        info.przyklady.forEach(tekst => {
            const przycisk = document.createElement('button');
            przycisk.textContent = tekst;
            przycisk.onclick = () => {
                document.getElementById('pytanie').value = tekst;
                wyslij();
            };
            przyklady.appendChild(przycisk);
        });
    })
    .catch(() => {
        document.getElementById('warstwy').innerHTML =
            '<li class="blad">Nie udało się pobrać opisu danych z serwera.</li>';
    });

function pokazKod(kod) {
    return `<details><summary>Pokaż wygenerowany kod</summary><pre>${bezpiecznie(kod)}</pre></details>`;
}

// rysuje wynik na mapie, zwraca liczbę narysowanych obiektów
function rysujMape(geojson) {
    if (warstwaWyniku) map.removeLayer(warstwaWyniku);

    warstwaWyniku = L.geoJSON(geojson, {
        // styl pomarańczowy tylko dla obszarów (gminy, bufory), punkty mają własny styl niżej
        style: obiekt => obiekt.geometry.type.includes('Polygon')
            ? { color: '#ff5722', weight: 2, fillOpacity: 0.1 }
            : {},
        pointToLayer: (obiekt, polozenie) => L.circleMarker(polozenie, {
            radius: 6, color: '#ffffff', weight: 2, fillColor: '#0066cc', fillOpacity: 0.9
        }),
        // dymek ze wszystkimi atrybutami obiektu (puste pomijamy)
        onEachFeature: (obiekt, warstwa) => {
            const wiersze = Object.entries(obiekt.properties)
                .filter(([klucz, wartosc]) => wartosc !== null && wartosc !== '')
                .map(([klucz, wartosc]) => `<tr><th>${bezpiecznie(klucz)}</th><td>${bezpiecznie(wartosc)}</td></tr>`)
                .join('');
            warstwa.bindPopup(wiersze ? `<table class="popup">${wiersze}</table>` : 'Obiekt');
        }
    }).addTo(map);

    // pusty wynik (0 obiektów) nie ma granic - wtedy nie przybliżamy mapy
    const granice = warstwaWyniku.getBounds();
    if (granice.isValid()) map.fitBounds(granice);

    return geojson.features.length;
}

function rysujTabele(dane) {
    const naglowek = dane.columns.map(k => `<th>${bezpiecznie(k)}</th>`).join('');
    const wiersze = dane.data.map(w => `<tr>${w.map(v => `<td>${bezpiecznie(v)}</td>`).join('')}</tr>`).join('');
    return `<div class="tabela"><table><tr>${naglowek}</tr>${wiersze}</table></div>`;
}

// wysłanie pytania
async function wyslij() {
    const pytanie = document.getElementById('pytanie').value;
    const model = document.getElementById('model').value;
    const przycisk = document.getElementById('wyslij');
    const pole = document.getElementById('wynik');

    if (!pytanie.trim()) return;
    przycisk.disabled = true;
    pole.innerHTML = '<em>Model generuje kod i wykonuje analizę...</em>';

    // 1. komunikacja z serwerem - tylko tutaj może wystąpić błąd połączenia
    let wynik;
    try {
        const odp = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt: pytanie, model: model })
        });
        if (!odp.ok) {
            pole.innerHTML = `<p class="blad">Serwer zwrócił błąd (kod ${odp.status}). Szczegóły są w terminalu, w którym działa serwer.</p>`;
            return;
        }
        wynik = await odp.json();
    } catch (e) {
        pole.innerHTML = '<p class="blad">Brak połączenia z serwerem. Sprawdź, czy serwer jest uruchomiony (python app.py).</p>';
        return;
    } finally {
        przycisk.disabled = false;
    }

    // 2. błąd po stronie modelu (np. 5 nieudanych prób albo limit zapytań Groq)
    if (wynik.status === 'blad') {
        pole.innerHTML = `<p class="blad">Nie udało się: ${bezpiecznie(wynik.blad)}</p>` +
            (wynik.kod ? pokazKod(wynik.kod) : '');
        return;
    }

    // 3. sukces - pokazujemy odpowiedź
    let html = wynik.summary ? `<p><strong>${bezpiecznie(wynik.summary)}</strong></p>` : '';
    if (wynik.typ === 'mapa') {
        const liczba = rysujMape(wynik.dane);
        if (liczba === 0) html += '<p class="info">Brak obiektów do pokazania na mapie.</p>';
    }
    if (wynik.typ === 'tabela') html += rysujTabele(wynik.dane);
    if (wynik.typ === 'tekst' && !wynik.summary) html += `<p>${bezpiecznie(wynik.dane)}</p>`;
    html += `<p class="info">Model: ${bezpiecznie(wynik.model)}</p>` + pokazKod(wynik.kod);
    pole.innerHTML = html;
}

document.getElementById('pytanie').addEventListener('keypress', e => {
    if (e.key === 'Enter') wyslij();
});
