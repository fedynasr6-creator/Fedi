"""
main.py — NEMO KPI Analyzer v4.0 — Orange Tunisie Edition
==========================================================
Point d'entrée principal.
Dépendances :
    pip install pandas matplotlib sqlalchemy pillow tkinterweb
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import os
import tempfile
import webbrowser
import matplotlib
matplotlib.use("TkAgg")

# Modules internes
from config       import C, qlabel
from data_layer   import (parse_nemo_csv, extract_kpi_summary, init_db,
                          load_sites_from_db, import_csv_to_db, get_db_stats,
                          parse_gpx)
from map_builder  import build_map_html
from charts       import (kpi_row, render_gauges, render_lte, render_nr, render_perf)

try:
    from tkinterweb import HtmlFrame
    TKWEB_OK = True
except ImportError:
    TKWEB_OK = False


# ─────────────────────────────────────────────────────────────────────────────
# Application principale
# ─────────────────────────────────────────────────────────────────────────────
class NemoKpiAnalyzer:
    def __init__(self, root):
        self.root = root
        self.root.title("NEMO KPI Analyzer v4 — Orange Tunisie")
        self.root.geometry("1800x1000")
        self.root.configure(bg=C["bg"])

        self.raw_data    = {}
        self.kpi_summary = {}
        self.nemo_file   = None
        self._map_tmp    = None
        self.gpx_points  = []
        self.gpx_file    = None

        init_db()
        self.sites_df = load_sites_from_db()

        self._setup_style()
        self._build_ui()

    # ─────────────────────────────────────────────────────────────────────────
    # Style TTK
    # ─────────────────────────────────────────────────────────────────────────
    def _setup_style(self):
        s = ttk.Style()
        s.theme_use("clam")
        s.configure("TNotebook", background=C["bg"], borderwidth=0)
        s.configure("TNotebook.Tab", background=C["frame"], foreground=C["sub"],
                    padding=[16, 7], font=("Segoe UI", 10))
        s.map("TNotebook.Tab",
              background=[("selected", C["card"])],
              foreground=[("selected", C["accent"])])
        s.configure("Treeview", background=C["card"], foreground=C["text"],
                    fieldbackground=C["card"], rowheight=24)
        s.configure("Treeview.Heading", background=C["frame"],
                    foreground=C["accent"], font=("Segoe UI", 10, "bold"))
        s.map("Treeview",
              background=[("selected", C["accent"])],
              foreground=[("selected", "white")])

    # ─────────────────────────────────────────────────────────────────────────
    # Construction de l'UI
    # ─────────────────────────────────────────────────────────────────────────
    def _build_ui(self):
        self._build_header()
        self._build_toolbar()
        self._build_notebook()
        self._build_status()

    def _build_header(self):
        h = tk.Frame(self.root, bg=C["accent"], height=48)
        h.pack(fill=tk.X)
        h.pack_propagate(False)
        tk.Label(h, text="  NEMO KPI ANALYZER",
                 bg=C["accent"], fg="white",
                 font=("Segoe UI", 15, "bold")).pack(side=tk.LEFT, pady=10)
        tk.Label(h, text="Orange Tunisie · Drive Test Intelligence",
                 bg=C["accent"], fg="#ffffff",
                 font=("Segoe UI", 10)).pack(side=tk.LEFT, padx=10, pady=10)
        self.sess_lbl = tk.Label(h, text="", bg=C["accent"], fg="white",
                                 font=("Segoe UI", 9))
        self.sess_lbl.pack(side=tk.RIGHT, padx=16)

    def _build_toolbar(self):
        tb = tk.Frame(self.root, bg=C["frame"], relief=tk.FLAT, bd=0, height=52)
        tb.pack(fill=tk.X)
        tb.pack_propagate(False)

        def sep():
            tk.Frame(tb, bg=C["border"], width=1).pack(
                side=tk.LEFT, fill=tk.Y, pady=8, padx=6)

        def btn(txt, cmd, bg=C["accent"], fg="white", padx=10):
            b = tk.Button(tb, text=txt, command=cmd,
                          bg=bg, fg=fg, relief=tk.FLAT,
                          font=("Segoe UI", 9, "bold"),
                          cursor="hand2", padx=padx, pady=3)
            b.pack(side=tk.LEFT, padx=4, pady=10)

        # NEMO CSV
        tk.Label(tb, text="CSV NEMO :", bg=C["frame"], fg=C["sub"],
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(12, 4), pady=14)
        self.nemo_var = tk.StringVar()
        tk.Entry(tb, textvariable=self.nemo_var, width=38,
                 bg=C["entry"], fg=C["text"], relief=tk.FLAT,
                 font=("Segoe UI", 9),
                 insertbackground=C["text"]).pack(side=tk.LEFT, ipady=4)
        btn("📂", self._browse_nemo, C["border"], C["text"], 8)
        btn("⚡ Charger", self._load_nemo_threaded)
        sep()

        # Sites CSV
        tk.Label(tb, text="CSV Sites :", bg=C["frame"], fg=C["sub"],
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(4, 4))
        self.sites_var = tk.StringVar()
        tk.Entry(tb, textvariable=self.sites_var, width=30,
                 bg=C["entry"], fg=C["text"], relief=tk.FLAT,
                 font=("Segoe UI", 9),
                 insertbackground=C["text"]).pack(side=tk.LEFT, ipady=4)
        btn("📂", self._browse_sites, C["border"], C["text"], 8)
        btn("⬆ Import DB", self._import_sites, C["info"])
        sep()

        # GPX
        tk.Label(tb, text="GPX :", bg=C["frame"], fg=C["sub"],
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(4, 4))
        self.gpx_var = tk.StringVar()
        tk.Entry(tb, textvariable=self.gpx_var, width=26,
                 bg=C["entry"], fg=C["text"], relief=tk.FLAT,
                 font=("Segoe UI", 9),
                 insertbackground=C["text"]).pack(side=tk.LEFT, ipady=4)
        btn("📂", self._browse_gpx, C["border"], C["text"], 8)
        btn("🛣 Charger GPX", self._load_gpx, C["success"])
        sep()

        btn("🗺 Carte", self._open_browser, C["frame"], C["accent"])
        btn("🔄 Reset",  self._reset,        C["frame"], C["sub"])

        self.load_lbl = tk.Label(tb, text="", bg=C["frame"], fg=C["accent"],
                                 font=("Segoe UI", 9))
        self.load_lbl.pack(side=tk.RIGHT, padx=14)

    def _build_notebook(self):
        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill=tk.BOTH, expand=True)
        self._build_tab_dashboard()
        self._build_tab_lte()
        self._build_tab_nr()
        self._build_tab_perf()
        self._build_tab_map()
        self._build_tab_db()
        self._build_tab_raw()
        self._build_tab_notes()

    # ─────────────────────────────────────────────────────────────────────────
    # TAB 1 — Dashboard
    # ─────────────────────────────────────────────────────────────────────────
    def _build_tab_dashboard(self):
        f = tk.Frame(self.nb, bg=C["bg"])
        self.nb.add(f, text="  📊 Dashboard  ")
        self.dash_frame = f
        self._placeholder(f, "⚡  Chargez un fichier CSV NEMO pour afficher le dashboard")

    def _render_dashboard(self):
        for w in self.dash_frame.winfo_children(): w.destroy()
        s = self.kpi_summary
        f = self.dash_frame

        # Barre session
        sess = tk.Frame(f, bg=C["frame"])
        sess.pack(fill=tk.X, padx=10, pady=(8, 4))
        for lbl, val in [
            ("📱 Device",   s.get("device",  "—")),
            ("🔧 Model",    s.get("dev_name","—")),
            ("⏱ Start",    s.get("start",   "—")),
            ("⏹ End",      s.get("end",     "—")),
            ("⌛ Duration", s.get("duration","—")),
        ]:
            col = tk.Frame(sess, bg=C["frame"])
            col.pack(side=tk.LEFT, padx=20, pady=8)
            tk.Label(col, text=lbl, bg=C["frame"], fg=C["sub"],
                     font=("Segoe UI", 8)).pack(anchor="w")
            tk.Label(col, text=str(val), bg=C["frame"], fg=C["text"],
                     font=("Segoe UI", 10, "bold")).pack(anchor="w")

        area = tk.Frame(f, bg=C["bg"])
        area.pack(fill=tk.BOTH, expand=True, padx=10)

        kpi_row(area, "● LTE / 4G", C["lte"], [
            ("RSRP avg", s.get("lte_rsrp_avg"), "dBm", "RSRP",
             f"max {s.get('lte_rsrp_max',0):.1f} / min {s.get('lte_rsrp_min',0):.1f}"),
            ("RSRQ avg", s.get("lte_rsrq_avg"), "dB",  "RSRQ",
             f"max {s.get('lte_rsrq_max',0):.1f} / min {s.get('lte_rsrq_min',0):.1f}"),
            ("SNR avg",  s.get("snr_avg"),       "dB",  "SNR",
             f"max {s.get('snr_max',0):.1f} / min {s.get('snr_min',0):.1f}"),
        ])
        kpi_row(area, "● NR / 5G", C["nr"], [
            ("NR RSRP avg", s.get("nr_rsrp_avg"), "dBm", "NR_RSRP",
             f"max {s.get('nr_rsrp_max',0):.1f} / min {s.get('nr_rsrp_min',0):.1f}"),
            ("NR RSRQ avg", s.get("nr_rsrq_avg"), "dB",  "NR_RSRQ",
             f"max {s.get('nr_rsrq_max',0):.1f} / min {s.get('nr_rsrq_min',0):.1f}"),
            ("NR SINR avg", s.get("nr_sinr_avg"), "dB",  "NR_SINR",
             f"max {s.get('nr_sinr_max',0):.1f} / min {s.get('nr_sinr_min',0):.1f}"),
        ])
        dl     = s.get("dl_mbps") or 0
        dl_max = s.get("dl_max_mbps") or 0
        http_sr= s.get("http_sr") or 0
        conn_t = s.get("http_conn_time") or 0
        kpi_row(area, "● Performances Réseau", C["success"], [
            ("DL Throughput",  dl,      "Mbps", None, f"Pic: {dl_max:.1f} Mbps"),
            ("HTTP Success %", http_sr, "%",    None, f"{int(s.get('http_ok',0))}/{int(s.get('http_conn',0))} connexions"),
            ("Conn. Time",     conn_t,  "ms",   None, "HTTP average"),
        ])

        gauge_f = tk.Frame(area, bg=C["bg"])
        gauge_f.pack(fill=tk.BOTH, expand=True, pady=6)
        render_gauges(gauge_f, self.kpi_summary)

    # ─────────────────────────────────────────────────────────────────────────
    # TAB 2 — Analyse LTE
    # ─────────────────────────────────────────────────────────────────────────
    def _build_tab_lte(self):
        f = tk.Frame(self.nb, bg=C["bg"])
        self.nb.add(f, text="  📶 Analyse LTE  ")
        self.lte_frame = f
        self._placeholder(f, "📶  Chargez un CSV NEMO pour l'analyse LTE")

    def _render_lte(self):
        for w in self.lte_frame.winfo_children(): w.destroy()
        render_lte(self.lte_frame, self.kpi_summary)

    # ─────────────────────────────────────────────────────────────────────────
    # TAB 3 — Analyse NR / 5G
    # ─────────────────────────────────────────────────────────────────────────
    def _build_tab_nr(self):
        f = tk.Frame(self.nb, bg=C["bg"])
        self.nb.add(f, text="  🟣 Analyse NR/5G  ")
        self.nr_frame = f
        self._placeholder(f, "🟣  Chargez un CSV NEMO pour l'analyse NR/5G")

    def _render_nr(self):
        for w in self.nr_frame.winfo_children(): w.destroy()
        render_nr(self.nr_frame, self.kpi_summary)

    # ─────────────────────────────────────────────────────────────────────────
    # TAB 4 — Performances
    # ─────────────────────────────────────────────────────────────────────────
    def _build_tab_perf(self):
        f = tk.Frame(self.nb, bg=C["bg"])
        self.nb.add(f, text="  ⚡ Performances  ")
        self.perf_frame = f
        self._placeholder(f, "⚡  Chargez un CSV NEMO pour l'analyse des performances")

    def _render_perf(self):
        for w in self.perf_frame.winfo_children(): w.destroy()
        render_perf(self.perf_frame, self.kpi_summary)

    # ─────────────────────────────────────────────────────────────────────────
    # TAB 5 — Map
    # ─────────────────────────────────────────────────────────────────────────
    def _build_tab_map(self):
        f = tk.Frame(self.nb, bg=C["bg"])
        self.nb.add(f, text="  🗺 Map  ")

        tb = tk.Frame(f, bg=C["frame"])
        tb.pack(fill=tk.X, padx=4, pady=4)

        tk.Button(tb, text="⟳ Recharger", command=self._reload_map,
                  bg=C["accent"], fg="white", relief=tk.FLAT,
                  font=("Segoe UI", 9, "bold"), cursor="hand2",
                  padx=10).pack(side=tk.LEFT, padx=6, pady=4)
        tk.Button(tb, text="↗ Navigateur", command=self._open_browser,
                  bg=C["frame"], fg=C["text"], relief=tk.FLAT,
                  font=("Segoe UI", 9), cursor="hand2",
                  padx=10).pack(side=tk.LEFT, padx=4)

        tk.Label(tb, text="Région :", bg=C["frame"], fg=C["sub"],
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(16, 4))
        self.region_var = tk.StringVar(value="Toutes")
        reg_cb = ttk.Combobox(tb, textvariable=self.region_var, width=14, state="readonly")
        reg_cb["values"] = ["Toutes","Soukra","Ariana","La Marsa",
                             "Tunis","Carthage","Manouba","Ben Arous","Sidi Bou Said"]
        reg_cb.pack(side=tk.LEFT)
        reg_cb.bind("<<ComboboxSelected>>", lambda e: self._reload_map())

        tk.Label(tb, text="Système :", bg=C["frame"], fg=C["sub"],
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=(10, 4))
        self.sys_var = tk.StringVar(value="Tous")
        sys_cb = ttk.Combobox(tb, textvariable=self.sys_var, width=16, state="readonly")
        sys_cb["values"] = ["Tous","LTE","NR_CELL_TDD","NR_CELL_FDD"]
        sys_cb.pack(side=tk.LEFT)
        sys_cb.bind("<<ComboboxSelected>>", lambda e: self._reload_map())

        self.map_lbl = tk.Label(tb, text="Chargez un CSV NEMO",
                                bg=C["frame"], fg=C["sub"], font=("Segoe UI", 9))
        self.map_lbl.pack(side=tk.RIGHT, padx=14)

        if TKWEB_OK:
            self.html_frame = HtmlFrame(f, horizontal_scrollbar="auto")
            self.html_frame.pack(fill=tk.BOTH, expand=True)
        else:
            tk.Label(f,
                     text="⚠  Installez tkinterweb pour la carte intégrée\n"
                          "    pip install tkinterweb\n\n"
                          "    Utilisez ↗ Navigateur pour ouvrir dans Chrome/Firefox",
                     bg=C["bg"], fg=C["sub"],
                     font=("Segoe UI", 12), justify=tk.CENTER).pack(expand=True)

    def _reload_map(self):
        self.map_lbl.config(text="Chargement…")
        self.root.after(100, self._load_map_inline)

    def _load_map_inline(self):
        reg  = self.region_var.get() if hasattr(self, "region_var") else "Toutes"
        sys_ = self.sys_var.get()    if hasattr(self, "sys_var")    else "Tous"
        df   = load_sites_from_db(
            region_filter=reg  if reg  != "Toutes" else None,
            system_filter=sys_ if sys_ != "Tous"   else None
        )
        html = build_map_html(self.kpi_summary, df, gpx_points=self.gpx_points)
        try:
            tmp = tempfile.NamedTemporaryFile(
                delete=False, suffix=".html", mode="w", encoding="utf-8")
            tmp.write(html)
            tmp.close()
            self._map_tmp = tmp.name
            gpx_lbl = f" · GPX {len(self.gpx_points)} pts" if self.gpx_points else ""
            if TKWEB_OK:
                self.html_frame.load_file(self._map_tmp)
                self.map_lbl.config(text=f"✓ Carte chargée — {len(df)} cellules{gpx_lbl}")
            else:
                self.map_lbl.config(text=f"Prête — ↗ Navigateur ({len(df)} cellules{gpx_lbl})")
        except Exception as e:
            self.map_lbl.config(text=f"Erreur: {e}")

    def _open_browser(self):
        reg  = self.region_var.get() if hasattr(self, "region_var") else "Toutes"
        sys_ = self.sys_var.get()    if hasattr(self, "sys_var")    else "Tous"
        df   = load_sites_from_db(
            region_filter=reg  if reg  != "Toutes" else None,
            system_filter=sys_ if sys_ != "Tous"   else None
        )
        html = build_map_html(self.kpi_summary, df, gpx_points=self.gpx_points)
        try:
            tmp = tempfile.NamedTemporaryFile(
                delete=False, suffix=".html", mode="w", encoding="utf-8")
            tmp.write(html)
            tmp.close()
            webbrowser.open(f"file://{os.path.abspath(tmp.name)}")
        except Exception as e:
            messagebox.showerror("Erreur", str(e))

    # ─────────────────────────────────────────────────────────────────────────
    # TAB 6 — Base de données sites
    # ─────────────────────────────────────────────────────────────────────────
    def _build_tab_db(self):
        f = tk.Frame(self.nb, bg=C["bg"])
        self.nb.add(f, text="  🗄 Base Sites  ")

        self.db_stats_frame = tk.Frame(f, bg=C["frame"])
        self.db_stats_frame.pack(fill=tk.X, padx=8, pady=8)

        ctrl = tk.Frame(f, bg=C["frame"])
        ctrl.pack(fill=tk.X, padx=8, pady=(0, 4))
        tk.Label(ctrl, text="🔍 Rechercher :", bg=C["frame"], fg=C["sub"],
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=8)
        self.db_search = tk.StringVar()
        self.db_search.trace_add("write", lambda *_: self._filter_db())
        tk.Entry(ctrl, textvariable=self.db_search, width=30,
                 bg=C["entry"], fg=C["text"], relief=tk.FLAT,
                 font=("Segoe UI", 9),
                 insertbackground=C["text"]).pack(side=tk.LEFT, ipady=3)
        tk.Button(ctrl, text="🔄 Rafraîchir", command=self._load_db_tab,
                  bg=C["accent"], fg="white", relief=tk.FLAT,
                  font=("Segoe UI", 9, "bold"),
                  cursor="hand2", padx=10).pack(side=tk.LEFT, padx=8)

        cols = ("SITE","CELL_ID","LAT","LON","AZI","SYSTEM","PCI","TAC","CID")
        self.db_tree = ttk.Treeview(f, columns=cols, show="headings", height=22)
        widths = {"SITE":100,"CELL_ID":180,"LAT":90,"LON":90,"AZI":60,
                  "SYSTEM":110,"PCI":60,"TAC":70,"CID":90}
        for col in cols:
            self.db_tree.heading(col, text=col)
            self.db_tree.column(col, width=widths.get(col, 80), anchor="center")

        sb = ttk.Scrollbar(f, orient=tk.VERTICAL, command=self.db_tree.yview)
        self.db_tree.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.db_tree.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)
        self._load_db_tab()

    def _load_db_tab(self):
        for w in self.db_stats_frame.winfo_children(): w.destroy()
        stats = get_db_stats()
        items = [
            ("Total cellules", str(stats["total"])),
            ("Sites",          str(stats["n_sites"])),
            ("LTE",            str(stats["systems"].get("LTE", 0))),
            ("NR TDD",         str(stats["systems"].get("NR_CELL_TDD", 0))),
            ("NR FDD",         str(stats["systems"].get("NR_CELL_FDD", 0))),
        ]
        for lbl, val in items:
            col = tk.Frame(self.db_stats_frame, bg=C["frame"])
            col.pack(side=tk.LEFT, padx=20, pady=8)
            tk.Label(col, text=lbl, bg=C["frame"], fg=C["sub"],
                     font=("Segoe UI", 8)).pack(anchor="w")
            tk.Label(col, text=val, bg=C["frame"], fg=C["accent"],
                     font=("Segoe UI", 14, "bold")).pack(anchor="w")

        df = load_sites_from_db()
        self._db_all = df
        self._populate_db_tree(df)

    def _populate_db_tree(self, df):
        self.db_tree.delete(*self.db_tree.get_children())
        for _, row in df.iterrows():
            tag = "nr" if "NR" in str(row.get("SYSTEM", "")) else "lte"
            self.db_tree.insert("", tk.END, values=(
                row.get("SITE",""), row.get("CELL_ID",""),
                f"{row.get('LAT',0):.5f}", f"{row.get('LON',0):.5f}",
                row.get("AZI",""), row.get("SYSTEM",""),
                row.get("PCI",""), row.get("TAC",""), row.get("CID",""),
            ), tags=(tag,))
        self.db_tree.tag_configure("nr",  background="#f8f0ff")
        self.db_tree.tag_configure("lte", background="#f0f5ff")

    def _filter_db(self, *_):
        q = self.db_search.get().lower()
        if not hasattr(self, "_db_all"): return
        if not q:
            self._populate_db_tree(self._db_all); return
        mask = self._db_all.apply(
            lambda row: any(q in str(v).lower() for v in row), axis=1)
        self._populate_db_tree(self._db_all[mask])

    # ─────────────────────────────────────────────────────────────────────────
    # TAB 7 — Données brutes NEMO
    # ─────────────────────────────────────────────────────────────────────────
    def _build_tab_raw(self):
        f = tk.Frame(self.nb, bg=C["bg"])
        self.nb.add(f, text="  📋 Données NEMO  ")

        ctrl = tk.Frame(f, bg=C["frame"])
        ctrl.pack(fill=tk.X, padx=8, pady=6)
        tk.Label(ctrl, text="🔍 Rechercher :", bg=C["frame"], fg=C["sub"],
                 font=("Segoe UI", 9)).pack(side=tk.LEFT, padx=8)
        self.raw_search = tk.StringVar()
        self.raw_search.trace_add("write", lambda *_: self._filter_raw())
        tk.Entry(ctrl, textvariable=self.raw_search, width=40,
                 bg=C["entry"], fg=C["text"], relief=tk.FLAT,
                 font=("Segoe UI", 9),
                 insertbackground=C["text"]).pack(side=tk.LEFT, ipady=3)
        self.raw_count_lbl = tk.Label(ctrl, text="", bg=C["frame"], fg=C["sub"],
                                      font=("Segoe UI", 9))
        self.raw_count_lbl.pack(side=tk.RIGHT, padx=14)

        cols = ("Paramètre", "Valeur")
        self.raw_tree = ttk.Treeview(f, columns=cols, show="headings", height=28)
        self.raw_tree.heading("Paramètre", text="Paramètre NEMO")
        self.raw_tree.heading("Valeur",    text="Valeur")
        self.raw_tree.column("Paramètre", width=420)
        self.raw_tree.column("Valeur",    width=200)
        sb = ttk.Scrollbar(f, orient=tk.VERTICAL, command=self.raw_tree.yview)
        self.raw_tree.configure(yscrollcommand=sb.set)
        sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.raw_tree.pack(fill=tk.BOTH, expand=True, padx=8, pady=4)

    def _populate_raw(self):
        self.raw_tree.delete(*self.raw_tree.get_children())
        for k, v in self.raw_data.items():
            vs  = str(v) if v is not None else "N/A"
            tag = "val" if v is not None and vs != "N/A" else "na"
            self.raw_tree.insert("", tk.END, values=(k, vs), tags=(tag,))
        self.raw_tree.tag_configure("val", background=C["card"])
        self.raw_tree.tag_configure("na",  background=C["frame"], foreground=C["sub"])
        self.raw_count_lbl.config(text=f"{len(self.raw_data)} métriques")

    def _filter_raw(self, *_):
        q = self.raw_search.get().lower()
        self.raw_tree.delete(*self.raw_tree.get_children())
        shown = 0
        for k, v in self.raw_data.items():
            vs = str(v) if v is not None else "N/A"
            if q in k.lower() or q in vs.lower():
                tag = "val" if v is not None and vs != "N/A" else "na"
                self.raw_tree.insert("", tk.END, values=(k, vs), tags=(tag,))
                shown += 1
        self.raw_count_lbl.config(text=f"{shown} résultats")

    # ─────────────────────────────────────────────────────────────────────────
    # TAB 8 — Notes
    # ─────────────────────────────────────────────────────────────────────────
    def _build_tab_notes(self):
        f = tk.Frame(self.nb, bg=C["bg"])
        self.nb.add(f, text="  📝 Notes  ")
        tk.Label(f, text="Notes de session :", bg=C["bg"], fg=C["accent"],
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=12, pady=8)
        self.notes_text = tk.Text(f, bg=C["card"], fg=C["text"],
                                  font=("Segoe UI", 10), relief=tk.FLAT,
                                  insertbackground=C["text"], padx=10, pady=10)
        self.notes_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=4)
        tk.Button(f, text="💾 Sauvegarder", command=self._save_notes,
                  bg=C["success"], fg="white", relief=tk.FLAT,
                  font=("Segoe UI", 9, "bold"),
                  cursor="hand2", padx=14).pack(pady=8)

    def _save_notes(self):
        text = self.notes_text.get("1.0", tk.END).strip()
        if not text:
            messagebox.showinfo("Notes", "Aucune note à sauvegarder."); return
        path = filedialog.asksaveasfilename(
            defaultextension=".txt", filetypes=[("Text Files", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(f"Session : {self.kpi_summary.get('start','—')}\n")
                f.write(text)
            self.status.config(text="Notes sauvegardées ✓")

    # ─────────────────────────────────────────────────────────────────────────
    # Status bar
    # ─────────────────────────────────────────────────────────────────────────
    def _build_status(self):
        bar = tk.Frame(self.root, bg=C["frame"], height=26)
        bar.pack(fill=tk.X, side=tk.BOTTOM)
        bar.pack_propagate(False)
        self.status = tk.Label(bar, text="Prêt — DB chargée ✓",
                               bg=C["frame"], fg=C["sub"], font=("Segoe UI", 8))
        self.status.pack(side=tk.LEFT, padx=12, pady=4)
        tk.Label(bar, text="Orange Tunisie · NEMO KPI Analyzer v4.0",
                 bg=C["frame"], fg=C["border"],
                 font=("Segoe UI", 8)).pack(side=tk.RIGHT, padx=12)

    # ─────────────────────────────────────────────────────────────────────────
    # Helpers
    # ─────────────────────────────────────────────────────────────────────────
    def _placeholder(self, parent, msg):
        tk.Label(parent, text=msg, bg=C["bg"], fg=C["sub"],
                 font=("Segoe UI", 13)).pack(expand=True)

    def _refresh_all(self):
        self._render_dashboard()
        self._render_lte()
        self._render_nr()
        self._render_perf()
        self._populate_raw()
        self._load_map_inline()

    def _reset(self):
        self.raw_data    = {}
        self.kpi_summary = {}
        self.nemo_file   = None
        self.nemo_var.set("")
        for frm in [self.dash_frame, self.lte_frame, self.nr_frame, self.perf_frame]:
            for w in frm.winfo_children(): w.destroy()
        msgs = {
            self.dash_frame: "⚡  Chargez un CSV NEMO",
            self.lte_frame:  "📶  Analyse LTE",
            self.nr_frame:   "🟣  Analyse NR/5G",
            self.perf_frame: "⚡  Performances",
        }
        for frm, msg in msgs.items():
            self._placeholder(frm, msg)
        self.raw_tree.delete(*self.raw_tree.get_children())
        self.status.config(text="Réinitialisé")
        self.sess_lbl.config(text="")

    # ─────────────────────────────────────────────────────────────────────────
    # Fichiers
    # ─────────────────────────────────────────────────────────────────────────
    def _browse_nemo(self):
        p = filedialog.askopenfilename(
            title="CSV NEMO Handy", filetypes=[("CSV","*.csv"),("Tous","*.*")])
        if p: self.nemo_var.set(p)

    def _browse_sites(self):
        p = filedialog.askopenfilename(
            title="CSV Sites OTN_4G_FDD", filetypes=[("CSV","*.csv"),("Tous","*.*")])
        if p: self.sites_var.set(p)

    def _browse_gpx(self):
        p = filedialog.askopenfilename(
            title="Fichier GPX", filetypes=[("GPX","*.gpx"),("Tous","*.*")])
        if p: self.gpx_var.set(p)

    def _load_gpx(self):
        path = self.gpx_var.get().strip()
        if not path or not os.path.isfile(path):
            messagebox.showerror("Erreur GPX", "Fichier GPX introuvable."); return
        try:
            self.load_lbl.config(text="⏳ Lecture GPX…")
            self.root.update_idletasks()
            self.gpx_points = parse_gpx(path)
            self.gpx_file   = path
            n = len(self.gpx_points)
            self.load_lbl.config(text=f"✓ GPX : {n} pts")
            self.status.config(text=f"🛣 GPX chargé : {os.path.basename(path)} — {n} points")
            self._reload_map()
        except Exception as e:
            messagebox.showerror("Erreur GPX", str(e))
            self.load_lbl.config(text="")

    def _load_nemo_threaded(self):
        threading.Thread(target=self._load_nemo, daemon=True).start()

    def _load_nemo(self):
        path = self.nemo_var.get().strip()
        if not path or not os.path.isfile(path):
            self.root.after(0, lambda: messagebox.showerror("Erreur","Fichier NEMO introuvable."))
            return
        self.root.after(0, lambda: self.load_lbl.config(text="⏳ Lecture CSV…"))
        try:
            self.raw_data    = parse_nemo_csv(path)
            self.kpi_summary = extract_kpi_summary(self.raw_data)
            self.nemo_file   = path
            fname = os.path.basename(path)
            sess  = (f"📁 {fname}  |  "
                     f"{self.kpi_summary.get('start','—')} → "
                     f"{self.kpi_summary.get('end','—')}")
            self.root.after(0, self._refresh_all)
            self.root.after(0, lambda: self.sess_lbl.config(text=sess))
            self.root.after(0, lambda: self.status.config(
                text=f"✓ {fname} — {len(self.raw_data)} métriques chargées"))
            self.root.after(0, lambda: self.load_lbl.config(text=""))
        except Exception as e:
            self.root.after(0, lambda: messagebox.showerror("Erreur", str(e)))
            self.root.after(0, lambda: self.load_lbl.config(text=""))

    def _import_sites(self):
        path = self.sites_var.get().strip()
        if not path or not os.path.isfile(path):
            messagebox.showerror("Erreur","Fichier Sites introuvable."); return
        try:
            n, df = import_csv_to_db(path)
            messagebox.showinfo("Import",
                f"✓ {n} entrées importées depuis {os.path.basename(path)}")
            self._load_db_tab()
            self.status.config(text=f"Sites importés : {n} entrées")
        except Exception as e:
            messagebox.showerror("Erreur import", str(e))


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    app  = NemoKpiAnalyzer(root)
    root.mainloop()
