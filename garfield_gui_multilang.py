import os
import sys
import time
import locale
import calendar
import threading
from datetime import date, datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import requests

ARCHIEF_START = date(1978, 6, 19)
VANDAAG = date.today()

VERTALINGEN = {
    "nl": {
        "lang_name": "Nederlands",
        "title": "Garfield Archief Downloader & Zoeker",
        "lang_label": "Taal:",
        "sec_folder": "1. Opslagmap & Kwaliteit",
        "browse": "Bladeren...",
        "quality": "Kwaliteit:",
        "sd": "SD (Origineel)",
        "hd": "HD (Opgeschaald)",
        "sec_download": "2. Strips Downloaden (YYYY of YYYY-MM-DD)",
        "from": "Van:",
        "to": "Tot en met:",
        "start_dl": "Start Download",
        "stop": "Stop",
        "btn_month": "Huidige maand",
        "btn_today": "Vandaag",
        "btn_last_year": "Afgelopen jaar",
        "sec_search": "3. Zoeken op scène of tekst (Engels)",
        "max": "Max:",
        "search_btn": "Zoeken",
        "sec_log": "Status & Zoekresultaten",
        "err_date_title": "Ongeldige datum",
        "err_date_msg": "Gebruik het formaat YYYY (bijv. 2026) of YYYY-MM-DD (bijv. 2026-12-18).",
        "info_range_title": "Geen bereik",
        "info_range_msg": "Kies een datum tussen 1978-06-19 en {today}.",
        "log_stop_req": "[INFO] Stoppen aangevraagd, lopende downloads worden afgerond...",
        "log_dl_start": "Bereik {start} t/m {end}: {total} nieuwe strips te downloaden...",
        "log_today_ok": "[OK] Strip van vandaag",
        "log_rate_limit": "[RATE LIMIT] Wacht {wait}s...",
        "log_not_found": "[NIET GEVONDEN] {date}",
        "log_err": "[FOUT {code}] {date}",
        "log_done": "Klaar!",
        "log_stopped": "Gestopt.",
        "log_searching": "Zoeken naar '{query}' (max {limit} resultaten)...\n",
        "log_no_results": "Geen strips gevonden.",
        "status_local": "op schijf/USB",
        "status_remote": "niet lokaal",
        "log_match": "match",
        "log_search_rate": "[RATE LIMIT] Wacht even en probeer opnieuw (limiet: 1 zoekopdracht/sec).",
        "log_conn_err": "[VERBINDINGSFOUT] {err}",
    },
    "en": {
        "lang_name": "English",
        "title": "Garfield Archive Downloader & Search",
        "lang_label": "Language:",
        "sec_folder": "1. Storage Folder & Quality",
        "browse": "Browse...",
        "quality": "Quality:",
        "sd": "SD (Original)",
        "hd": "HD (Upscaled)",
        "sec_download": "2. Download Comics (YYYY or YYYY-MM-DD)",
        "from": "From:",
        "to": "To:",
        "start_dl": "Start Download",
        "stop": "Stop",
        "btn_month": "Current month",
        "btn_today": "Today",
        "btn_last_year": "Last year",
        "sec_search": "3. Search by scene or text (English)",
        "max": "Max:",
        "search_btn": "Search",
        "sec_log": "Status & Search Results",
        "err_date_title": "Invalid date",
        "err_date_msg": "Use the format YYYY (e.g. 2026) or YYYY-MM-DD (e.g. 2026-12-18).",
        "info_range_title": "Invalid range",
        "info_range_msg": "Choose a date between 1978-06-19 and {today}.",
        "log_stop_req": "[INFO] Stop requested, finishing active downloads...",
        "log_dl_start": "Range {start} to {end}: {total} new strips to download...",
        "log_today_ok": "[OK] Today's strip",
        "log_rate_limit": "[RATE LIMIT] Waiting {wait}s...",
        "log_not_found": "[NOT FOUND] {date}",
        "log_err": "[ERROR {code}] {date}",
        "log_done": "Done!",
        "log_stopped": "Stopped.",
        "log_searching": "Searching for '{query}' (max {limit} results)...\n",
        "log_no_results": "No strips found.",
        "status_local": "on disk/USB",
        "status_remote": "not local",
        "log_match": "match",
        "log_search_rate": "[RATE LIMIT] Please wait and try again (limit: 1 search/sec).",
        "log_conn_err": "[CONNECTION ERROR] {err}",
    },
    "de": {
        "lang_name": "Deutsch",
        "title": "Garfield Archiv Downloader & Suche",
        "lang_label": "Sprache:",
        "sec_folder": "1. Speicherordner & Qualität",
        "browse": "Durchsuchen...",
        "quality": "Qualität:",
        "sd": "SD (Original)",
        "hd": "HD (Hochskaliert)",
        "sec_download": "2. Comics herunterladen (YYYY oder YYYY-MM-DD)",
        "from": "Von:",
        "to": "Bis:",
        "start_dl": "Download starten",
        "stop": "Stopp",
        "btn_month": "Aktueller Monat",
        "btn_today": "Heute",
        "btn_last_year": "Letztes Jahr",
        "sec_search": "3. Nach Szene oder Text suchen (Englisch)",
        "max": "Max:",
        "search_btn": "Suchen",
        "sec_log": "Status & Suchergebnisse",
        "err_date_title": "Ungültiges Datum",
        "err_date_msg": "Bitte Format YYYY (z.B. 2026) oder YYYY-MM-DD (z.B. 2026-12-18) verwenden.",
        "info_range_title": "Ungültiger Bereich",
        "info_range_msg": "Wähle ein Datum zwischen 1978-06-19 und {today}.",
        "log_stop_req": "[INFO] Stopp angefordert, laufende Downloads werden beendet...",
        "log_dl_start": "Zeitraum {start} bis {end}: {total} neue Comics zum Herunterladen...",
        "log_today_ok": "[OK] Heutiger Comic",
        "log_rate_limit": "[RATE LIMIT] Warte {wait}s...",
        "log_not_found": "[NICHT GEFUNDEN] {date}",
        "log_err": "[FEHLER {code}] {date}",
        "log_done": "Fertig!",
        "log_stopped": "Gestoppt.",
        "log_searching": "Suche nach '{query}' (max. {limit} Ergebnisse)...\n",
        "log_no_results": "Keine Comics gefunden.",
        "status_local": "auf Festplatte/USB",
        "status_remote": "nicht lokal",
        "log_match": "Treffer",
        "log_search_rate": "[RATE LIMIT] Bitte kurz warten (Limit: 1 Suche/Sek.).",
        "log_conn_err": "[VERBINDUNGSFEHLER] {err}",
    },
    "fr": {
        "lang_name": "Français",
        "title": "Téléchargeur & Recherche d'Archives Garfield",
        "lang_label": "Langue :",
        "sec_folder": "1. Dossier de stockage & Qualité",
        "browse": "Parcourir...",
        "quality": "Qualité :",
        "sd": "SD (Originale)",
        "hd": "HD (Améliorée)",
        "sec_download": "2. Télécharger les bandes dessinées (YYYY ou YYYY-MM-DD)",
        "from": "Du :",
        "to": "Au :",
        "start_dl": "Démarrer",
        "stop": "Arrêter",
        "btn_month": "Mois en cours",
        "btn_today": "Aujourd'hui",
        "btn_last_year": "L'année dernière",
        "sec_search": "3. Rechercher une scène ou un texte (Anglais)",
        "max": "Max :",
        "search_btn": "Rechercher",
        "sec_log": "Statut & Résultats de recherche",
        "err_date_title": "Date invalide",
        "err_date_msg": "Utilisez le format YYYY (ex. 2026) ou YYYY-MM-DD (ex. 2026-12-18).",
        "info_range_title": "Plage invalide",
        "info_range_msg": "Choisissez une date entre 1978-06-19 et {today}.",
        "log_stop_req": "[INFO] Arrêt demandé, fin des téléchargements en cours...",
        "log_dl_start": "Période {start} au {end} : {total} nouvelles planches à télécharger...",
        "log_today_ok": "[OK] Planche du jour",
        "log_rate_limit": "[LIMITE] Pause de {wait}s...",
        "log_not_found": "[INTROUVABLE] {date}",
        "log_err": "[ERREUR {code}] {date}",
        "log_done": "Terminé !",
        "log_stopped": "Arrêté.",
        "log_searching": "Recherche de '{query}' (max {limit} résultats)...\n",
        "log_no_results": "Aucune planche trouvée.",
        "status_local": "sur disque/USB",
        "status_remote": "non local",
        "log_match": "correspondance",
        "log_search_rate": "[LIMITE] Veuillez patienter (limite : 1 recherche/sec).",
        "log_conn_err": "[ERREUR DE CONNEXION] {err}",
    },
    "es": {
        "lang_name": "Español",
        "title": "Descargador y Buscador de Archivo Garfield",
        "lang_label": "Idioma:",
        "sec_folder": "1. Carpeta de destino y Calidad",
        "browse": "Examinar...",
        "quality": "Calidad:",
        "sd": "SD (Original)",
        "hd": "HD (Mejorada)",
        "sec_download": "2. Descargar tiras (YYYY o YYYY-MM-DD)",
        "from": "Desde:",
        "to": "Hasta:",
        "start_dl": "Iniciar descarga",
        "stop": "Detener",
        "btn_month": "Mes actual",
        "btn_today": "Hoy",
        "btn_last_year": "Año pasado",
        "sec_search": "3. Buscar por escena o texto (Inglés)",
        "max": "Máx:",
        "search_btn": "Buscar",
        "sec_log": "Estado y Resultados de búsqueda",
        "err_date_title": "Fecha no válida",
        "err_date_msg": "Usa el formato YYYY (ej. 2026) o YYYY-MM-DD (ej. 2026-12-18).",
        "info_range_title": "Rango no válido",
        "info_range_msg": "Elige una fecha entre 1978-06-19 y {today}.",
        "log_stop_req": "[INFO] Detención solicitada, finalizando descargas activas...",
        "log_dl_start": "Rango {start} a {end}: {total} tiras nuevas para descargar...",
        "log_today_ok": "[OK] Tira de hoy",
        "log_rate_limit": "[LÍMITE] Esperando {wait}s...",
        "log_not_found": "[NO ENCONTRADO] {date}",
        "log_err": "[ERROR {code}] {date}",
        "log_done": "¡Listo!",
        "log_stopped": "Detenido.",
        "log_searching": "Buscando '{query}' (máx. {limit} resultados)...\n",
        "log_no_results": "No se encontraron tiras.",
        "status_local": "en disco/USB",
        "status_remote": "no local",
        "log_match": "coincidencia",
        "log_search_rate": "[LÍMITE] Espera un momento (límite: 1 búsqueda/seg).",
        "log_conn_err": "[ERROR DE CONEXIÓN] {err}",
    },
}


