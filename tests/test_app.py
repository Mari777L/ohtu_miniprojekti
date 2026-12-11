from unittest.mock import patch
import pytest
from ohtu_miniprojekti.app import app
import ohtu_miniprojekti.app as application
from ohtu_miniprojekti.app import muotoile_bibtex
import sqlite3
import tempfile
import os

@pytest.fixture
def test_db():
    db_fd, db_path = tempfile.mkstemp()
    
    vanha_db = application.DB_POLKU
    
    application.DB_POLKU = db_path
    application.alusta_tietokanta()
    
    yield db_path
    
    application.DB_POLKU = vanha_db
    
    os.close(db_fd)
    os.unlink(db_path)

@pytest.fixture
def client(test_db):
    app.config["TESTING"] = True
    
    with app.test_client() as client:
        yield client

    

def test_etusivu_latautuu(client):
    response = client.get("/")
    assert response.status_code == 200

def test_viitteen_lisaaminen_onnistuu(client):
    with patch("ohtu_miniprojekti.app.tallenna_viite") as mock_tallenna:
        response = client.post(
            "/viitteet",
            data={
                "citation_key": "Martin2008",
                "author": "Robert C. Martin",
                "title": "Clean Code",
                "year": "2008",
                "type": "Kirja",
            },
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert "viite lisätty".encode("utf-8") in response.data
        mock_tallenna.assert_called_once_with(
            "Martin2008", "Robert C. Martin", "Clean Code", "2008", "Kirja", "", "", "", "", "",
        )

def test_tyhja_kentta_ei_tallenna_viitetta(client):
    with patch("ohtu_miniprojekti.app.tallenna_viite") as mock_tallenna:
        response = client.post(
            "/viitteet",
            data={
                "author": "   ",
                "title": "Clean Code",
                "year": "2008",
                "type": "Kirja",
            },
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert "Kaikki kentät on täytettävä!".encode("utf-8") in response.data
        mock_tallenna.assert_not_called()

def test_virheellinen_vuosi_ei_tallenna_viitetta(client):
    with patch("ohtu_miniprojekti.app.tallenna_viite") as mock_tallenna:
        response = client.post(
            "/viitteet",
            data={
                "citation_key": "Martin2008",
                "author": "Robert C. Martin",
                "title": "Clean Code",
                "year": "kissa",
                "type": "Kirja",
            },
            follow_redirects=True,
        )
        assert response.status_code == 200
        assert "Vuosiluvun on oltava numero!".encode("utf-8") in response.data
        mock_tallenna.assert_not_called()

def test_viitteen_muokkaaminen_onnistuu(client, test_db):

    with sqlite3.connect(test_db) as conn:
        conn.execute("""
            INSERT INTO viitteet
            (citation_key,author, title, year, reference_type)
            VALUES (?, ?, ?, ?, ?)
        """, (
            "Vanha",
            "Vanha author",
            "Vanha title",
            2000,
            "Kirja"
        ))
    
        viite_id = conn.execute(
            "SELECT last_insert_rowid()"
        ).fetchone()[0]

    response = client.post(
        f"/muokkaa/{viite_id}",
        data={
            "citation_key": "Martin2008",
            "author": "Robert C. Martin",
            "title": "Clean Code",
            "year": "2008",
            "type": "Kirja",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "Viite päivitetty!".encode("utf-8") in response.data

    with sqlite3.connect(test_db) as conn:
        conn.row_factory = sqlite3.Row

        viite = conn.execute(
            "SELECT * FROM viitteet WHERE id = ?",
            (viite_id,)
        ).fetchone()

    assert viite is not None
    assert viite["citation_key"] == "Martin2008"
    assert viite["author"] == "Robert C. Martin"
    assert viite["title"] == "Clean Code"
    assert viite["year"] == 2008
    assert viite["reference_type"] == "Kirja"

def test_viitetta_ei_loydy(client):
    response = client.post(
        "/muokkaa/99",
        data={
            "citation_key": "Martin2008",
            "author": "Robert C. Martin",
            "title": "Clean Code",
            "year": "2008",
            "type": "Kirja",
        },
        follow_redirects=True,  
    )

    assert response.status_code == 200
    assert "Viitettä ei löytynyt!".encode("utf-8") in response.data

def test_viitteen_poistaminen_onnistuu(client, test_db):
    with sqlite3.connect(test_db) as conn:
        conn.execute("""
            INSERT INTO viitteet
            (citation_key, author, title, year, reference_type)
            VALUES (?, ?, ?, ?, ?)
        """, (
            "Poistettava",
            "Testi Tekijä",
            "Testi Otsikko",
            2000,
            "Kirja"
        ))

        viite_id = conn.execute(
            "SELECT last_insert_rowid()"
        ).fetchone()[0]

    response = client.post(
        f"/poista/{viite_id}",
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "Viite poistettu!".encode("utf-8") in response.data

    with sqlite3.connect(test_db) as conn:
        viite = conn.execute(
            "SELECT * FROM viitteet WHERE id = ?",
            (viite_id,)
        ).fetchone()

    assert viite is None

def test_viitelistan_suodatusnakyma_toimii(client, test_db):
    with sqlite3.connect(test_db) as conn:
        conn.execute("""
            INSERT INTO viitteet
            (citation_key, author, title, year, reference_type)
            VALUES (?, ?, ?, ?, ?)
        """, (
            "Pete2019",
            "Pete",
            "Mammutti",
            2019,
            "Verkkosivu"
        ))
        conn.execute("""
            INSERT INTO viitteet
            (citation_key, author, title, year, reference_type)
            VALUES (?, ?, ?, ?, ?)
        """, (
            "Maija2023",
            "Maija",
            "Kandiopas",
            2023,
            "Kirja"
        ))

    response = client.get("/viitelista")
    assert response.status_code == 200

    sivu = response.data.decode("utf-8")

    assert "kirjoittajaSuodatus" in sivu
    assert "vuosiSuodatus" in sivu
    assert "tyhjennaSuodatus" in sivu
    assert "tulosMaara" in sivu

    assert 'data-author="Pete"' in sivu
    assert 'data-year="2019"' in sivu
    assert "Verkkosivu" in sivu

    assert 'data-author="Maija"' in sivu
    assert 'data-year="2023"' in sivu
    assert "Kirja" in sivu    

def test_muotoilu_toimii():
    viite = {
        "citation_key": "Martin2008",
        "author": "Robert C. Martin",
        "title": "Clean Code",
        "year": 2008,
        "reference_type": "Kirja",
        "url": "",
        "publisher": "otava",
        "journal": "",
        "pages": "",
        "note": ""
    }

    odotettu = (
        "@book{Martin2008,\n"
        " author = {Robert C. Martin},\n"
        " title = {Clean Code},\n"
        " year = {2008},\n"
        " publisher = {otava}\n"
        "}\n"
    )

    assert muotoile_bibtex(viite) == odotettu

def test_viitteita_ei_ole(client):
    response = client.get(
        "/lataa_viitteet",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert "Ei ladattavia viitteitä!".encode("utf-8") in response.data

def test_viitteiden_lautaus_toimii(client, test_db):
    with sqlite3.connect(test_db) as conn:
        conn.execute("""
            INSERT INTO viitteet
            (citation_key, author, title, year, reference_type)
            VALUES (?, ?, ?, ?, ?)
        """, (
            "Martin2008",
            "Robert C. Martin",
            "Clean Code",
            2008,
            "Kirja"
        ))

    response = client.get("/lataa_viitteet")

    assert response.status_code == 200
    assert response.mimetype == "application/x-bibtex"

def test_muotoilu_erikoismerkeilla():
    viite = {
        "citation_key": "Testi2026",
        "author": "Matti Mäkinen",
        "title": "Research & Development #1",
        "year": 2026,
        "reference_type": "Kirja",
        "url": "",
        "publisher": "Otava",
        "journal": "",
        "pages": "",
        "note": "100% valmis"
    }

    tulos = muotoile_bibtex(viite)

    assert r"title = {Research \& Development \#1}" in tulos
    assert r"note = {100\% valmis}" in tulos
    assert "author = {Matti Meikäläinen}" in tulos