"""
config.py — NEMO KPI Analyzer
Constantes globales : couleurs, seuils, sites intégrés
"""

# ─────────────────────────────────────────────────────────────────────────────
# BASE DE DONNÉES SITES intégrée (Orange Tunisie - région Tunis)
# ─────────────────────────────────────────────────────────────────────────────
BUILTIN_SITES = [
    # ── Soukra ────────────────────────────────────────────────────────────
    {"SITE":"SOK001","CELL_ID":"SOK001-1",  "LAT":36.8665,"LON":10.1647,"AZI":0,  "BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":101,"HEIGHT":35,"REGION":"Soukra"},
    {"SITE":"SOK001","CELL_ID":"SOK001-2",  "LAT":36.8665,"LON":10.1647,"AZI":120,"BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":102,"HEIGHT":35,"REGION":"Soukra"},
    {"SITE":"SOK001","CELL_ID":"SOK001-3",  "LAT":36.8665,"LON":10.1647,"AZI":240,"BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":103,"HEIGHT":35,"REGION":"Soukra"},
    {"SITE":"SOK001","CELL_ID":"SOK001-NR1","LAT":36.8665,"LON":10.1647,"AZI":0,  "BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":201,"HEIGHT":35,"REGION":"Soukra"},
    {"SITE":"SOK001","CELL_ID":"SOK001-NR2","LAT":36.8665,"LON":10.1647,"AZI":120,"BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":202,"HEIGHT":35,"REGION":"Soukra"},
    {"SITE":"SOK001","CELL_ID":"SOK001-NR3","LAT":36.8665,"LON":10.1647,"AZI":240,"BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":203,"HEIGHT":35,"REGION":"Soukra"},
    {"SITE":"SOK002","CELL_ID":"SOK002-1",  "LAT":36.8720,"LON":10.1580,"AZI":30, "BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":111,"HEIGHT":30,"REGION":"Soukra"},
    {"SITE":"SOK002","CELL_ID":"SOK002-2",  "LAT":36.8720,"LON":10.1580,"AZI":150,"BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":112,"HEIGHT":30,"REGION":"Soukra"},
    {"SITE":"SOK002","CELL_ID":"SOK002-3",  "LAT":36.8720,"LON":10.1580,"AZI":270,"BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":113,"HEIGHT":30,"REGION":"Soukra"},
    {"SITE":"SOK002","CELL_ID":"SOK002-NR1","LAT":36.8720,"LON":10.1580,"AZI":30, "BAND":"n1", "SYSTEM":"NR_CELL_FDD","EARFCN":432000,"PCI":211,"HEIGHT":30,"REGION":"Soukra"},
    {"SITE":"SOK003","CELL_ID":"SOK003-1",  "LAT":36.8600,"LON":10.1700,"AZI":60, "BAND":"B20","SYSTEM":"LTE",         "EARFCN":6200,  "PCI":121,"HEIGHT":40,"REGION":"Soukra"},
    {"SITE":"SOK003","CELL_ID":"SOK003-2",  "LAT":36.8600,"LON":10.1700,"AZI":180,"BAND":"B20","SYSTEM":"LTE",         "EARFCN":6200,  "PCI":122,"HEIGHT":40,"REGION":"Soukra"},
    {"SITE":"SOK003","CELL_ID":"SOK003-3",  "LAT":36.8600,"LON":10.1700,"AZI":300,"BAND":"B20","SYSTEM":"LTE",         "EARFCN":6200,  "PCI":123,"HEIGHT":40,"REGION":"Soukra"},
    {"SITE":"SOK004","CELL_ID":"SOK004-1",  "LAT":36.8640,"LON":10.1750,"AZI":15, "BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":131,"HEIGHT":32,"REGION":"Soukra"},
    {"SITE":"SOK004","CELL_ID":"SOK004-NR1","LAT":36.8640,"LON":10.1750,"AZI":15, "BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":231,"HEIGHT":32,"REGION":"Soukra"},
    # ── Ariana ────────────────────────────────────────────────────────────
    {"SITE":"ARN001","CELL_ID":"ARN001-1",  "LAT":36.8625,"LON":10.1936,"AZI":10, "BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":141,"HEIGHT":38,"REGION":"Ariana"},
    {"SITE":"ARN001","CELL_ID":"ARN001-2",  "LAT":36.8625,"LON":10.1936,"AZI":130,"BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":142,"HEIGHT":38,"REGION":"Ariana"},
    {"SITE":"ARN001","CELL_ID":"ARN001-3",  "LAT":36.8625,"LON":10.1936,"AZI":250,"BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":143,"HEIGHT":38,"REGION":"Ariana"},
    {"SITE":"ARN001","CELL_ID":"ARN001-NR1","LAT":36.8625,"LON":10.1936,"AZI":10, "BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":241,"HEIGHT":38,"REGION":"Ariana"},
    {"SITE":"ARN002","CELL_ID":"ARN002-1",  "LAT":36.8700,"LON":10.2000,"AZI":50, "BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":151,"HEIGHT":32,"REGION":"Ariana"},
    {"SITE":"ARN002","CELL_ID":"ARN002-2",  "LAT":36.8700,"LON":10.2000,"AZI":170,"BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":152,"HEIGHT":32,"REGION":"Ariana"},
    {"SITE":"ARN002","CELL_ID":"ARN002-NR1","LAT":36.8700,"LON":10.2000,"AZI":50, "BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":251,"HEIGHT":32,"REGION":"Ariana"},
    {"SITE":"ARN003","CELL_ID":"ARN003-1",  "LAT":36.8800,"LON":10.1850,"AZI":90, "BAND":"B20","SYSTEM":"LTE",         "EARFCN":6200,  "PCI":161,"HEIGHT":35,"REGION":"Ariana"},
    {"SITE":"ARN003","CELL_ID":"ARN003-2",  "LAT":36.8800,"LON":10.1850,"AZI":210,"BAND":"B20","SYSTEM":"LTE",         "EARFCN":6200,  "PCI":162,"HEIGHT":35,"REGION":"Ariana"},
    # ── La Marsa ───────────────────────────────────────────────────────────
    {"SITE":"MRS001","CELL_ID":"MRS001-1",  "LAT":36.8890,"LON":10.3200,"AZI":20, "BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":171,"HEIGHT":33,"REGION":"La Marsa"},
    {"SITE":"MRS001","CELL_ID":"MRS001-2",  "LAT":36.8890,"LON":10.3200,"AZI":140,"BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":172,"HEIGHT":33,"REGION":"La Marsa"},
    {"SITE":"MRS001","CELL_ID":"MRS001-3",  "LAT":36.8890,"LON":10.3200,"AZI":260,"BAND":"B20","SYSTEM":"LTE",         "EARFCN":6200,  "PCI":173,"HEIGHT":33,"REGION":"La Marsa"},
    {"SITE":"MRS001","CELL_ID":"MRS001-NR1","LAT":36.8890,"LON":10.3200,"AZI":20, "BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":271,"HEIGHT":33,"REGION":"La Marsa"},
    {"SITE":"MRS002","CELL_ID":"MRS002-1",  "LAT":36.8950,"LON":10.3100,"AZI":80, "BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":181,"HEIGHT":30,"REGION":"La Marsa"},
    {"SITE":"MRS002","CELL_ID":"MRS002-NR1","LAT":36.8950,"LON":10.3100,"AZI":80, "BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":281,"HEIGHT":30,"REGION":"La Marsa"},
    # ── Tunis Centre ───────────────────────────────────────────────────────
    {"SITE":"TUN001","CELL_ID":"TUN001-1",  "LAT":36.8190,"LON":10.1660,"AZI":0,  "BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":191,"HEIGHT":45,"REGION":"Tunis"},
    {"SITE":"TUN001","CELL_ID":"TUN001-2",  "LAT":36.8190,"LON":10.1660,"AZI":120,"BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":192,"HEIGHT":45,"REGION":"Tunis"},
    {"SITE":"TUN001","CELL_ID":"TUN001-3",  "LAT":36.8190,"LON":10.1660,"AZI":240,"BAND":"B20","SYSTEM":"LTE",         "EARFCN":6200,  "PCI":193,"HEIGHT":45,"REGION":"Tunis"},
    {"SITE":"TUN001","CELL_ID":"TUN001-NR1","LAT":36.8190,"LON":10.1660,"AZI":0,  "BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":291,"HEIGHT":45,"REGION":"Tunis"},
    {"SITE":"TUN002","CELL_ID":"TUN002-1",  "LAT":36.8250,"LON":10.1800,"AZI":90, "BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":201,"HEIGHT":40,"REGION":"Tunis"},
    {"SITE":"TUN002","CELL_ID":"TUN002-2",  "LAT":36.8250,"LON":10.1800,"AZI":210,"BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":202,"HEIGHT":40,"REGION":"Tunis"},
    {"SITE":"TUN002","CELL_ID":"TUN002-NR1","LAT":36.8250,"LON":10.1800,"AZI":90, "BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":301,"HEIGHT":40,"REGION":"Tunis"},
    {"SITE":"TUN003","CELL_ID":"TUN003-1",  "LAT":36.8300,"LON":10.1550,"AZI":45, "BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":211,"HEIGHT":42,"REGION":"Tunis"},
    {"SITE":"TUN003","CELL_ID":"TUN003-2",  "LAT":36.8300,"LON":10.1550,"AZI":165,"BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":212,"HEIGHT":42,"REGION":"Tunis"},
    {"SITE":"TUN003","CELL_ID":"TUN003-NR1","LAT":36.8300,"LON":10.1550,"AZI":45, "BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":311,"HEIGHT":42,"REGION":"Tunis"},
    # ── Carthage ───────────────────────────────────────────────────────────
    {"SITE":"CAR001","CELL_ID":"CAR001-1",  "LAT":36.8580,"LON":10.3300,"AZI":45, "BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":221,"HEIGHT":36,"REGION":"Carthage"},
    {"SITE":"CAR001","CELL_ID":"CAR001-2",  "LAT":36.8580,"LON":10.3300,"AZI":165,"BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":222,"HEIGHT":36,"REGION":"Carthage"},
    {"SITE":"CAR001","CELL_ID":"CAR001-NR1","LAT":36.8580,"LON":10.3300,"AZI":45, "BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":321,"HEIGHT":36,"REGION":"Carthage"},
    {"SITE":"CAR002","CELL_ID":"CAR002-1",  "LAT":36.8650,"LON":10.3400,"AZI":300,"BAND":"B20","SYSTEM":"LTE",         "EARFCN":6200,  "PCI":231,"HEIGHT":34,"REGION":"Carthage"},
    # ── Manouba ────────────────────────────────────────────────────────────
    {"SITE":"MNB001","CELL_ID":"MNB001-1",  "LAT":36.8100,"LON":10.0980,"AZI":30, "BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":241,"HEIGHT":35,"REGION":"Manouba"},
    {"SITE":"MNB001","CELL_ID":"MNB001-2",  "LAT":36.8100,"LON":10.0980,"AZI":150,"BAND":"B20","SYSTEM":"LTE",         "EARFCN":6200,  "PCI":242,"HEIGHT":35,"REGION":"Manouba"},
    {"SITE":"MNB001","CELL_ID":"MNB001-3",  "LAT":36.8100,"LON":10.0980,"AZI":270,"BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":243,"HEIGHT":35,"REGION":"Manouba"},
    {"SITE":"MNB002","CELL_ID":"MNB002-1",  "LAT":36.8050,"LON":10.0850,"AZI":60, "BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":251,"HEIGHT":33,"REGION":"Manouba"},
    {"SITE":"MNB002","CELL_ID":"MNB002-NR1","LAT":36.8050,"LON":10.0850,"AZI":60, "BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":351,"HEIGHT":33,"REGION":"Manouba"},
    # ── Ben Arous ──────────────────────────────────────────────────────────
    {"SITE":"BNA001","CELL_ID":"BNA001-1",  "LAT":36.7500,"LON":10.2280,"AZI":0,  "BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":261,"HEIGHT":38,"REGION":"Ben Arous"},
    {"SITE":"BNA001","CELL_ID":"BNA001-2",  "LAT":36.7500,"LON":10.2280,"AZI":120,"BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":262,"HEIGHT":38,"REGION":"Ben Arous"},
    {"SITE":"BNA001","CELL_ID":"BNA001-3",  "LAT":36.7500,"LON":10.2280,"AZI":240,"BAND":"B20","SYSTEM":"LTE",         "EARFCN":6200,  "PCI":263,"HEIGHT":38,"REGION":"Ben Arous"},
    {"SITE":"BNA001","CELL_ID":"BNA001-NR1","LAT":36.7500,"LON":10.2280,"AZI":0,  "BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":361,"HEIGHT":38,"REGION":"Ben Arous"},
    # ── Sidi Bou Said ──────────────────────────────────────────────────────
    {"SITE":"SBS001","CELL_ID":"SBS001-1",  "LAT":36.8680,"LON":10.3480,"AZI":270,"BAND":"B3", "SYSTEM":"LTE",         "EARFCN":1300,  "PCI":271,"HEIGHT":30,"REGION":"Sidi Bou Said"},
    {"SITE":"SBS001","CELL_ID":"SBS001-2",  "LAT":36.8680,"LON":10.3480,"AZI":30, "BAND":"B7", "SYSTEM":"LTE",         "EARFCN":3000,  "PCI":272,"HEIGHT":30,"REGION":"Sidi Bou Said"},
    {"SITE":"SBS001","CELL_ID":"SBS001-NR1","LAT":36.8680,"LON":10.3480,"AZI":270,"BAND":"n78","SYSTEM":"NR_CELL_TDD","EARFCN":632628,"PCI":371,"HEIGHT":30,"REGION":"Sidi Bou Said"},
]

