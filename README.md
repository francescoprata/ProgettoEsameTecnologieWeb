# Sistema C2 Parco Veivoli e Telemetria Meteo-Marina — Nave Trieste 

Applicazione web dinamica sviluppata per l'esame di **Tecnologie Web**. Il sistema simula una console di Comando e Controllo (C2) per il coordinamento delle operazioni di manutenzione, la gestione logistica dei velivoli imbarcati e il monitoraggio meteo-marino in tempo reale.

---

## 1. Obiettivo e Problema Risolto

A bordo di un'unità navale portaerei/portaelicotteri, la pianificazione delle operazioni di volo richiede il costante allineamento tra la **Plancia di Comando **, l'**Officina di Bordo** e i **sensori ambientali**. 

L'applicazione risolve il problema della frammentazione informativa e del rischio operativo attraverso:
* **Centralizzazione dei dati:** Un'unica piattaforma web con persistenza relazionale per monitorare in tempo reale i velivoli pronti al decollo (*Combat Ready*), quelli in rifornimento e quelli in fermo tecnico.
* **Vincoli di sicurezza automatici:** Il backend impedisce di contrassegnare un aeromobile come *"Pronto"* se risultano ancora aperti ticket di manutenzione a suo carico, e aggiorna automaticamente lo stato operativo all'apertura/chiusura delle avarie.
* **Supporto decisionale meteo-marino e geospaziale:** Calcolo automatico dell'agibilità del ponte di volo in base a vento reale (in nodi) e altezza delle onde (in metri), con blocco preventivo delle rotte sulla terraferma o su bassi fondali costieri.

---

## 2. Architettura e Stack Tecnologico

L'applicazione adotta un'architettura **Client-Server a 3 livelli** con approccio **ibrido** (*Server-Side Rendering* per le viste gestionali + *API REST/JSON asincrona* per la telemetria cartografica):

| Livello | Tecnologia | Motivazione della Scelta Architetturale |
| :--- | :--- | :--- |
| **Backend** | **Python 3 + Flask** | Micro-framework leggero che consente il controllo diretto sulle rotte HTTP, sulla validazione dei dati in ingresso e sull'orchestrazione delle chiamate verso API esterne. |
| **Database** | **SQLite 3** | Database relazionale *serverless* ACID-compliant. Scelto al posto di file JSON/CSV o NoSQL per garantire **integrità referenziale** (`FOREIGN KEY` con `ON DELETE CASCADE`) tra velivoli e ticket di manutenzione e vincoli di unicità (`UNIQUE`) sulle matricole. |
| **Frontend** | **HTML5, CSS3, Bootstrap 5, JS (ES6)** | Interfaccia *responsive* progettata in tema scuro navale, con aggiornamento dinamico della mappa tramite `fetch` API senza ricaricamento della pagina. |
| **GIS & API Esterni** | **Leaflet.js, Esri, OpenSeaMap, Open-Meteo** | Stack cartografico e meteorologico open-data che non richiede chiavi API commerciali esposte nel client. |

### Struttura del Progetto
```text
portaerei_web/
├── app.py                  # Backend Flask: rotte CRUD, logica di sicurezza e endpoint /api/meteo
├── init_db.py              # Script di inizializzazione schema SQLite e popolamento dati iniziali
├── portaerei.db            # Database relazionale SQLite
├── requirements.txt        # Dipendenze Python del progetto
├── Nave Trieste — Controllo Veivoli.pdf.pdf       # Lucidi della discussione d'esame
└── templates/              # Template HTML (Jinja2)
    ├── base.html           # Layout comune, navbar tattica e orologio UTC/Zulu
    ├── index.html          # Vista 1: Plancia Operativa (KPI e riepilogo)
    ├── velivoli.html       # Vista 2: Gestione Parco Velivoli (CRUD completo)
    ├── manutenzioni.html   # Vista 3: Officina e Ticket Guasti (CRUD + automatismi)
    └── mappa.html          # Vista 4: Carta Nautica Interattiva e Telemetria Live
```

