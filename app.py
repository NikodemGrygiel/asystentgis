#Serwer Flask: wyświetla stronę i przekazuje pytania do agenta.

from flask import Flask, jsonify, request, send_from_directory

import config
from agent import DANE, zapytaj
from dane import opis_dla_uzytkownika

app = Flask(__name__)


@app.route("/")
def strona_glowna():
    return send_from_directory("static", "index.html")


@app.route("/api/info")
def info():
    # modele, opis dostępnych danych i przykładowe pytania - strona pokazuje je w panelu
    return jsonify({
        "modele": config.MODELE,
        "warstwy": opis_dla_uzytkownika(DANE),
        "przyklady": config.PRZYKLADY,
    })


@app.route("/api/analyze", methods=["POST"])
def analyze():
    dane = request.get_json()
    pytanie = dane.get("prompt", "").strip()
    if not pytanie:
        return jsonify({"status": "blad", "blad": "Pytanie jest puste."})
    return jsonify(zapytaj(pytanie, dane.get("model")))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8080, debug=True)
