import sqlite3
import requests
from flask import Flask, render_template, request, redirect, url_for, flash, jsonify

app = Flask(__name__)
app.secret_key = "chiave_segreta_portaerei"


def get_db_connection():
    conn = sqlite3.connect("portaerei.db")
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


# 1. PAGINA PLANCIA (Dashboard)
@app.route("/")
def plancia():
    conn = get_db_connection()
    velivoli = conn.execute("SELECT * FROM velivoli").fetchall()
    manutenzioni_aperte = conn.execute("""
        SELECT m.id, m.descrizione, m.priorita, v.matricola, v.modello
        FROM manutenzioni m
        JOIN velivoli v ON m.velivolo_id = v.id
        WHERE m.risolto = 'No'
    """).fetchall()
    conn.close()

    totale = len(velivoli)
    pronti = sum(1 for v in velivoli if v["stato"] == "Pronto")
    in_manutenzione = sum(1 for v in velivoli if v["stato"] == "In Manutenzione")

    return render_template(
        "index.html",
        velivoli=velivoli,
        manutenzioni=manutenzioni_aperte,
        totale=totale,
        pronti=pronti,
        in_manutenzione=in_manutenzione
    )


# 2. PAGINA PARCO VELIVOLI (Visualizza e Inserisci)
@app.route("/velivoli", methods=["GET", "POST"])
def gestione_velivoli():
    conn = get_db_connection()

    if request.method == "POST":
        matricola = request.form["matricola"].strip().upper()
        modello = request.form["modello"]
        posizione = request.form["posizione"]
        stato = request.form["stato"]
        carburante = int(request.form["carburante"])

        try:
            conn.execute("""
                INSERT INTO velivoli (matricola, modello, posizione, stato, carburante)
                VALUES (?, ?, ?, ?, ?)
            """, (matricola, modello, posizione, stato, carburante))
            conn.commit()
            flash(f"Velivolo {matricola} aggiunto al ponte!", "success")
        except sqlite3.IntegrityError:
            flash(f"Errore: la matricola {matricola} è già presente a bordo.", "danger")

        conn.close()
        return redirect(url_for("gestione_velivoli"))

    velivoli = conn.execute("SELECT * FROM velivoli ORDER BY matricola").fetchall()
    conn.close()
    return render_template("velivoli.html", velivoli=velivoli)


# Modifica assetto velivolo (UPDATE)
@app.route("/velivoli/aggiorna/<int:id>", methods=["POST"])
def aggiorna_velivolo(id):
    posizione = request.form["posizione"]
    stato = request.form["stato"]
    carburante = int(request.form["carburante"])

    conn = get_db_connection()

    guasti_aperti = conn.execute(
        "SELECT COUNT(*) FROM manutenzioni WHERE velivolo_id = ? AND risolto = 'No'",
        (id,)
    ).fetchone()[0]

    if stato == "Pronto" and guasti_aperti > 0:
        flash("Blocco sicurezza: impossibile impostare 'Pronto' con un guasto aperto!", "danger")
        conn.close()
        return redirect(url_for("gestione_velivoli"))

    conn.execute("""
        UPDATE velivoli
        SET posizione = ?, stato = ?, carburante = ?
        WHERE id = ?
    """, (posizione, stato, carburante, id))
    conn.commit()
    conn.close()

    flash("Assetto velivolo aggiornato.", "success")
    return redirect(url_for("gestione_velivoli"))


# Elimina velivolo (DELETE)
@app.route("/velivoli/elimina/<int:id>", methods=["POST"])
def elimina_velivolo(id):
    conn = get_db_connection()
    conn.execute("DELETE FROM velivoli WHERE id = ?", (id,))
    conn.commit()
    conn.close()
    flash("Velivolo rimosso dal registro di bordo.", "warning")
    return redirect(url_for("gestione_velivoli"))


# 3. PAGINA MANUTENZIONI
@app.route("/manutenzioni", methods=["GET", "POST"])
def gestione_manutenzioni():
    conn = get_db_connection()

    if request.method == "POST":
        velivolo_id = int(request.form["velivolo_id"])
        descrizione = request.form["descrizione"]
        priorita = request.form["priorita"]

        conn.execute("""
            INSERT INTO manutenzioni (velivolo_id, descrizione, priorita, risolto)
            VALUES (?, ?, ?, 'No')
        """, (velivolo_id, descrizione, priorita))

        conn.execute(
            "UPDATE velivoli SET stato = 'In Manutenzione' WHERE id = ?",
            (velivolo_id,)
        )
        conn.commit()
        conn.close()
        flash("Ticket aperto: velivolo messo automaticamente 'In Manutenzione'.", "warning")
        return redirect(url_for("gestione_manutenzioni"))

    velivoli = conn.execute("SELECT id, matricola, modello FROM velivoli").fetchall()
    tickets = conn.execute("""
        SELECT m.*, v.matricola, v.modello
        FROM manutenzioni m
        JOIN velivoli v ON m.velivolo_id = v.id
        ORDER BY m.risolto ASC, m.id DESC
    """).fetchall()
    conn.close()
    return render_template("manutenzioni.html", tickets=tickets, velivoli=velivoli)


