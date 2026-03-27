"""
data_layer.py — NEMO KPI Analyzer
Couche données : parseur NEMO CSV, extraction KPI, base SQLite, parseur GPX
"""

import os
import math
import sqlite3
import xml.etree.ElementTree as ET
import pandas as pd

DB_PATH = "kpi.db"


# ─────────────────────────────────────────────────────────────────────────────
# Parseur NEMO CSV
# ─────────────────────────────────────────────────────────────────────────────
def parse_nemo_csv(filepath):
    data = {}
    try:
        with open(filepath, "r", encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if ";" in line:
                    k, v = line.split(";", 1)
                    k, v = k.strip(), v.strip()
                    try:
                        data[k] = float(v)
                    except:
                        data[k] = v if v not in ("S.O.", "", "N/A") else None
    except Exception as e:
        print(f"NEMO CSV error: {e}")
    return data


def extract_kpi_summary(raw):
    def get(*keys):
        for k in keys:
            v = raw.get(k)
            if v is not None:
                return v
        return None

    s = {}
    s["device"]    = raw.get("Device Label", "—")
    s["dev_name"]  = raw.get("Device Name",  "—")
    s["start"]     = raw.get("Measurement start",    "—")
    s["end"]       = raw.get("Measurement end",      "—")
    s["duration"]  = raw.get("Measurement duration", "—")

    # LTE
    s["lte_rsrp_avg"] = get("RSRP avg", "LTE RSRP avg")
    s["lte_rsrp_max"] = get("RSRP max", "LTE RSRP max")
    s["lte_rsrp_min"] = get("RSRP min", "LTE RSRP min")
    s["lte_rsrq_avg"] = get("RSRQ avg", "LTE RSRQ avg")
    s["lte_rsrq_max"] = get("RSRQ max", "LTE RSRQ max")
    s["lte_rsrq_min"] = get("RSRQ min", "LTE RSRQ min")

    # NR
    s["nr_rsrp_avg"] = get("NR RSRP avg")
    s["nr_rsrp_max"] = get("NR RSRP max")
    s["nr_rsrp_min"] = get("NR RSRP min")
    s["nr_rsrq_avg"] = get("NR RSRQ avg")
    s["nr_rsrq_max"] = get("NR RSRQ max")
    s["nr_rsrq_min"] = get("NR RSRQ min")
    s["nr_sinr_avg"] = get("NR SINR avg")
    s["nr_sinr_max"] = get("NR SINR max")
    s["nr_sinr_min"] = get("NR SINR min")

    # SNR
    s["snr_avg"] = get("SNR avg")
    s["snr_max"] = get("SNR max")
    s["snr_min"] = get("SNR min")

    # Throughput
    dl = get("HTTP transfer downlink tput avg(all)", "App Tput DL avg",
             "FTP transfer downlink tput average(all)")
    s["dl_mbps"]     = dl / 1e6 if isinstance(dl, float) else None
    s["dl_max_mbps"] = (get("App Tput DL max") or 0) / 1e6

    # HTTP
    s["http_sr"]        = get("HTTP transfer success rate", "HTTP connection success rate")
    s["http_conn"]      = get("HTTP connection attempt")
    s["http_ok"]        = get("HTTP connection success")
    s["http_fail"]      = get("HTTP connection failed")
    s["http_drop"]      = get("HTTP connection dropped")
    s["http_conn_time"] = get("HTTP average connection time")
    s["http_prev_time"] = get("HTTP previous connection time")

    # Voice / Video
    s["voice_attempt"] = get("Voice call attempt")
    s["voice_ok"]      = get("Voice call connected")
    s["video_attempt"] = get("Video call attempt")
    s["video_ok"]      = get("Video call connected")

    # Handover
    s["ho_attempt"] = get("Handover attempts")
    s["ho_success"] = get("Handover success")
    s["ho_fail"]    = get("Handover failures")
    s["ho_sr"]      = get("Handover success rate")

    return s


# ─────────────────────────────────────────────────────────────────────────────
# Base de données SQLite
# ─────────────────────────────────────────────────────────────────────────────
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS OTN_4G_FDD (
            SYSTEM TEXT, SITE TEXT, LAT REAL, LON REAL,
            CELL TEXT, CH TEXT, BSIC TEXT,
            CID INTEGER PRIMARY KEY, PCI INTEGER,
            SCR INTEGER, DIR INTEGER, LAC INTEGER, TAC INTEGER
        )
    """)
    # Migration : si CH est encore INTEGER (ancienne DB), recréer la table
    try:
        cur = conn.execute("PRAGMA table_info(OTN_4G_FDD)")
        for row in cur.fetchall():
            if row[1].upper() == "CH" and row[2].upper() == "INTEGER":
                conn.execute("ALTER TABLE OTN_4G_FDD RENAME TO OTN_4G_FDD_old")
                conn.execute("""
                    CREATE TABLE OTN_4G_FDD (
                        SYSTEM TEXT, SITE TEXT, LAT REAL, LON REAL,
                        CELL TEXT, CH TEXT, BSIC TEXT,
                        CID INTEGER PRIMARY KEY, PCI INTEGER,
                        SCR INTEGER, DIR INTEGER, LAC INTEGER, TAC INTEGER
                    )
                """)
                conn.execute("""
                    INSERT INTO OTN_4G_FDD
                    SELECT SYSTEM, SITE, LAT, LON, CELL,
                           CAST(CH AS TEXT), BSIC, CID, PCI, SCR, DIR, LAC, TAC
                    FROM OTN_4G_FDD_old
                """)
                conn.execute("DROP TABLE OTN_4G_FDD_old")
                break
    except Exception:
        pass
    conn.commit()
    conn.close()


def load_sites_from_db(region_filter=None, system_filter=None):
    conn = sqlite3.connect(DB_PATH)
    q = ("SELECT SYSTEM, SITE, LAT, LON, CELL, PCI, DIR AS AZI, CID, TAC "
         "FROM OTN_4G_FDD WHERE LAT IS NOT NULL AND LON IS NOT NULL")
    params = []
    if system_filter and system_filter != "Tous":
        q += " AND SYSTEM=?"
        params.append(system_filter)
    df = pd.read_sql_query(q, conn, params=params)
    conn.close()
    df = df.rename(columns={"CELL": "CELL_ID"})
    df["BAND"]   = "—"
    df["HEIGHT"] = 0
    df["REGION"] = df["SITE"].str[:3]
    return df


def _safe_int(val, default=0):
    """Convertit en int en ignorant NaN et les valeurs NR comme 'N78', 'N3'."""
    if val is None:
        return default
    try:
        import math as _math
        if isinstance(val, float) and _math.isnan(val):
            return default
        return int(float(val))
    except (ValueError, TypeError):
        return default


def _safe_str(val, default=None):
    """Retourne la valeur en str propre, ou default si vide/NaN."""
    if val is None:
        return default
    try:
        import math as _math
        if isinstance(val, float) and _math.isnan(val):
            return default
    except TypeError:
        pass
    s = str(val).strip()
    return s if s not in ("", "nan", "N/A", "S.O.") else default


def _safe_ch(val):
    """
    Colonne CH / EARFCN / bande : peut être un int (ex: 1800) ou
    une bande NR sous forme texte (ex: 'N78', 'N3').
    → stocké en TEXT dans la DB.
    """
    if val is None:
        return None
    try:
        import math as _math
        if isinstance(val, float) and _math.isnan(val):
            return None
    except TypeError:
        pass
    s = str(val).strip()
    return s if s not in ("", "nan") else None


def import_csv_to_db(filepath):
    df = pd.read_csv(filepath, encoding="utf-8-sig")
    cols = [c.upper() for c in df.columns]
    df.columns = cols

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    # CH est désormais TEXT pour accepter les bandes NR ('N78', 'N3', …)
    c.execute("""
        CREATE TABLE IF NOT EXISTS OTN_4G_FDD (
            SYSTEM TEXT, SITE TEXT, LAT REAL, LON REAL,
            CELL TEXT, CH TEXT, BSIC TEXT,
            CID INTEGER PRIMARY KEY, PCI INTEGER,
            SCR INTEGER, DIR INTEGER, LAC INTEGER, TAC INTEGER
        )
    """)
    imported = 0

    if "LAT" in cols and "LON" in cols:
        for _, row in df.iterrows():
            try:
                c.execute("""
                    INSERT OR REPLACE INTO OTN_4G_FDD
                    (SYSTEM, SITE, LAT, LON, CELL, CH, BSIC, CID, PCI, SCR, DIR, LAC, TAC)
                    VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
                """, (
                    _safe_str(row.get("SYSTEM"), "LTE"),
                    _safe_str(row.get("SITE"), "?"),
                    float(row.get("LAT", 0)),
                    float(row.get("LON", 0)),
                    _safe_str(row.get("CELL", row.get("CELL_ID")), "?"),
                    _safe_ch(row.get("CH", row.get("EARFCN", row.get("BAND")))),
                    _safe_str(row.get("BSIC")),
                    _safe_int(row.get("CID")),
                    _safe_int(row.get("PCI")),
                    _safe_int(row.get("SCR")),
                    _safe_int(row.get("DIR", row.get("AZI", row.get("AZIMUTH")))),
                    _safe_int(row.get("LAC")),
                    _safe_int(row.get("TAC")),
                ))
                imported += 1
            except Exception as e:
                print(f"Import row error: {e}")
    else:
        imported = len(df)

    conn.commit()
    conn.close()
    return imported, df


def get_db_stats():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("SELECT COUNT(*) FROM OTN_4G_FDD")
    total = c.fetchone()[0]
    c.execute("SELECT SYSTEM, COUNT(*) FROM OTN_4G_FDD GROUP BY SYSTEM")
    systems = dict(c.fetchall())
    c.execute("SELECT SITE, COUNT(*) FROM OTN_4G_FDD GROUP BY SITE")
    sites = dict(c.fetchall())
    c.execute("SELECT COUNT(DISTINCT SITE) FROM OTN_4G_FDD")
    n_sites = c.fetchone()[0]
    conn.close()
    return {"total": total, "systems": systems, "sites": sites, "n_sites": n_sites}


# ─────────────────────────────────────────────────────────────────────────────
# Parseur GPX
# ─────────────────────────────────────────────────────────────────────────────
def parse_gpx(filepath):
    tree = ET.parse(filepath)
    root = tree.getroot()
    ns = {"gpx": "http://www.topografix.com/GPX/1/1"}
    points = []
    for i, trkpt in enumerate(root.findall(".//gpx:trkpt", ns)):
        lat = float(trkpt.attrib["lat"])
        lon = float(trkpt.attrib["lon"])
        ele_tag  = trkpt.find("gpx:ele",  ns)
        time_tag = trkpt.find("gpx:time", ns)
        ele  = float(ele_tag.text) if ele_tag  is not None else 0.0
        time = time_tag.text       if time_tag is not None else ""
        points.append({"lat": lat, "lon": lon, "ele": ele, "time": time, "idx": i + 1})
    return points
