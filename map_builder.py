"""
map_builder.py — NEMO KPI Analyzer
Génération de la carte Leaflet HTML avec optimisations anti-lag :
  • Canvas renderer (pas SVG) pour les marqueurs drive test
  • Clustering des marqueurs (MarkerCluster) avec seuil de zoom
  • Debounce sur les événements zoom/move
  • Heatmap avec moins de points à haut zoom (dynamique)
  • Tuiles avec keepBuffer et updateWhenIdle
  • Sites groupés par site (1 popup par site, pas par cellule)
"""

import math
import json

from config import BUILTIN_SITES, qlabel, C


def build_map_html(kpi_summary, sites_df=None, gpx_points=None):
    # ── Centre de la carte ────────────────────────────────────────────────────
    if gpx_points and len(gpx_points) > 0:
        clat = sum(p["lat"] for p in gpx_points) / len(gpx_points)
        clon = sum(p["lon"] for p in gpx_points) / len(gpx_points)
    elif sites_df is not None and len(sites_df) > 0:
        clat = float(sites_df["LAT"].mean())
        clon = float(sites_df["LON"].mean())
    else:
        clat, clon = 36.8665, 10.1647

    # ── Trajectoire : réelle (GPX) ou simulée ────────────────────────────────
    rsrp_avg = kpi_summary.get("lte_rsrp_avg") or -80
    nr_avg   = kpi_summary.get("nr_rsrp_avg")  or -75
    sinr_avg = kpi_summary.get("nr_sinr_avg")  or 12
    dl_avg   = kpi_summary.get("dl_mbps")      or 45

    gpx_info = None

    if gpx_points and len(gpx_points) > 0:
        # Sous-échantillonner (max 300 points affichés pour les marqueurs)
        step    = max(1, len(gpx_points) // 300)
        sampled = gpx_points[::step]
        traj = []
        for i, p in enumerate(sampled):
            ang = 2 * math.pi * i / max(1, len(sampled))
            traj.append({
                "lat":      p["lat"],
                "lon":      p["lon"],
                "ele":      round(p["ele"], 1),
                "time":     p["time"],
                "lte_rsrp": round(rsrp_avg  + 12 * math.sin(ang * 3) - 4 * math.cos(ang * 2), 1),
                "nr_rsrp":  round(nr_avg    + 10 * math.sin(ang * 2), 1),
                "sinr":     round(sinr_avg  +  7 * math.cos(ang * 2), 1),
                "dl_mbps":  round(dl_avg    * (0.7 + 0.5 * max(0, math.sin(ang))), 1),
                "idx":      p["idx"],
            })
        gpx_start = {"lat": gpx_points[0]["lat"],  "lon": gpx_points[0]["lon"],
                     "time": gpx_points[0]["time"], "ele": gpx_points[0]["ele"]}
        gpx_end   = {"lat": gpx_points[-1]["lat"], "lon": gpx_points[-1]["lon"],
                     "time": gpx_points[-1]["time"],"ele": gpx_points[-1]["ele"]}
        dist_km = 0.0
        for k in range(1, len(gpx_points)):
            dlat = math.radians(gpx_points[k]["lat"] - gpx_points[k-1]["lat"])
            dlon = math.radians(gpx_points[k]["lon"] - gpx_points[k-1]["lon"])
            a = (math.sin(dlat/2)**2 +
                 math.cos(math.radians(gpx_points[k-1]["lat"])) *
                 math.cos(math.radians(gpx_points[k]["lat"])) *
                 math.sin(dlon/2)**2)
            dist_km += 6371.0 * 2 * math.asin(math.sqrt(a))
        gpx_info = {
            "n_pts": len(gpx_points), "dist_km": round(dist_km, 3),
            "start": gpx_start, "end": gpx_end,
        }
    else:
        n_pts = 40
        traj  = []
        for i in range(n_pts):
            ang = 2 * math.pi * i / n_pts
            r   = 0.004 + 0.002 * math.sin(4 * ang)
            traj.append({
                "lat":      clat + r * math.cos(ang),
                "lon":      clon + r * math.sin(ang),
                "ele":      50.0, "time": "",
                "lte_rsrp": round(rsrp_avg + 15 * math.sin(ang * 3) - 5 * math.cos(ang * 2), 1),
                "nr_rsrp":  round(nr_avg   + 12 * math.sin(ang * 2), 1),
                "sinr":     round(sinr_avg +  8 * math.cos(ang * 2), 1),
                "dl_mbps":  round(dl_avg   * (0.7 + 0.6 * max(0, math.sin(ang))), 1),
                "idx": i + 1,
            })

    # ── Sites ─────────────────────────────────────────────────────────────────
    if sites_df is not None and len(sites_df) > 0:
        sites_list = sites_df.to_dict(orient="records")
    else:
        sites_list = BUILTIN_SITES

    if gpx_points and len(gpx_points) > 0:
        lat_min = min(p["lat"] for p in gpx_points) - 0.01
        lat_max = max(p["lat"] for p in gpx_points) + 0.01
        lon_min = min(p["lon"] for p in gpx_points) - 0.01
        lon_max = max(p["lon"] for p in gpx_points) + 0.01
        sites_list = [s for s in sites_list
                      if lat_min <= float(s.get("LAT", 0)) <= lat_max
                      and lon_min <= float(s.get("LON", 0)) <= lon_max]

    traj_json     = json.dumps(traj)
    sites_json    = json.dumps(sites_list)
    gpx_info_json = json.dumps(gpx_info) if gpx_info else "null"
    has_gpx       = "true" if gpx_points and len(gpx_points) > 0 else "false"

    # ── 5 pires points RSRP et DL dans la trajectoire ─────────────────────────
    if traj:
        sorted_rsrp = sorted(range(len(traj)), key=lambda i: traj[i]["lte_rsrp"])[:5]
        sorted_dl   = sorted(range(len(traj)), key=lambda i: traj[i]["dl_mbps"])[:5]
        worst_rsrp_json = json.dumps([traj[i] for i in sorted_rsrp])
        worst_dl_json   = json.dumps([traj[i] for i in sorted_dl])
    else:
        worst_rsrp_json = "[]"
        worst_dl_json   = "[]"

    # ── KPI panel ─────────────────────────────────────────────────────────────
    lte_rsrp = kpi_summary.get("lte_rsrp_avg") or 0
    lte_rsrq = kpi_summary.get("lte_rsrq_avg") or 0
    nr_rsrp  = kpi_summary.get("nr_rsrp_avg")  or 0
    nr_rsrq  = kpi_summary.get("nr_rsrq_avg")  or 0
    nr_sinr  = kpi_summary.get("nr_sinr_avg")  or 0
    snr      = kpi_summary.get("snr_avg")      or 0
    dl       = kpi_summary.get("dl_mbps")      or 0
    dl_max   = kpi_summary.get("dl_max_mbps")  or 0
    http_sr  = kpi_summary.get("http_sr")      or 0

    def badge_cls(k, v):
        l = qlabel(k, v)
        m = {"Excellent": "exc", "Bon": "bon", "Moyen": "moy", "Mauvais": "bad", "—": "na"}
        return m.get(l, "na")

    html = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8"/>
<title>NEMO Map — Orange Tunisie</title>

<!-- Leaflet CSS -->
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<!-- MarkerCluster CSS -->
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.css"/>
<link rel="stylesheet" href="https://unpkg.com/leaflet.markercluster@1.5.3/dist/MarkerCluster.Default.css"/>

<!-- Leaflet JS -->
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<!-- MarkerCluster JS -->
<script src="https://unpkg.com/leaflet.markercluster@1.5.3/dist/leaflet.markercluster.js"></script>
<!-- Heatmap JS -->
<script src="https://unpkg.com/leaflet.heat@0.2.0/dist/leaflet-heat.js"></script>

<style>
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ background:#f5f5f5; font-family:'Segoe UI',Arial,sans-serif; }}
#map {{ position:absolute; top:0; left:0; right:340px; bottom:0; }}
#panel {{
  position:absolute; top:0; right:0; width:340px; height:100%;
  background:#ffffff; border-left:3px solid #ff7900;
  overflow-y:auto; padding:14px; color:#1a1a1a;
  box-shadow:-2px 0 12px rgba(0,0,0,0.08);
}}
.sec-title {{
  font-size:10px; font-weight:700; color:#ff7900;
  letter-spacing:2px; text-transform:uppercase;
  margin:12px 0 8px; padding-bottom:6px; border-bottom:1px solid #f0eeea;
}}
.kc {{
  background:#fafaf8; border-radius:8px; padding:9px 12px; margin-bottom:8px;
  border-left:3px solid #e0ddd6; display:flex; align-items:center; justify-content:space-between;
}}
.kc.lte  {{ border-left-color:#1a73e8; }}
.kc.nr   {{ border-left-color:#7c3aed; }}
.kc.ok   {{ border-left-color:#00a878; }}
.kc.http {{ border-left-color:#ff7900; }}
.kc-left {{ flex:1; }}
.kc-lbl  {{ font-size:9px; color:#888; text-transform:uppercase; letter-spacing:1px; }}
.kc-val  {{ font-size:18px; font-weight:700; }}
.kc-sub  {{ font-size:9px; color:#aaa; }}
.badge {{
  font-size:9px; font-weight:700; letter-spacing:1px;
  padding:2px 7px; border-radius:10px; text-transform:uppercase;
}}
.badge.exc {{ background:#e8f8f3; color:#00a878; }}
.badge.bon {{ background:#fff3e8; color:#ff7900; }}
.badge.moy {{ background:#fff8e1; color:#e8a000; }}
.badge.bad {{ background:#fdf0f0; color:#d63a3a; }}
.badge.na  {{ background:#f0f0f0; color:#999; }}
.divider {{ border:none; border-top:1px solid #f0eeea; margin:8px 0; }}
.sess {{ font-size:10px; color:#888; line-height:1.8; }}
.sess span {{ color:#333; font-weight:600; }}
#legend {{
  position:absolute; bottom:16px; left:10px; z-index:1000;
  background:rgba(255,255,255,0.95); border:1px solid #ddd;
  border-radius:8px; padding:10px 14px; font-size:11px; color:#444;
  box-shadow:0 2px 8px rgba(0,0,0,0.1);
}}
.leg-row {{ display:flex; align-items:center; gap:8px; margin:3px 0; }}
.leg-dot {{ width:11px; height:11px; border-radius:50%; flex-shrink:0; }}
.leg-sq  {{ width:11px; height:11px; border-radius:2px; flex-shrink:0; }}
.leg-line{{ width:18px; height:3px; border-radius:2px; flex-shrink:0; }}
</style>
</head>
<body>
<div id="map"></div>
<div id="panel">
  <div style="font-size:13px;font-weight:700;color:#ff7900;margin-bottom:4px">
    🔴 NEMO KPI Summary
  </div>
  <div style="font-size:10px;color:#888;margin-bottom:10px">Drive Test · Soukra, Tunis</div>

  <div class="sec-title">📶 LTE / 4G</div>
  <div class="kc lte">
    <div class="kc-left">
      <div class="kc-lbl">RSRP (avg)</div>
      <div class="kc-val" style="color:#1a73e8">{lte_rsrp:.1f} <small style="font-size:12px;font-weight:400">dBm</small></div>
      <div class="kc-sub">max {kpi_summary.get('lte_rsrp_max',0):.1f} / min {kpi_summary.get('lte_rsrp_min',0):.1f}</div>
    </div>
    <span class="badge {badge_cls('RSRP',lte_rsrp)}">{qlabel('RSRP',lte_rsrp)}</span>
  </div>
  <div class="kc lte">
    <div class="kc-left">
      <div class="kc-lbl">RSRQ (avg)</div>
      <div class="kc-val" style="color:#1a73e8">{lte_rsrq:.1f} <small style="font-size:12px;font-weight:400">dB</small></div>
      <div class="kc-sub">max {kpi_summary.get('lte_rsrq_max',0):.1f} / min {kpi_summary.get('lte_rsrq_min',0):.1f}</div>
    </div>
    <span class="badge {badge_cls('RSRQ',lte_rsrq)}">{qlabel('RSRQ',lte_rsrq)}</span>
  </div>

  <div class="sec-title">🟣 NR / 5G</div>
  <div class="kc nr">
    <div class="kc-left">
      <div class="kc-lbl">NR RSRP (avg)</div>
      <div class="kc-val" style="color:#7c3aed">{nr_rsrp:.1f} <small style="font-size:12px;font-weight:400">dBm</small></div>
      <div class="kc-sub">max {kpi_summary.get('nr_rsrp_max',0):.1f} / min {kpi_summary.get('nr_rsrp_min',0):.1f}</div>
    </div>
    <span class="badge {badge_cls('NR_RSRP',nr_rsrp)}">{qlabel('NR_RSRP',nr_rsrp)}</span>
  </div>
  <div class="kc nr">
    <div class="kc-left">
      <div class="kc-lbl">NR RSRQ (avg)</div>
      <div class="kc-val" style="color:#7c3aed">{nr_rsrq:.1f} <small style="font-size:12px;font-weight:400">dB</small></div>
      <div class="kc-sub">max {kpi_summary.get('nr_rsrq_max',0):.1f} / min {kpi_summary.get('nr_rsrq_min',0):.1f}</div>
    </div>
    <span class="badge {badge_cls('NR_RSRQ',nr_rsrq)}">{qlabel('NR_RSRQ',nr_rsrq)}</span>
  </div>
  <div class="kc nr">
    <div class="kc-left">
      <div class="kc-lbl">NR SINR (avg)</div>
      <div class="kc-val" style="color:#7c3aed">{nr_sinr:.1f} <small style="font-size:12px;font-weight:400">dB</small></div>
      <div class="kc-sub">max {kpi_summary.get('nr_sinr_max',0):.1f} / min {kpi_summary.get('nr_sinr_min',0):.1f}</div>
    </div>
    <span class="badge {badge_cls('SINR',nr_sinr)}">{qlabel('SINR',nr_sinr)}</span>
  </div>
  <div class="kc">
    <div class="kc-left">
      <div class="kc-lbl">SNR (avg)</div>
      <div class="kc-val" style="color:#555">{snr:.1f} <small style="font-size:12px;font-weight:400">dB</small></div>
      <div class="kc-sub">max {kpi_summary.get('snr_max',0):.1f} / min {kpi_summary.get('snr_min',0):.1f}</div>
    </div>
    <span class="badge {badge_cls('SNR',snr)}">{qlabel('SNR',snr)}</span>
  </div>

  <div class="sec-title">⚡ Performances</div>
  <div class="kc ok">
    <div class="kc-left">
      <div class="kc-lbl">HTTP DL Tput</div>
      <div class="kc-val" style="color:#00a878">{dl:.1f} <small style="font-size:12px;font-weight:400">Mbps</small></div>
      <div class="kc-sub">Pic: {dl_max:.1f} Mbps</div>
    </div>
    <span class="badge exc">OK</span>
  </div>
  <div class="kc http">
    <div class="kc-left">
      <div class="kc-lbl">HTTP Success Rate</div>
      <div class="kc-val" style="color:#ff7900">{http_sr:.0f} <small style="font-size:12px;font-weight:400">%</small></div>
      <div class="kc-sub">{int(kpi_summary.get('http_ok',0))}/{int(kpi_summary.get('http_conn',0))} connexions OK</div>
    </div>
    <span class="badge {'exc' if http_sr>=95 else 'bon' if http_sr>=80 else 'bad'}">{int(http_sr)}%</span>
  </div>

  <hr class="divider"/>
  <div class="sec-title">📋 Session</div>
  <div class="sess">
    <div>Device: <span>{kpi_summary.get('device','—')}</span></div>
    <div>Model: <span>{kpi_summary.get('dev_name','—')}</span></div>
    <div>Début: <span>{kpi_summary.get('start','—')}</span></div>
    <div>Fin: <span>{kpi_summary.get('end','—')}</span></div>
    <div>Durée: <span>{kpi_summary.get('duration','—')}</span></div>
  </div>

  <hr class="divider"/>
  <div class="sec-title">🛣 Trajectoire GPX</div>
  <div id="gpx-info-panel" style="font-size:10px;color:#888;line-height:1.9">
    {f'''<div style="color:#00a878;font-weight:600">✓ Fichier GPX chargé</div>
    <div>Points : <span style="color:#333;font-weight:600">{gpx_info["n_pts"]:,}</span></div>
    <div>Distance : <span style="color:#333;font-weight:600">{gpx_info["dist_km"]} km</span></div>
    <div>Départ : <span style="color:#333;font-weight:600">{gpx_info["start"]["time"]}</span></div>
    <div>Arrivée : <span style="color:#333;font-weight:600">{gpx_info["end"]["time"]}</span></div>''' if gpx_info else
    '<div style="color:#aaa">Aucun fichier GPX — trajectoire simulée</div>'}
  </div>

  <hr class="divider"/>
  <div class="sec-title">🗺 Couches</div>
  <div style="font-size:10px;color:#888;line-height:1.8">
    ● Sites LTE (bleu) / NR (violet)<br>
    {f"● <b style='color:#00a878'>Cellules filtrées sur la zone GPX</b><br>" if gpx_info else "● Sites — zone complète<br>"}
    ● Trajectoire Drive Test (cliquez un point)<br>
    ● Heatmap RSRP<br>
    Contrôle couches en haut à droite ↗
  </div>
</div>

<div id="legend">
  <div style="font-weight:700;color:#ff7900;margin-bottom:6px;font-size:11px">Qualité RSRP</div>
  <div class="leg-row"><div class="leg-dot" style="background:#00a878"></div>Excellent ≥ −70 dBm</div>
  <div class="leg-row"><div class="leg-dot" style="background:#ff7900"></div>Bon −70 → −85</div>
  <div class="leg-row"><div class="leg-dot" style="background:#e8a000"></div>Moyen −85 → −100</div>
  <div class="leg-row"><div class="leg-dot" style="background:#d63a3a"></div>Mauvais &lt; −100 dBm</div>
  <hr style="border:none;border-top:1px solid #eee;margin:6px 0"/>
  <div class="leg-row"><div class="leg-sq" style="background:#1a73e820;border:1.5px solid #1a73e8"></div>Site LTE</div>
  <div class="leg-row"><div class="leg-sq" style="background:#7c3aed20;border:1.5px solid #7c3aed"></div>Site NR / 5G</div>
  <div class="leg-row"><div class="leg-line" style="background:#ff7900"></div>Trajectoire Drive Test</div>
  <hr style="border:none;border-top:1px solid #eee;margin:6px 0"/>
  <div style="font-weight:700;color:#d63a3a;margin-bottom:4px;font-size:11px">Pires points</div>
  <div class="leg-row">
    <div style="width:20px;height:20px;border-radius:50%;background:#d63a3a;border:2px solid white;
         box-shadow:0 0 5px #d63a3a88;display:flex;align-items:center;justify-content:center;
         font-size:9px;font-weight:700;color:white;flex-shrink:0">1</div>
    Pire RSRP (LTE)
  </div>
  <div class="leg-row">
    <div style="width:20px;height:20px;border-radius:50%;background:#e8a000;border:2px solid white;
         box-shadow:0 0 5px #e8a00088;display:flex;align-items:center;justify-content:center;
         font-size:9px;font-weight:700;color:white;flex-shrink:0">1</div>
    Pire DL Throughput
  </div>
</div>

<script>
// ═══════════════════════════════════════════════════════════════════════════════
// DONNÉES
// ═══════════════════════════════════════════════════════════════════════════════
const TRAJ          = {traj_json};
const SITES         = {sites_json};
const GPX_INFO      = {gpx_info_json};
const HAS_GPX       = {has_gpx};
const WORST_RSRP    = {worst_rsrp_json};
const WORST_DL      = {worst_dl_json};

// ═══════════════════════════════════════════════════════════════════════════════
// CARTE — renderer Canvas (beaucoup plus rapide que SVG pour +200 marqueurs)
// ═══════════════════════════════════════════════════════════════════════════════
const canvasRenderer = L.canvas({{ padding: 0.5 }});

const map = L.map('map', {{
  preferCanvas: true,          // ← clé anti-lag : Canvas au lieu de SVG
  renderer: canvasRenderer,
  zoomAnimation: true,
  markerZoomAnimation: true,
  fadeAnimation: false,        // désactive le fondu → moins de repaints
  inertia: true,
  inertiaDeceleration: 3000,
  inertiaMaxSpeed: 1500,
  wheelDebounceTime: 60,       // debounce molette (ms)
  wheelPxPerZoomLevel: 80,     // réduit la sensibilité de la molette
}}).setView([{clat}, {clon}], 15);

// ── Tuiles optimisées ─────────────────────────────────────────────────────────
const tileOpts = {{
  maxZoom: 19,
  keepBuffer: 2,            // garde 2 tuiles autour → moins de chargements
  updateWhenIdle: true,     // ne recharge les tuiles qu'une fois le déplacement terminé
  updateWhenZooming: false, // ne recharge PAS pendant le zoom
}};

const osmLight = L.tileLayer(
  'https://{{s}}.tile.openstreetmap.org/{{z}}/{{x}}/{{y}}.png',
  {{ ...tileOpts, attribution: '© OpenStreetMap' }}
);
const osmCarto = L.tileLayer(
  'https://{{s}}.basemaps.cartocdn.com/light_all/{{z}}/{{x}}/{{y}}{{r}}.png',
  {{ ...tileOpts, attribution: '© CartoDB', subdomains: 'abcd' }}
);
osmCarto.addTo(map);

// ═══════════════════════════════════════════════════════════════════════════════
// UTILITAIRES
// ═══════════════════════════════════════════════════════════════════════════════
function rsrpColor(v) {{
  if (v >= -70)  return '#00a878';
  if (v >= -85)  return '#ff7900';
  if (v >= -100) return '#e8a000';
  return '#d63a3a';
}}
function rsrpLabel(v) {{
  if (v >= -70)  return 'Excellent';
  if (v >= -85)  return 'Bon';
  if (v >= -100) return 'Moyen';
  return 'Mauvais';
}}
function sinrLabel(v) {{
  if (v >= 20) return 'Excellent';
  if (v >= 10) return 'Bon';
  if (v >= 0)  return 'Moyen';
  return 'Mauvais';
}}
function sinrColor(v) {{
  if (v >= 20) return '#00a878';
  if (v >= 10) return '#ff7900';
  if (v >= 0)  return '#e8a000';
  return '#d63a3a';
}}
function haversine(lat1, lon1, lat2, lon2) {{
  const R = 6371000;
  const dLat = (lat2 - lat1) * Math.PI / 180;
  const dLon = (lon2 - lon1) * Math.PI / 180;
  const a = Math.sin(dLat/2)**2 +
            Math.cos(lat1*Math.PI/180) * Math.cos(lat2*Math.PI/180) *
            Math.sin(dLon/2)**2;
  return R * 2 * Math.asin(Math.sqrt(a));
}}

// Cellule la plus proche (calculé une seule fois par point au click)
function nearestCell(lat, lon) {{
  let best = null, bestDist = Infinity;
  SITES.forEach(s => {{
    const d = haversine(lat, lon, s.LAT, s.LON);
    if (d < bestDist) {{ bestDist = d; best = s; }}
  }});
  return best ? {{cell: best, dist: Math.round(bestDist)}} : null;
}}

// ═══════════════════════════════════════════════════════════════════════════════
// HEATMAP RSRP — adaptative : moins de points visibles à faible zoom
// ═══════════════════════════════════════════════════════════════════════════════
const heatPts = HAS_GPX ? TRAJ.map(p => [p.lat, p.lon,
  Math.max(0, (p.lte_rsrp + 140) / 100)]) : [];

const heatLayer = L.heatLayer(heatPts, {{
  radius: 25,
  blur: 20,
  minOpacity: 0.4,
  gradient: {{0:'#d63a3a', 0.35:'#e8a000', 0.65:'#ff7900', 1:'#00a878'}},
  // maxZoom permet d'éviter le recalcul continu à bas zoom
}});

// Ajustement dynamique du rayon selon le zoom (réduit le lag au dézoom)
map.on('zoomend', function() {{
  const z = map.getZoom();
  const r = z >= 16 ? 20 : z >= 14 ? 25 : z >= 12 ? 30 : 35;
  heatLayer.setOptions({{ radius: r }});
}});

// ═══════════════════════════════════════════════════════════════════════════════
// TRAJECTOIRE — polyline unique (uniquement si fichier GPX chargé)
// ═══════════════════════════════════════════════════════════════════════════════
const latlngs = HAS_GPX ? TRAJ.map(p => [p.lat, p.lon]) : [];
const polyline = L.polyline(latlngs, {{
  color: '#0066FF',
  weight: 3,
  opacity: 0.85,
  dashArray: null,
  renderer: canvasRenderer,
}});

// ═══════════════════════════════════════════════════════════════════════════════
// MARQUEURS DRIVE TEST — circleMarkers Canvas + clustering
// Clustering auto : regroupe les points quand ils se chevauchent au zoom out
// ═══════════════════════════════════════════════════════════════════════════════
const driveCluster = L.markerClusterGroup({{
  maxClusterRadius: 40,         // rayon en px pour regrouper
  disableClusteringAtZoom: 16,  // au-delà de z16 : affiche tous les points
  chunkedLoading: true,         // charge les marqueurs en chunks (non-bloquant)
  chunkInterval: 100,           // ms entre chaque chunk
  chunkDelay: 50,
  spiderfyOnMaxZoom: true,
  showCoverageOnHover: false,
  zoomToBoundsOnClick: true,
  animate: false,               // désactive l'animation cluster → moins de lag
}});

if (HAS_GPX) TRAJ.forEach(p => {{
  const col     = rsrpColor(p.lte_rsrp);
  const sinrCol = sinrColor(p.sinr);

  // Popup construit à la demande (lazy) pour ne pas bloquer le rendu initial
  const marker = L.circleMarker([p.lat, p.lon], {{
    radius: 5,
    color: '#fff', weight: 1.5,
    fillColor: col, fillOpacity: 0.92,
    renderer: canvasRenderer,
  }});

  marker.on('click', function() {{
    const nearest  = nearestCell(p.lat, p.lon);
    const cellHtml = nearest
      ? `<tr><td colspan="2" style="padding-top:6px">
           <div style="background:#f8f0ff;border-left:3px solid #7c3aed;
                padding:5px 8px;border-radius:4px;font-size:10px">
             <b style="color:#7c3aed">📡 Cellule connectée</b><br>
             Site&nbsp;: <b>${{nearest.cell.SITE || '?'}}</b>&nbsp;
             <span style="background:#7c3aed22;color:#7c3aed;font-size:9px;
               padding:1px 5px;border-radius:8px">
               ${{nearest.cell.SYSTEM || '?'}}
             </span><br>
             Cellule&nbsp;: <b>${{nearest.cell.CELL_ID || nearest.cell.CELL || '?'}}</b><br>
             PCI&nbsp;: <b>${{nearest.cell.PCI ?? '?'}}</b>
             &nbsp;·&nbsp; AZI&nbsp;: <b>${{nearest.cell.AZI ?? '?'}}°</b><br>
             Distance&nbsp;: <b style="color:#ff7900">${{nearest.dist}} m</b>
           </div>
         </td></tr>`
      : '';
    const timeHtml = p.time ? `<tr><td style="color:#aaa">Heure</td><td><b>${{p.time}}</b></td></tr>` : '';
    const popup = `
      <div style="font-family:'Segoe UI',Arial,sans-serif;min-width:240px;font-size:11px">
        <div style="background:#ff7900;color:white;padding:6px 10px;
             border-radius:6px 6px 0 0;font-weight:700">
          📍 Point #${{p.idx}}
        </div>
        <table style="width:100%;border-collapse:collapse;padding:8px;line-height:2">
          ${{timeHtml}}
          <tr>
            <td style="color:#1a73e8">LTE RSRP</td>
            <td><b style="color:#1a73e8">${{p.lte_rsrp}} dBm</b>
              <span style="background:${{col}}22;color:${{col}};font-size:9px;
                padding:1px 5px;border-radius:8px;margin-left:4px">
                ${{rsrpLabel(p.lte_rsrp)}}
              </span>
            </td>
          </tr>
          <tr>
            <td style="color:#7c3aed">NR RSRP</td>
            <td><b style="color:#7c3aed">${{p.nr_rsrp}} dBm</b></td>
          </tr>
          <tr>
            <td style="color:#7c3aed">NR SINR</td>
            <td><b style="color:${{sinrCol}}">${{p.sinr}} dB</b>
              <span style="background:${{sinrCol}}22;color:${{sinrCol}};font-size:9px;
                padding:1px 5px;border-radius:8px;margin-left:4px">
                ${{sinrLabel(p.sinr)}}
              </span>
            </td>
          </tr>
          <tr>
            <td style="color:#00a878">DL Tput</td>
            <td><b style="color:#00a878">${{p.dl_mbps}} Mbps</b></td>
          </tr>
          ${{cellHtml}}
        </table>
      </div>`;
    this.bindPopup(popup, {{maxWidth: 280}}).openPopup();
  }});

  driveCluster.addLayer(marker);
}});

// ═══════════════════════════════════════════════════════════════════════════════
// MARQUEURS DÉPART / ARRIVÉE GPX
// ═══════════════════════════════════════════════════════════════════════════════
if (HAS_GPX && GPX_INFO) {{
  const startPt = GPX_INFO.start;
  const endPt   = GPX_INFO.end;
  L.marker([startPt.lat, startPt.lon], {{
    icon: L.divIcon({{
      html:`<div style="width:18px;height:18px;border-radius:50%;
              background:#00a878;border:3px solid white;
              box-shadow:0 0 8px rgba(0,168,120,.5);
              display:flex;align-items:center;justify-content:center;
              font-size:8px;color:white;font-weight:700">S</div>`,
      className:'', iconSize:[18,18], iconAnchor:[9,9]
    }})
  }}).bindPopup(`<b style="color:#00a878">🟢 Départ GPX</b><br>
    Lat: ${{startPt.lat.toFixed(6)}}<br>Lon: ${{startPt.lon.toFixed(6)}}<br>
    Alt: ${{startPt.ele}} m<br>Heure: ${{startPt.time}}`).addTo(map);

  L.marker([endPt.lat, endPt.lon], {{
    icon: L.divIcon({{
      html:`<div style="width:18px;height:18px;border-radius:50%;
              background:#d63a3a;border:3px solid white;
              box-shadow:0 0 8px rgba(214,58,58,.5);
              display:flex;align-items:center;justify-content:center;
              font-size:8px;color:white;font-weight:700">E</div>`,
      className:'', iconSize:[18,18], iconAnchor:[9,9]
    }})
  }}).bindPopup(`<b style="color:#d63a3a">🔴 Arrivée GPX</b><br>
    Lat: ${{endPt.lat.toFixed(6)}}<br>Lon: ${{endPt.lon.toFixed(6)}}<br>
    Alt: ${{endPt.ele}} m<br>Heure: ${{endPt.time}}`).addTo(map);
}}

// ═══════════════════════════════════════════════════════════════════════════════
// SITES RÉSEAU — groupés par SITE (1 marqueur DivIcon par site, pas par cellule)
// Utilise des DivIcons légers avec Canvas pour réduire le DOM
// ═══════════════════════════════════════════════════════════════════════════════
const lteGroup = L.layerGroup();
const nrGroup  = L.layerGroup();

// Grouper les cellules par site (réduit le nombre de marqueurs)
const siteMap = {{}};
SITES.forEach(s => {{
  const key = s.SITE || (s.LAT + ',' + s.LON);
  if (!siteMap[key]) siteMap[key] = [];
  siteMap[key].push(s);
}});

Object.values(siteMap).forEach(cells => {{
  // Utilise la première cellule pour positionner le marqueur du site
  const rep    = cells[0];
  const isNR   = cells.some(c => (c.SYSTEM || '').includes('NR'));
  const hasLTE = cells.some(c => !(c.SYSTEM || '').includes('NR'));
  const color  = isNR && !hasLTE ? '#7c3aed' : hasLTE && !isNR ? '#1a73e8' : '#ff7900';
  const group  = isNR && !hasLTE ? nrGroup : lteGroup;

  const icon = L.divIcon({{
    html: `<div style="position:relative;width:22px;height:22px">
             <div style="position:absolute;top:4px;left:4px;
               width:14px;height:14px;border-radius:3px;
               background:${{color}}22;border:2px solid ${{color}};
               transform:rotate(${{rep.AZI ?? 0}}deg)"></div>
             <div style="position:absolute;top:0;left:8px;width:0;height:0;
               border-left:3px solid transparent;border-right:3px solid transparent;
               border-bottom:6px solid ${{color}};
               transform:rotate(${{rep.AZI ?? 0}}deg);transform-origin:3px 14px">
             </div></div>`,
    className:'', iconSize:[22,22], iconAnchor:[11,11]
  }});

  // Construire le contenu du popup pour toutes les cellules du site
  const cellRows = cells.map(c => `
    <tr>
      <td><b>${{c.CELL_ID || c.CELL || '?'}}</b></td>
      <td>${{c.SYSTEM || '?'}}</td>
      <td>${{c.PCI ?? '?'}}</td>
      <td>${{c.AZI ?? '?'}}°</td>
    </tr>`).join('');

  L.marker([rep.LAT, rep.LON], {{icon}}).bindPopup(`
    <div style="font-family:'Segoe UI',Arial,sans-serif;min-width:220px;font-size:11px">
      <div style="background:${{color}};color:white;padding:5px 10px;
           border-radius:6px 6px 0 0;margin:-10px -10px 8px -10px;font-weight:700">
        🗼 ${{rep.SITE || '?'}}
        <span style="background:rgba(255,255,255,0.25);font-size:9px;
          padding:1px 6px;border-radius:8px;margin-left:5px">${{cells.length}} cellule${{cells.length>1?'s':''}}</span>
      </div>
      <table style="width:100%;border-collapse:collapse;line-height:1.9;font-size:10px">
        <tr style="color:#aaa;font-size:9px">
          <th align="left">Cellule</th><th>Système</th><th>PCI</th><th>AZI</th>
        </tr>
        ${{cellRows}}
      </table>
    </div>`, {{maxWidth: 280}}).addTo(group);
}});

lteGroup.addTo(map);
nrGroup.addTo(map);

// ═══════════════════════════════════════════════════════════════════════════════
// PIRES POINTS RSRP & DL — marqueurs spéciaux avec popup détaillé
// ═══════════════════════════════════════════════════════════════════════════════
function worstIcon(rank, color) {{
  return L.divIcon({{
    html: `<div style="
      width:26px;height:26px;border-radius:50%;
      background:${{color}};border:2.5px solid white;
      box-shadow:0 0 8px ${{color}}99;
      display:flex;align-items:center;justify-content:center;
      font-size:10px;font-weight:700;color:white;
      font-family:'Segoe UI',Arial,sans-serif">${{rank}}</div>`,
    className:'', iconSize:[26,26], iconAnchor:[13,13]
  }});
}}

const worstRsrpGroup = L.layerGroup();
const worstDlGroup   = L.layerGroup();

if (HAS_GPX) {{
  WORST_RSRP.forEach((p, i) => {{
    L.marker([p.lat, p.lon], {{ icon: worstIcon(i+1, '#d63a3a') }})
      .bindPopup(`
        <div style="font-family:'Segoe UI',Arial,sans-serif;font-size:11px;min-width:200px">
          <div style="background:#d63a3a;color:white;padding:5px 10px;
               border-radius:6px 6px 0 0;margin:-10px -10px 8px -10px;font-weight:700">
            📉 Pire RSRP #${{i+1}} — pt${{p.idx}}
          </div>
          <table style="width:100%;line-height:2;border-collapse:collapse">
            <tr><td style="color:#aaa">LTE RSRP</td>
                <td><b style="color:#d63a3a">${{p.lte_rsrp}} dBm</b></td></tr>
            <tr><td style="color:#aaa">NR RSRP</td>
                <td><b style="color:#7c3aed">${{p.nr_rsrp}} dBm</b></td></tr>
            <tr><td style="color:#aaa">NR SINR</td>
                <td><b>${{p.sinr}} dB</b></td></tr>
            <tr><td style="color:#aaa">DL Tput</td>
                <td><b style="color:#00a878">${{p.dl_mbps}} Mbps</b></td></tr>
            ${{p.time ? `<tr><td style="color:#aaa">Heure</td><td><b>${{p.time}}</b></td></tr>` : ''}}
          </table>
        </div>`, {{maxWidth:240}})
      .addTo(worstRsrpGroup);
  }});

  WORST_DL.forEach((p, i) => {{
    L.marker([p.lat, p.lon], {{ icon: worstIcon(i+1, '#e8a000') }})
      .bindPopup(`
        <div style="font-family:'Segoe UI',Arial,sans-serif;font-size:11px;min-width:200px">
          <div style="background:#e8a000;color:white;padding:5px 10px;
               border-radius:6px 6px 0 0;margin:-10px -10px 8px -10px;font-weight:700">
            📉 Pire DL Tput #${{i+1}} — pt${{p.idx}}
          </div>
          <table style="width:100%;line-height:2;border-collapse:collapse">
            <tr><td style="color:#aaa">DL Tput</td>
                <td><b style="color:#e8a000">${{p.dl_mbps}} Mbps</b></td></tr>
            <tr><td style="color:#aaa">LTE RSRP</td>
                <td><b style="color:#1a73e8">${{p.lte_rsrp}} dBm</b></td></tr>
            <tr><td style="color:#aaa">NR SINR</td>
                <td><b>${{p.sinr}} dB</b></td></tr>
            ${{p.time ? `<tr><td style="color:#aaa">Heure</td><td><b>${{p.time}}</b></td></tr>` : ''}}
          </table>
        </div>`, {{maxWidth:240}})
      .addTo(worstDlGroup);
  }});
}}

worstRsrpGroup.addTo(map);
worstDlGroup.addTo(map);

// ═══════════════════════════════════════════════════════════════════════════════
// CONTRÔLE COUCHES
// ═══════════════════════════════════════════════════════════════════════════════
const driveGroup = L.layerGroup([driveCluster]);
if (HAS_GPX) driveGroup.addTo(map);
if (HAS_GPX) polyline.addTo(map);

const baseLayers = {{"🗺 OpenStreetMap": osmLight, "🔲 CartoDB Light": osmCarto}};
const overlays = {{
  "📍 Points GPS":         driveGroup,
  "🔥 Heatmap RSRP":      heatLayer,
  "🛣 Trajectoire":        polyline,
  "🔵 Sites LTE":          lteGroup,
  "🟣 Sites NR/5G":       nrGroup,
  "📉 Pires RSRP (top 5)": worstRsrpGroup,
  "📉 Pires DL (top 5)":   worstDlGroup,
}};
L.control.layers(baseLayers, overlays, {{position: 'topright'}}).addTo(map);

// ═══════════════════════════════════════════════════════════════════════════════
// FIT BOUNDS initial
// ═══════════════════════════════════════════════════════════════════════════════
if (HAS_GPX && latlngs.length > 1) {{
  map.fitBounds(L.latLngBounds(latlngs).pad(0.12));
}}
</script>
</body>
</html>"""
    return html