# Seuils qualité réseau Orange Tunisie
THRESHOLDS = {
    "RSRP":     {"excellent":-70,  "good":-85,  "fair":-100,"unit":"dBm","min":-140,"max":-40},
    "RSRQ":     {"excellent":-10,  "good":-15,  "fair":-20, "unit":"dB", "min":-30, "max":0},
    "SINR":     {"excellent":20,   "good":10,   "fair":0,   "unit":"dB", "min":-20, "max":30},
    "SNR":      {"excellent":20,   "good":10,   "fair":0,   "unit":"dB", "min":-20, "max":30},
    "NR_RSRP":  {"excellent":-70,  "good":-85,  "fair":-100,"unit":"dBm","min":-140,"max":-40},
    "NR_RSRQ":  {"excellent":-10,  "good":-15,  "fair":-20, "unit":"dB", "min":-30, "max":0},
    "NR_SINR":  {"excellent":20,   "good":10,   "fair":0,   "unit":"dB", "min":-20, "max":30},
}

# Palette couleurs Orange Tunisie
C = {
    "bg":      "#f8f8f6","bg2":    "#ffffff","frame":  "#f0eeea",
    "card":    "#ffffff","entry":  "#f4f2ee","border": "#e0ddd6",
    "text":    "#1a1a1a","sub":    "#666666","accent": "#ff7900",
    "accent2": "#ff9a3c","success":"#00a878","warning":"#e8a000",
    "danger":  "#d63a3a","info":   "#1a73e8","nr":     "#7c3aed",
    "lte":     "#1a73e8","green":  "#00a878",
}


def qcolor(kpi_key, val):
    k = kpi_key.upper().replace(" ", "_")
    t = THRESHOLDS.get(k)
    if t is None: return C["info"]
    if val >= t["excellent"]: return C["success"]
    if val >= t["good"]:      return C["accent"]
    if val >= t["fair"]:      return C["warning"]
    return C["danger"]

def qlabel(kpi_key, val):
    k = kpi_key.upper().replace(" ", "_")
    t = THRESHOLDS.get(k)
    if t is None: return "—"
    if val >= t["excellent"]: return "Excellent"
    if val >= t["good"]:      return "Bon"
    if val >= t["fair"]:      return "Moyen"
    return "Mauvais"