# Chiudi ticket manutenzione
@app.route("/manutenzioni/chiudi/<int:id>", methods=["POST"])
def chiudi_manutenzione(id):
    conn = get_db_connection()
    ticket = conn.execute("SELECT velivolo_id FROM manutenzioni WHERE id = ?", (id,)).fetchone()

    if ticket:
        velivolo_id = ticket["velivolo_id"]
        conn.execute("UPDATE manutenzioni SET risolto = 'Sì' WHERE id = ?", (id,))

        altri_guasti = conn.execute(
            "SELECT COUNT(*) FROM manutenzioni WHERE velivolo_id = ? AND risolto = 'No'",
            (velivolo_id,)
        ).fetchone()[0]

        if altri_guasti == 0:
            conn.execute("UPDATE velivoli SET stato = 'Pronto' WHERE id = ?", (velivolo_id,))

        conn.commit()
        flash("Intervento completato e ticket chiuso.", "success")

    conn.close()
    return redirect(url_for("gestione_manutenzioni"))


# 4. PAGINA MAPPA NAUTICA & METEO (Posizione iniziale: Sud di Cipro)
@app.route("/mappa")
def mappa_meteo():
    lat_cipro_sud = 34.1500
    lon_cipro_sud = 33.2000
    return render_template("mappa.html", lat=lat_cipro_sud, lon=lon_cipro_sud)


# API INTERNA: Controllo geospaziale (Terraferma, Corridoi Portuali, Bassi Fondali) + Meteo
@app.route("/api/meteo")
def api_meteo():
    lat = request.args.get("lat", 34.1500, type=float)
    lon = request.args.get("lon", 33.2000, type=float)

    try:
        # 1. Controllo Altimetrico ad alta risoluzione (90m): impedisce sempre di salire a terra
        elev_res = requests.get(
            "https://api.open-meteo.com/v1/elevation",
            params={"latitude": lat, "longitude": lon},
            timeout=5
        ).json()

        quota = elev_res.get("elevation", [0])[0]

        if quota is not None and quota > 0:
            return jsonify({
                "in_mare": False,
                "messaggio": f"ROTTA ANNULLATA: Terraferma rilevata (quota {quota:.0f} m s.l.m. a {lat:.4f}° N, {lon:.4f}° E)."
            })

        # 2. Verifica se siamo in un Corridoio di Approccio Portuale autorizzato (Limassol o Larnaca)
        in_porto_limassol = abs(lat - 34.638) < 0.025 and abs(lon - 33.055) < 0.028
        in_porto_larnaca = abs(lat - 34.915) < 0.025 and abs(lon - 33.675) < 0.028
        in_corridoio_porto = in_porto_limassol or in_porto_larnaca

        # 3. Controllo Griglia Marina (bassi fondali costieri)
        mare_res = requests.get(
            "https://marine-api.open-meteo.com/v1/marine",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "wave_height"
            },
            timeout=5
        ).json()

        altezza_onde = mare_res.get("current", {}).get("wave_height", None)
        lat_marina = mare_res.get("latitude", lat)
        lon_marina = mare_res.get("longitude", lon)

        # Se siamo fuori dai corridoi portuali e troppo vicini alla costa, blocca per bassi fondali
        if not in_corridoio_porto:
            if altezza_onde is None or abs(lat - lat_marina) > 0.045 or abs(lon - lon_marina) > 0.045:
                return jsonify({
                    "in_mare": False,
                    "messaggio": f"ROTTA ANNULLATA: Zona di interdizione costiera / Bassi fondali ({lat:.4f}° N, {lon:.4f}° E)."
                })

        # 4. Scarichiamo vento e temperatura dal satellite meteo
        meteo_res = requests.get(
            "https://api.open-meteo.com/v1/forecast",
            params={
                "latitude": lat,
                "longitude": lon,
                "current": "wind_speed_10m,wind_direction_10m,temperature_2m",
                "wind_speed_unit": "kn"
            },
            timeout=5
        ).json()

        vento_nodi = meteo_res.get("current", {}).get("wind_speed_10m", 0)
        direzione_vento = meteo_res.get("current", {}).get("wind_direction_10m", 0)
        temperatura = meteo_res.get("current", {}).get("temperature_2m", 0)
        onde_valore = altezza_onde if altezza_onde is not None else 0.2

        # Valutazione operativa ponte di volo
        if in_corridoio_porto:
            nome_porto = "LIMASSOL" if in_porto_limassol else "LARNACA"
            stato_ponte = f"AVVICINAMENTO PORTUALE ({nome_porto}) — Operazioni di volo sospese in manovra"
            colore = "info"
        elif onde_valore > 3.5 or vento_nodi > 35:
            stato_ponte = "OPERAZIONI VOLO SOSPESE (Mare grosso / Vento oltre limite)"
            colore = "danger"
        elif onde_valore > 2.0 or vento_nodi > 25:
            stato_ponte = "OPERAZIONI CON CAUTELA (Beccheggio ponte moderato)"
            colore = "warning"
        else:
            stato_ponte = "PONTE DI VOLO OPERATIVO (Condizioni favorevoli)"
            colore = "success"

        return jsonify({
            "in_mare": True,
            "vento_nodi": vento_nodi,
            "direzione_vento": direzione_vento,
            "temperatura": temperatura,
            "altezza_onde": f"{onde_valore} m",
            "stato_ponte": stato_ponte,
            "colore": colore
        })

    except Exception as e:
        return jsonify({"errore": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)