import sqlite3
import os
import io
from datetime import date
from flask import Flask, render_template, request, flash, redirect, url_for, send_file # type: ignore

DB_POLKU = os.path.join(os.path.dirname(os.path.abspath(__file__)), "viitteet.db")
nykyinen_vuosi = date.today().year

def alusta_tietokanta():
    conn = sqlite3.connect(DB_POLKU)
    try:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS viitteet (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    citation_key TEXT NOT NULL,
                    author TEXT NOT NULL,
                    title TEXT NOT NULL,
                    year INTEGER NOT NULL,
                    reference_type TEXT NOT NULL,
                    url TEXT,
                    publisher TEXT,
                    journal TEXT,
                    pages TEXT,
                    note TEXT
                )
                """
            )

            columns = [
                "url",
                "publisher",
                "journal",
                "pages",
                "note"
            ]

            existing_columns = [
                row[1] for row in
                conn.execute("PRAGMA table_info(viitteet)").fetchall()
            ]

            for column in columns:
                if column not in existing_columns:
                    conn.execute(
                        f"ALTER TABLE viitteet ADD COLUMN {column} TEXT DEFAULT ''"
                    )
    finally:
        conn.close()

app = Flask(__name__)
alusta_tietokanta()
app.secret_key = "avain"

@app.route("/", methods =["GET", "POST"])
def index():
    return render_template("index.html")

@app.route("/viitteet", methods =["GET", "POST"])
def lisaa_viite():
    if request.method == "POST":
        citation_key = request.form.get("citation_key", "").strip()
        author = request.form.get("author", "").strip()
        title = request.form.get("title", "").strip()
        year = request.form.get("year", "").strip()
        reference_type = request.form.get("type", "").strip()

        url = request.form.get("url","").strip()
        publisher = request.form.get("publisher","").strip()
        journal = request.form.get("journal","").strip()
        pages = request.form.get("pages","").strip()
        note = request.form.get("note","").strip()

        if not citation_key or not author or not title or not year or not reference_type:
            flash("Kaikki kentät on täytettävä!")
            return redirect(url_for("index", id=id))

        if not year.isdecimal():
            flash("Vuosiluvun on oltava numero!")
            return redirect(url_for("index", id=id))

        if int(year) > date.today().year or int(year) < 1:
            flash("Virheellinen vuosiluku!")
            return redirect(url_for("index", id=id))

        if reference_type not in ["Verkkosivu", "Kirja", "Artikkeli", "Muu"]:
            flash("Virheellinen viitetyyppi!")
            return redirect(url_for("index", id=id))

        tallenna_viite(citation_key, author, title, year, reference_type, url, publisher, journal, pages, note)
        flash("viite lisätty")
        return redirect(url_for("index"))
    return render_template("index.html")

def tallenna_viite(citation_key, author, title, year, reference_type, url, publisher, journal, pages, note):
    with sqlite3.connect(DB_POLKU) as conn:
        conn.execute(
            "INSERT INTO viitteet "
            "(citation_key, author, title, year, reference_type, "
            "url, publisher, journal, pages, note) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (citation_key, author, title, int(year), reference_type, url, publisher, journal, pages, note),
        )
    conn.close()

def hae_viitteet():
    alusta_tietokanta()
    conn = sqlite3.connect(DB_POLKU)
    try:
        conn.row_factory = sqlite3.Row
        return conn.execute(
            "SELECT * FROM viitteet ORDER BY id DESC"
        ).fetchall()
    finally:
        conn.close()

@app.route("/viitelista")
def viitelista():
    viitteet = hae_viitteet()
    return render_template("viitelista.html", viitteet=viitteet)

@app.route("/muokkaa/<int:id>", methods=["GET", "POST"])
def muokkaa_viite(id):
    with sqlite3.connect(DB_POLKU) as conn:
        conn.row_factory = sqlite3.Row

        viite = conn.execute(
            "SELECT * FROM viitteet WHERE id = ?",
            (id,)
        ).fetchone()

        if viite is None:
            flash("Viitettä ei löytynyt!")
            return redirect(url_for("viitelista"))

        if request.method == "POST":

            citation_key = request.form.get("citation_key", "").strip()
            author = request.form.get("author", "").strip()
            title = request.form.get("title", "").strip()
            year = request.form.get("year", "").strip()
            reference_type = request.form.get("type", "").strip()

            url = request.form.get("url","").strip()
            publisher = request.form.get("publisher","").strip()
            journal = request.form.get("journal","").strip()
            pages = request.form.get("pages","").strip()
            note = request.form.get("note","").strip()

            if not citation_key or not author or not title or not year or not reference_type:
                flash("Kaikki kentät on täytettävä!")
                return redirect(url_for("muokkaa_viite",id=id))

            if not year.isdecimal():
                flash("Vuosiluvun on oltava numero!")
                return redirect(url_for("muokkaa_viite", id=id))

            if int(year) > date.today().year or int(year) < 1:
                flash("Virheellinen vuosiluku!")
                return redirect(url_for("muokkaa_viite", id=id))

            if reference_type not in ["Verkkosivu", "Kirja", "Artikkeli", "Muu"]:
                flash("Virheellinen viitetyyppi!")
                return redirect(url_for("muokkaa_viite", id=id))
        
            conn.execute("""
                UPDATE viitteet
                SET citation_key = ?,
                    author = ?,
                    title = ?,
                    year = ?,
                    reference_type = ?,
                    url = ?,
                    publisher = ?,
                    journal = ?,
                    pages = ?,
                    note = ?
                WHERE id = ?
            """, (
                citation_key,
                author,
                title,
                int(year),
                reference_type,
                url,
                publisher,
                journal,
                pages,
                note,
                id
            ))

            flash("Viite päivitetty!")
            return redirect(url_for("viitelista"))

    return render_template("muokkaa_viite.html", viite=viite)

@app.route("/poista/<int:id>", methods=["POST"])
def poista_viite(id):

    with sqlite3.connect(DB_POLKU) as conn:

        conn.execute(
            "DELETE FROM viitteet WHERE id = ?",
            (id,)
        )

    flash("Viite poistettu!")

    return redirect(url_for("viitelista"))

def bibtex_escape(arvo):
    merkit = {
        "\\": r"\textbackslash{}",
        "{": r"\textbraceleft{}",
        "}": r"\textbraceright{}",
        "&": r"\&",
        "%": r"\%",
        "#": r"\#",
        "_": r"\_",
        "$": r"\$",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}"
    }

    return "".join(
        merkit.get(merkki,merkki)
        for merkki in str(arvo)
    )

def muotoile_bibtex(viite):
    tyyppi_muunnos = {
        "Verkkosivu": "misc",
        "Kirja": "book",
        "Artikkeli": "article",
        "Muu": "misc"
    }

    bib_tyyppi = tyyppi_muunnos.get(viite["reference_type"], "misc")

    kentat = [
        f" author = {{{bibtex_escape(viite['author'])}}}",
        f" title = {{{bibtex_escape(viite['title'])}}}",
        f" year = {{{bibtex_escape(viite['year'])}}}",
    ]

    for kentta in ["url", "publisher", "journal", "pages", "note"]:
        if viite[kentta]:
            arvo = viite[kentta]

            if kentta != "url":
                arvo = bibtex_escape(arvo)

            kentat.append(f" {kentta} = {{{arvo}}}")

    return f"@{bib_tyyppi}{{{viite['citation_key']},\n" + ",\n".join(kentat) + "\n}\n"

@app.route('/lataa_viitteet')
def lataa_viitteet():
    viitteet = hae_viitteet()

    if not viitteet:
        flash("Ei ladattavia viitteitä!")
        return redirect(url_for("viitelista"))

    rivit = [muotoile_bibtex(viite) for viite in viitteet]
    sisalto = "\n".join(rivit)
    tiedosto = io.BytesIO(sisalto.encode("utf-8"))

    return send_file(tiedosto, as_attachment=True, download_name="viitteet.bib", mimetype="application/x-bibtex")

if __name__ == "__main__":
    alusta_tietokanta()
    app.run(debug=True, host="0.0.0.0", port=5000)
    #app.run(host="0.0.0.0", port=80)
