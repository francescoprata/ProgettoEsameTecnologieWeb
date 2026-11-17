import sqlite3

# 1. Ci colleghiamo al file del database (se non esiste, Python lo crea in automatico)
conn = sqlite3.connect("portaerei.db")
cursor = conn.cursor()

# Attiviamo il controllo sulle relazioni tra tabelle
cursor.execute("PRAGMA foreign_keys = ON;")

# 2. Creiamo la Tabella 1: VELIVOLI
cursor.execute("""
CREATE TABLE IF NOT EXISTS velivoli (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    matricola TEXT NOT NULL UNIQUE,
    modello TEXT NOT NULL,
    posizione TEXT NOT NULL,
    stato TEXT NOT NULL,
    carburante INTEGER NOT NULL
);
""")

# 3. Creiamo la Tabella 2: MANUTENZIONI (collegata a velivoli tramite velivolo_id)
cursor.execute("""
CREATE TABLE IF NOT EXISTS manutenzioni (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    velivolo_id INTEGER NOT NULL,
    descrizione TEXT NOT NULL,
    priorita TEXT NOT NULL,
    risolto TEXT NOT NULL DEFAULT 'No',
    FOREIGN KEY (velivolo_id) REFERENCES velivoli (id) ON DELETE CASCADE
);
""")

# 4. Inseriamo dati di partenza solo se la tabella è ancora vuota
cursor.execute("SELECT COUNT(*) FROM velivoli")
if cursor.fetchone()[0] == 0:
    velivoli_iniziali = [
        ("MM-7451", "F-35B Lightning II", "Ponte di Volo", "Pronto", 100),
        ("MM-7452", "F-35B Lightning II", "Hangar", "In Manutenzione", 45),
        ("MM-7218", "AV-8B Harrier II", "Ponte di Volo", "Rifornimento", 30),
        ("MM-8104", "EH-101 Merlin", "Ponte di Volo", "Pronto", 90),
    ]
    cursor.executemany("""
        INSERT INTO velivoli (matricola, modello, posizione, stato, carburante)
        VALUES (?, ?, ?, ?, ?)
    """, velivoli_iniziali)

    # Inseriamo un guasto di esempio collegato al velivolo 2 (MM-7452)
    cursor.execute("""
        INSERT INTO manutenzioni (velivolo_id, descrizione, priorita, risolto)
        VALUES (2, 'Controllo sensore idraulico carrello anteriore', 'Alta', 'No')
    """)

# 5. Salviamo le modifiche e chiudiamo
conn.commit()
conn.close()
print("Database 'portaerei.db' creato con successo!")