import os
import sys
import time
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


class GarfieldApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Garfield Archief Downloader & Zoeker")
        self.root.geometry("620x540")
        self.root.resizable(False, False)

        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "GarfieldArchiverGUI/1.1"})
        self.rate_lock = threading.Lock()
        self.laatste_start = 0.0
        self.bezig = False
        self.stop_gevraagd = False

        # Detecteer juiste basismap (werkt zowel als .py en als PyInstaller .exe)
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

        self.bouw_interface()

    def bouw_interface(self):
        pad = {"padx": 10, "pady": 5}

        # --- 1. Map en kwaliteit ---
        frame_map = ttk.LabelFrame(self.root, text="1. Opslagmap & Kwaliteit")
        frame_map.pack(fill="x", **pad)

        ttk.Entry(frame_map, textvariable=self.doelmap_var, width=52).grid(
            row=0, column=0, padx=6, pady=6
        )
        ttk.Button(frame_map, text="Bladeren...", command=self.kies_map).grid(
            row=0, column=1, padx=4, pady=6
        )

        ttk.Label(frame_map, text="Kwaliteit:").grid(
            row=1, column=0, sticky="w", padx=6, pady=4
        )
        kwaliteit_frame = ttk.Frame(frame_map)
        kwaliteit_frame.grid(row=1, column=0, sticky="w", padx=65, pady=4)
        ttk.Radiobutton(
            kwaliteit_frame,
            text="SD (Origineel)",
            variable=self.kwaliteit_var,
            value="sd",
        ).pack(side="left", padx=5)
        ttk.Radiobutton(
            kwaliteit_frame,
            text="HD (Opgeschaald)",
            variable=self.kwaliteit_var,
            value="hd",
        ).pack(side="left", padx=5)

        # --- 2. Downloaden ---
        frame_dl = ttk.LabelFrame(
            self.root, text="2. Strips Downloaden (YYYY of YYYY-MM-DD)"
        )
        frame_dl.pack(fill="x", **pad)

        ttk.Label(frame_dl, text="Van:").grid(
            row=0, column=0, padx=6, pady=6, sticky="w"
        )
        ttk.Entry(frame_dl, textvariable=self.start_var, width=14).grid(
            row=0, column=1, padx=4, pady=6
        )

        ttk.Label(frame_dl, text="Tot en met:").grid(
            row=0, column=2, padx=6, pady=6, sticky="w"
        )
        ttk.Entry(frame_dl, textvariable=self.eind_var, width=14).grid(
            row=0, column=3, padx=4, pady=6
        )

        self.btn_start = ttk.Button(
            frame_dl, text="Start Download", command=self.start_download_thread
        )
        self.btn_start.grid(row=0, column=4, padx=6, pady=6)

        self.btn_stop = ttk.Button(
            frame_dl, text="Stop", command=self.stop_download, state="disabled"
        )
        self.btn_stop.grid(row=0, column=5, padx=4, pady=6)

        # Snelknoppen
        snel_frame = ttk.Frame(frame_dl)
        snel_frame.grid(row=1, column=0, columnspan=6, sticky="w", padx=6, pady=4)
        ttk.Button(
            snel_frame, text="Huidige maand", command=self.zet_huidige_maand
        ).pack(side="left", padx=2)
        ttk.Button(snel_frame, text="Vandaag", command=self.zet_vandaag).pack(
            side="left", padx=2
        )
        ttk.Button(
            snel_frame, text="Afgelopen jaar", command=self.zet_vorig_jaar
        ).pack(side="left", padx=2)

        self.progress = ttk.Progressbar(
            frame_dl, orient="horizontal", mode="determinate"
        )
        self.progress.grid(row=2, column=0, columnspan=6, sticky="ew", padx=6, pady=6)

        # --- 3. Zoeken ---
        frame_zoek = ttk.LabelFrame(
            self.root, text="3. Zoeken op scène of tekst (Engels)"
        )
        frame_zoek.pack(fill="x", **pad)

        ttk.Entry(frame_zoek, textvariable=self.zoek_var, width=42).grid(
            row=0, column=0, padx=6, pady=6
        )
        ttk.Label(frame_zoek, text="Max:").grid(row=0, column=1, padx=2)
        ttk.Entry(frame_zoek, textvariable=self.limiet_var, width=4).grid(
            row=0, column=2, padx=2
        )
        ttk.Button(frame_zoek, text="Zoeken", command=self.start_zoek_thread).grid(
            row=0, column=3, padx=6, pady=6
        )

        # --- 4. Logvenster ---
        frame_log = ttk.LabelFrame(self.root, text="Status & Zoekresultaten")
        frame_log.pack(fill="both", expand=True, **pad)

        self.log_text = tk.Text(
            frame_log, height=12, state="disabled", wrap="word", font=("Consolas", 9)
        )
        scrollbar = ttk.Scrollbar(frame_log, command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=scrollbar.set)
        self.log_text.pack(side="left", fill="both", expand=True, padx=4, pady=4)
        scrollbar.pack(side="right", fill="y")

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
        self.log("[INFO] Stoppen aangevraagd, lopende downloads worden afgerond...")

    def start_download_thread(self):
        if self.bezig:
            return
        try:
            s_in = self.parse_datum(self.start_var.get(), False)
            e_in = self.parse_datum(self.eind_var.get(), True)
        except ValueError:
            messagebox.showerror(
                "Ongeldige datum",
                "Gebruik het formaat YYYY (bijv. 2026) of YYYY-MM-DD (bijv. 2026-12-18).",
            )
            return

        start_d = max(s_in, ARCHIEF_START)
        eind_d = min(e_in, VANDAAG)
        if start_d > eind_d:
            messagebox.showinfo(
                "Geen bereik", f"Kies een datum tussen 1978-06-19 en {VANDAAG}."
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
            f"Bereik {start_d} t/m {eind_d}: {totaal} nieuwe strips te downloaden..."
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
                            self.log("[OK] Strip van vandaag")
                        else:
                            self.log(f"[OK] {jaar_str}/{datum_str}.webp")
                        break
                    elif resp.status_code == 429:
                        wacht = int(resp.headers.get("Retry-After", 3))
                        self.log(f"[RATE LIMIT] Wacht {wacht}s...")
                        time.sleep(wacht)
                    elif resp.status_code == 404:
                        self.log(f"[NIET GEVONDEN] {datum_str}")
                        break
                    else:
                        self.log(f"[FOUT {resp.status_code}] {datum_str}")
                        break
                except requests.RequestException:
                    time.sleep(2)

            with teller_lock:
                klaar_teller += 1
                val = klaar_teller
                self.root.after(0, lambda: self.progress.configure(value=val))

        with ThreadPoolExecutor(max_workers=6) as executor:
            executor.map(download_dag, alle_datums)

        self.log("Klaar!" if not self.stop_gevraagd else "Gestopt.")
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
        self.log(f"Zoeken naar '{zoektekst}' (max {limiet} resultaten)...\n")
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
                    self.log("Geen strips gevonden.")
                else:
                    for i, item in enumerate(resultaten, 1):
                        datum = item.get("date", "onbekend")
                        score = round(item.get("similarity", 0) * 100, 1)
                        pad = os.path.join(doelmap, datum[:4], f"{datum}.webp")
                        status = (
                            "op schijf/USB"
                            if os.path.exists(pad)
                            else "niet lokaal"
                        )
                        self.log(f"{i:2d}. {datum}  (match: {score}%)  [{status}]")
            elif resp.status_code == 429:
                self.log(
                    "[RATE LIMIT] Wacht even en probeer opnieuw (limiet: 1 zoekopdracht/sec)."
                )
            else:
                self.log(f"[FOUT {resp.status_code}] {resp.text}")
        except requests.RequestException as e:
            self.log(f"[VERBINDINGSFOUT] {e}")


if __name__ == "__main__":
    root = tk.Tk()
    app = GarfieldApp(root)
    root.mainloop()