def detecteer_systeemtaal():
    try:
        sys_lang = locale.getdefaultlocale()[0] or ""
        code = sys_lang.split("_")[0].lower()
        if code in VERTALINGEN:
            return code
    except Exception:
        pass
    return "nl"


class GarfieldApp:
    def __init__(self, root):
        self.root = root
        self.lang = detecteer_systeemtaal()

        self.root.geometry("640x570")
        self.root.resizable(False, False)

        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "GarfieldArchiverGUI/1.2-i18n"})
        self.rate_lock = threading.Lock()
        self.laatste_start = 0.0
        self.bezig = False
        self.stop_gevraagd = False

        if getattr(sys, "frozen", False):
            basis_map = os.path.dirname(os.path.abspath(sys.executable))
        else:
            basis_map = os.path.dirname(os.path.abspath(__file__))

        if os.path.exists(os.path.join(basis_map, "1978")):
            standaard_map = basis_map
        else:
            standaard_map = os.path.join(basis_map, "garfield_strips")

        self.doelmap_var = tk.StringVar(value=standaard_map)
        self.kwaliteit_var = tk.StringVar(value="sd")
        self.start_var = tk.StringVar(value=VANDAAG.strftime("%Y-%m-01"))
        self.eind_var = tk.StringVar(value=VANDAAG.strftime("%Y-%m-%d"))
        self.zoek_var = tk.StringVar()
        self.limiet_var = tk.StringVar(value="15")

        self.lang_names = [VERTALINGEN[k]["lang_name"] for k in VERTALINGEN]
        self.name_to_code = {VERTALINGEN[k]["lang_name"]: k for k in VERTALINGEN}
        self.lang_var = tk.StringVar(value=VERTALINGEN[self.lang]["lang_name"])

        self.bouw_interface()
        self.pas_taal_toe()

    def t(self, key, **kwargs):
        tekst = VERTALINGEN[self.lang].get(key, key)
        return tekst.format(**kwargs) if kwargs else tekst

    def bouw_interface(self):
        pad = {"padx": 10, "pady": 5}

        # --- Top balk met taalselector ---
        top_bar = ttk.Frame(self.root)
        top_bar.pack(fill="x", padx=10, pady=(8, 2))

        self.lbl_lang = ttk.Label(top_bar, text="")
        self.lbl_lang.pack(side="right", padx=(0, 5))

        self.combo_lang = ttk.Combobox(
            top_bar,
            textvariable=self.lang_var,
            values=self.lang_names,
            state="readonly",
            width=14,
        )
        self.combo_lang.pack(side="right")
        self.combo_lang.bind("<<ComboboxSelected>>", self.wissel_taal)

        # --- 1. Map en kwaliteit ---
        self.frame_map = ttk.LabelFrame(self.root, text="")
        self.frame_map.pack(fill="x", **pad)

        ttk.Entry(self.frame_map, textvariable=self.doelmap_var, width=54).grid(
            row=0, column=0, padx=6, pady=6
        )
        self.btn_browse = ttk.Button(
            self.frame_map, text="", command=self.kies_map
        )
        self.btn_browse.grid(row=0, column=1, padx=4, pady=6)

        self.lbl_quality = ttk.Label(self.frame_map, text="")
        self.lbl_quality.grid(row=1, column=0, sticky="w", padx=6, pady=4)

        kwaliteit_frame = ttk.Frame(self.frame_map)
        kwaliteit_frame.grid(row=1, column=0, sticky="w", padx=75, pady=4)
        self.rb_sd = ttk.Radiobutton(
            kwaliteit_frame, text="", variable=self.kwaliteit_var, value="sd"
        )
        self.rb_sd.pack(side="left", padx=5)
        self.rb_hd = ttk.Radiobutton(
            kwaliteit_frame, text="", variable=self.kwaliteit_var, value="hd"
        )
        self.rb_hd.pack(side="left", padx=5)

        # --- 2. Downloaden ---
        self.frame_dl = ttk.LabelFrame(self.root, text="")
        self.frame_dl.pack(fill="x", **pad)

        self.lbl_from = ttk.Label(self.frame_dl, text="")
        self.lbl_from.grid(row=0, column=0, padx=6, pady=6, sticky="w")
        ttk.Entry(self.frame_dl, textvariable=self.start_var, width=13).grid(
            row=0, column=1, padx=4, pady=6
        )

        self.lbl_to = ttk.Label(self.frame_dl, text="")
        self.lbl_to.grid(row=0, column=2, padx=6, pady=6, sticky="w")
        ttk.Entry(self.frame_dl, textvariable=self.eind_var, width=13).grid(
            row=0, column=3, padx=4, pady=6
        )

        self.btn_start = ttk.Button(
            self.frame_dl, text="", command=self.start_download_thread
        )
        self.btn_start.grid(row=0, column=4, padx=6, pady=6)

        self.btn_stop = ttk.Button(
            self.frame_dl, text="", command=self.stop_download, state="disabled"
        )
        self.btn_stop.grid(row=0, column=5, padx=4, pady=6)

        snel_frame = ttk.Frame(self.frame_dl)
        snel_frame.grid(row=1, column=0, columnspan=6, sticky="w", padx=6, pady=4)
        self.btn_month = ttk.Button(
            snel_frame, text="", command=self.zet_huidige_maand
        )
        self.btn_month.pack(side="left", padx=2)
        self.btn_today = ttk.Button(
            snel_frame, text="", command=self.zet_vandaag
        )
        self.btn_today.pack(side="left", padx=2)
        self.btn_last_year = ttk.Button(
            snel_frame, text="", command=self.zet_vorig_jaar
        )
        self.btn_last_year.pack(side="left", padx=2)

        self.progress = ttk.Progressbar(
            self.frame_dl, orient="horizontal", mode="determinate"
        )
        self.progress.grid(row=2, column=0, columnspan=6, sticky="ew", padx=6, pady=6)

        # --- 3. Zoeken ---
        self.frame_zoek = ttk.LabelFrame(self.root, text="")
        self.frame_zoek.pack(fill="x", **pad)

        ttk.Entry(self.frame_zoek, textvariable=self.zoek_var, width=44).grid(
            row=0, column=0, padx=6, pady=6
        )
        self.lbl_max = ttk.Label(self.frame_zoek, text="")
        self.lbl_max.grid(row=0, column=1, padx=2)
        ttk.Entry(self.frame_zoek, textvariable=self.limiet_var, width=4).grid(
            row=0, column=2, padx=2
        )
        self.btn_search = ttk.Button(
            self.frame_zoek, text="", command=self.start_zoek_thread
        )
        self.btn_search.grid(row=0, column=3, padx=6, pady=6)

        # --- 4. Logvenster ---
        self.frame_log = ttk.LabelFrame(self.root, text="")
        self.frame_log.pack(fill="both", expand=True, **pad)

        self.log_text = tk.Text(
            self.frame_log, height=12, state="disabled", wrap="word", font=("Consolas", 9)
        )
        scrollbar = ttk.Scrollbar(self.frame_log, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        scrollbar.pack(side="right", fill="y")

    def wissel_taal(self, _event=None):
        gekozen_naam = self.lang_var.get()
        if gekozen_naam in self.name_to_code:
            self.lang = self.name_to_code[gekozen_naam]
            self.pas_taal_toe()

    def pas_taal_toe(self):
        self.root.title(self.t("title"))
        self.lbl_lang.configure(text=self.t("lang_label"))
        self.frame_map.configure(text=self.t("sec_folder"))
        self.btn_browse.configure(text=self.t("browse"))
        self.lbl_quality.configure(text=self.t("quality"))
        self.rb_sd.configure(text=self.t("sd"))
        self.rb_hd.configure(text=self.t("hd"))
        self.frame_dl.configure(text=self.t("sec_download"))
        self.lbl_from.configure(text=self.t("from"))
        self.lbl_to.configure(text=self.t("to"))
        self.btn_start.configure(text=self.t("start_dl"))
        self.btn_stop.configure(text=self.t("stop"))
        self.btn_month.configure(text=self.t("btn_month"))
        self.btn_today.configure(text=self.t("btn_today"))
        self.btn_last_year.configure(text=self.t("btn_last_year"))
        self.frame_zoek.configure(text=self.t("sec_search"))
        self.lbl_max.configure(text=self.t("max"))
        self.btn_search.configure(text=self.t("search_btn"))
        self.frame_log.configure(text=self.t("sec_log"))

    def log(self, tekst):
        def _append():
            self.log_text.configure(state="normal")
            self.log_text.insert("end", tekst + "\n")
            self.log_text.see("end")
            self.log_text.configure(state="disabled")

        self.root.after(0, _append)

    def wis_log(self):
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        self.log_text.configure(state="disabled")

    def kies_map(self):
        gekozen = filedialog.askdirectory(initialdir=self.doelmap_var.get())
        if gekozen:
            self.doelmap_var.set(gekozen)

    def zet_huidige_maand(self):
        laatste = calendar.monthrange(VANDAAG.year, VANDAAG.month)[1]
        self.start_var.set(date(VANDAAG.year, VANDAAG.month, 1).strftime("%Y-%m-%d"))
        self.eind_var.set(
            date(VANDAAG.year, VANDAAG.month, laatste).strftime("%Y-%m-%d")
        )

    def zet_vandaag(self):
        self.start_var.set(VANDAAG.strftime("%Y-%m-%d"))
        self.eind_var.set(VANDAAG.strftime("%Y-%m-%d"))

    def zet_vorig_jaar(self):
        vorig = VANDAAG.year - 1
        self.start_var.set(f"{vorig}-01-01")
        self.eind_var.set(f"{vorig}-12-31")

    def parse_datum(self, tekst, is_eind=False):
        tekst = tekst.strip()
        if len(tekst) == 4 and tekst.isdigit():
            jaar = int(tekst)
            return date(jaar, 12, 31) if is_eind else date(jaar, 1, 1)
        return datetime.strptime(tekst, "%Y-%m-%d").date()

    def wacht_op_slot(self):
        with self.rate_lock:
            nu = time.monotonic()
            wacht = 0.26 - (nu - self.laatste_start)
            if wacht > 0:
                time.sleep(wacht)
            self.laatste_start = time.monotonic()

    def stop_download(self):
        self.stop_gevraagd = True
        self.log(self.t("log_stop_req"))

    def start_download_thread(self):
        if self.bezig:
            return
        try:
            s_in = self.parse_datum(self.start_var.get(), False)
            e_in = self.parse_datum(self.eind_var.get(), True)
        except ValueError:
            messagebox.showerror(
                self.t("err_date_title"), self.t("err_date_msg")
            )
            return

        start_d = max(s_in, ARCHIEF_START)
        eind_d = min(e_in, VANDAAG)
        if start_d > eind_d:
            messagebox.showinfo(
                self.t("info_range_title"),
                self.t("info_range_msg", today=VANDAAG),
            )
            return

        self.bezig = True
        self.stop_gevraagd = False
        self.btn_start.configure(state="disabled")
        self.btn_stop.configure(state="normal")
        self.wis_log()

        threading.Thread(
            target=self.voer_download_uit, args=(start_d, eind_d), daemon=True
        ).start()

    def voer_download_uit(self, start_d, eind_d):
        doelmap = self.doelmap_var.get()
        kwaliteit = self.kwaliteit_var.get()

        alle_datums = []
        d = start_d
        while d <= eind_d:
            pad = os.path.join(
                doelmap, d.strftime("%Y"), f"{d.strftime('%Y-%m-%d')}.webp"
            )
            if not os.path.exists(pad):
                alle_datums.append(d)
            d += timedelta(days=1)

        totaal = len(alle_datums)
        self.log(
            self.t("log_dl_start", start=start_d, end=eind_d, total=totaal)
        )
        self.root.after(
            0, lambda: self.progress.configure(maximum=max(1, totaal), value=0)
        )

        klaar_teller = 0
        teller_lock = threading.Lock()

        def download_dag(huidige_datum):
            nonlocal klaar_teller
            if self.stop_gevraagd:
                return
            jaar_str = huidige_datum.strftime("%Y")
            datum_str = huidige_datum.strftime("%Y-%m-%d")
            jaar_map = os.path.join(doelmap, jaar_str)
            os.makedirs(jaar_map, exist_ok=True)
            bestandsnaam = os.path.join(jaar_map, f"{datum_str}.webp")

            url = (
                "https:"
                + chr(47) * 2
                + "garfield.land"
                + chr(47)
                + kwaliteit
                + chr(47)
                + datum_str
            )

            while not self.stop_gevraagd:
                self.wacht_op_slot()
                try:
                    resp = self.session.get(url, timeout=10)
                    if resp.status_code == 200:
                        with open(bestandsnaam, "wb") as f:
                            f.write(resp.content)
                        if huidige_datum == VANDAAG:
                            self.log(self.t("log_today_ok"))
                        else:
                            self.log(f"[OK] {jaar_str}/{datum_str}.webp")
                        break
                    elif resp.status_code == 429:
                        wacht = int(resp.headers.get("Retry-After", 3))
                        self.log(self.t("log_rate_limit", wait=wacht))
                        time.sleep(wacht)
                    elif resp.status_code == 404:
                        self.log(self.t("log_not_found", date=datum_str))
                        break
                    else:
                        self.log(
                            self.t("log_err", code=resp.status_code, date=datum_str)
                        )
                        break
                except requests.RequestException:
                    time.sleep(2)

            with teller_lock:
                klaar_teller += 1
                val = klaar_teller
                self.root.after(0, lambda: self.progress.configure(value=val))

        with ThreadPoolExecutor(max_workers=6) as executor:
            executor.map(download_dag, alle_datums)

        self.log(self.t("log_done") if not self.stop_gevraagd else self.t("log_stopped"))
        self.bezig = False
        self.root.after(0, lambda: self.btn_start.configure(state="normal"))
        self.root.after(0, lambda: self.btn_stop.configure(state="disabled"))

    def start_zoek_thread(self):
        zoektekst = self.zoek_var.get().strip()
        if not zoektekst:
            return
        limiet = int(self.limiet_var.get()) if self.limiet_var.get().isdigit() else 15
        limiet = max(1, min(limiet, 50))
        self.wis_log()
        self.log(self.t("log_searching", query=zoektekst, limit=limiet))
        threading.Thread(
            target=self.voer_zoek_uit, args=(zoektekst, limiet), daemon=True
        ).start()

    def voer_zoek_uit(self, zoektekst, limiet):
        doelmap = self.doelmap_var.get()
        url = (
            "https:"
            + chr(47) * 2
            + "garfield.land"
            + chr(47)
            + "search?q="
            + quote(zoektekst)
            + f"&limit={limiet}"
        )
        try:
            resp = self.session.get(url, timeout=15)
            if resp.status_code == 200:
                resultaten = resp.json().get("results", [])
                if not resultaten:
                    self.log(self.t("log_no_results"))
                else:
                    for i, item in enumerate(resultaten, 1):
                        datum = item.get("date", "onbekend")
                        score = round(item.get("similarity", 0) * 100, 1)
                        pad = os.path.join(doelmap, datum[:4], f"{datum}.webp")
                        status = (
                            self.t("status_local")
                            if os.path.exists(pad)
                            else self.t("status_remote")
                        )
                        self.log(
                            f"{i:2d}. {datum}  ({self.t('log_match')}: {score}%)  [{status}]"
                        )
            elif resp.status_code == 429:
                self.log(self.t("log_search_rate"))
            else:
                self.log(self.t("log_err", code=resp.status_code, date=resp.text))
        except requests.RequestException as e:
            self.log(self.t("log_conn_err", err=e))


if __name__ == "__main__":
    root = tk.Tk()
    app = GarfieldApp(root)
    root.mainloop()