---

## 3. Approfondimenti Tecnici

* **Orchestrazione API Meteo-Marine:** L'endpoint interno `/api/meteo` interroga tre servizi REST esterni (*Open-Meteo Weather*, *Open-Meteo Marine* e *Copernicus Elevation DEM*), aggrega i dati e valuta le soglie operative del ponte di volo.
* **Validazione Geospaziale a Doppio Livello:** Per compensare la bassa risoluzione della griglia marina (~5–8 km) ed evitare l'effetto *nearest-neighbor snapping* vicino alle coste, il backend verifica preventivamente la quota altimetrica del punto cliccato (risoluzione 90 m) e lo scostamento dalla griglia marina, bloccando le rotte su terraferma o bassi fondali ma consentendo l'avvicinamento nei **corridoi portuali autorizzati** (Limassol e Larnaca).
* **Overlay Tattici Dinamici:** Su mappa *Leaflet*, il sistema commuta tra *Vista Satellitare*, *Batimetrica Navale* e *Radar Tattico (Dark)*, attivando i poligoni delle zone di interdizione costiera (*No-Go Areas*) esclusivamente nella modalità radar.

---

## 4. Istruzioni di Installazione e Avvio

### Prerequisiti
* Python 3.9 o superiore installato sul sistema.
* Connessione Internet attiva (necessaria per il caricamento dei tile cartografici e delle API meteo Open-Meteo).

### Procedura di Avvio Locale
1. **Clonare il repository** e spostarsi nella cartella del progetto:
   ```bash
   git clone [https://github.com/francescoprata/ProgettoEsameTecnologieWeb.git](https://github.com/francescoprata/ProgettoEsameTecnologieWeb.git)
   cd c2-ponte-volo-trieste
   ```
2. **Creare e attivare un ambiente virtuale** (consigliato):
   ```bash
   python -m venv .venv
   # Su Windows:
   .venv\Scripts\activate
   # Su macOS/Linux:
   source .venv/bin/activate
   ```
3. **Installare le dipendenze richieste**:
   ```bash
   pip install -r requirements.txt
   ```
4. **Inizializzare il database SQLite** (genera `portaerei.db` con i dati iniziali):
   ```bash
   python init_db.py
   ```
5. **Avviare l'applicazione web**:
   ```bash
   python app.py
   ```
6. Aprire il browser all'indirizzo: **`http://127.0.0.1:5000`**

---

## 5. Dichiarazione sull'Uso di Strumenti di AI e Progetti Precedenti

### Origine dello Scenario Operativo
Lo scenario geografico iniziale (posizionamento dell'unità navale nel settore a sud dell'isola di Cipro) riprende un contesto operativo già utilizzato dall'autore in una precedente esercitazione didattica. **L'intera applicazione web** (architettura client-server, database relazionale, backend Flask, interfaccia grafica e integrazione con le API meteo-marine/GIS) è stata progettata e sviluppata interamente ex novo per l'esame di Tecnologie Web.

### Dichiarazione uso di AI
Si dichiara che per la realizzazione del presente progetto software ci si è avvalsi dell'ausilio del seguente strumento di Intelligenza Artificiale Generativa:

- **Google Gemini**: utilizzato come supporto didattico per il brainstorming architetturale, la scrittura guidata del codice (backend Flask, query SQL, integrazione Leaflet/Open-Meteo) e la strutturazione della documentazione tecnica.

L'architettura complessiva del sistema, la scelta dei vincoli di dominio (blocchi di sicurezza sul ponte di volo e validazione delle rotte costiere) e l'adattamento funzionale sono frutto dell'elaborazione dell'autore.

L'autore dichiara di aver effettuato personalmente la verifica funzionale e di sicurezza del codice generato, assumendosi la piena e personale responsabilità del progetto presentato.
