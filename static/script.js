// mapa
const map = L.map('map').setView([51.25, 22.57], 11);
// przyciski + i - przenosimy na prawą stronę, żeby nie zasłaniał ich panel
map.zoomControl.setPosition('topright');
L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
    attribution: '© OpenStreetMap'
}).addTo(map);

let warstwaWyniku = null;

// lista modeli
fetch('/api/modele')
    .then(odp => odp.json())
    .then(modele => {
        const lista = document.getElementById('model');
        modele.forEach(m => lista.add(new Option(m, m)));
    });

// zabezpieczenie - tekst z wyniku wstawiamy jako tekst, a nie jako kod html
function bezpiecznie(tekst) {
    const div = document.createElement('div');
    div.textContent = tekst ?? '';
    return div.innerHTML;
}

function pokazKod(kod) {
    return `<details><summary>Pokaż wygenerowany kod</summary><pre>${bezpiecznie(kod)}</pre></details>`;
}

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
        onEachFeature: (obiekt, warstwa) => {
            const nazwa = obiekt.properties.nazwa || 'Obiekt';
            warstwa.bindPopup(bezpiecznie(nazwa));
        }
    }).addTo(map);

    map.fitBounds(warstwaWyniku.getBounds());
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

    try {
        const odp = await fetch('/api/analyze', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ prompt: pytanie, model: model })
        });
        const wynik = await odp.json();

        if (wynik.status === 'blad') {
            pole.innerHTML = `<p class="blad">Nie udało się: ${bezpiecznie(wynik.blad)}</p>${pokazKod(wynik.kod)}`;
            return;
        }

        let html = wynik.summary ? `<p><strong>${bezpiecznie(wynik.summary)}</strong></p>` : '';
        if (wynik.typ === 'mapa') rysujMape(wynik.dane);
        if (wynik.typ === 'tabela') html += rysujTabele(wynik.dane);
        if (wynik.typ === 'tekst' && !wynik.summary) html += `<p>${bezpiecznie(wynik.dane)}</p>`;
        html += `<p class="info">Model: ${bezpiecznie(wynik.model)}</p>` + pokazKod(wynik.kod);
        pole.innerHTML = html;
    } catch (e) {
        pole.innerHTML = '<p class="blad">Błąd połączenia z serwerem.</p>';
    } finally {
        przycisk.disabled = false;
    }
}

document.getElementById('pytanie').addEventListener('keypress', e => {
    if (e.key === 'Enter') wyslij();
});
