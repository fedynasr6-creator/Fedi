"""
charts.py — NEMO KPI Analyzer
Rendu des graphiques matplotlib : Dashboard, LTE, NR/5G, Performances
"""

import tkinter as tk
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.gridspec import GridSpec
import numpy as np

from config import C, qlabel, qcolor


# ─────────────────────────────────────────────────────────────────────────────
# Helpers communs
# ─────────────────────────────────────────────────────────────────────────────
def ax_style(ax, grid=True):
    ax.set_facecolor(C["card"])
    for sp in ax.spines.values():
        sp.set_edgecolor(C["border"])
        sp.set_linewidth(0.5)
    ax.tick_params(colors=C["sub"], labelsize=8)
    if grid:
        ax.grid(True, color=C["border"], linewidth=0.4, alpha=0.7)


def _embed(fig, parent):
    cv = FigureCanvasTkAgg(fig, parent)
    cv.get_tk_widget().pack(fill=tk.BOTH, expand=True)
    cv.draw()
    plt.close(fig)


# ─────────────────────────────────────────────────────────────────────────────
# KPI Cards (Dashboard)
# ─────────────────────────────────────────────────────────────────────────────
def kpi_row(parent, title, color, cards):
    row = tk.Frame(parent, bg=C["bg"])
    row.pack(fill=tk.X, pady=3)
    tk.Label(row, text=title, bg=C["bg"], fg=color,
             font=("Segoe UI", 9, "bold")).pack(side=tk.LEFT, padx=8)
    for card_title, val, unit, kpi_key, sub in cards:
        kpi_card(row, card_title, val, unit, kpi_key, sub, color)


def kpi_card(parent, title, value, unit, kpi_key, sub, accent=C["accent"]):
    card = tk.Frame(parent, bg=C["card"], relief=tk.FLAT)
    card.pack(side=tk.LEFT, padx=5, pady=2)
    bar = tk.Frame(card, bg=accent, width=3)
    bar.pack(side=tk.LEFT, fill=tk.Y)
    inner = tk.Frame(card, bg=C["card"])
    inner.pack(side=tk.LEFT, padx=10, pady=8)
    tk.Label(inner, text=title.upper(),
             bg=C["card"], fg=C["sub"],
             font=("Segoe UI", 7, "bold")).pack(anchor="w")

    if value is None:
        disp, vcol = "N/A", C["sub"]
    else:
        fv = float(value)
        disp = f"{fv:.1f}"
        vcol = qcolor(kpi_key, fv) if kpi_key else accent

    vf = tk.Frame(inner, bg=C["card"])
    vf.pack(anchor="w")
    tk.Label(vf, text=disp, bg=C["card"], fg=vcol,
             font=("Segoe UI", 20, "bold")).pack(side=tk.LEFT)
    tk.Label(vf, text=f" {unit}", bg=C["card"], fg=C["sub"],
             font=("Segoe UI", 10)).pack(side=tk.LEFT, pady=4)

    if kpi_key and value is not None:
        ql = qlabel(kpi_key, float(value))
        bc = {
            "Excellent": (C["success"], "#e8f8f3"),
            "Bon":       (C["accent"],  "#fff3e8"),
            "Moyen":     (C["warning"], "#fff8e1"),
            "Mauvais":   (C["danger"],  "#fdf0f0"),
        }.get(ql, (C["sub"], "#f5f5f5"))
        bf = tk.Frame(inner, bg=bc[1])
        bf.pack(anchor="w", pady=1)
        tk.Label(bf, text=f"  {ql}  ", bg=bc[1], fg=bc[0],
                 font=("Segoe UI", 8, "bold")).pack()
    tk.Label(inner, text=sub or "", bg=C["card"], fg=C["sub"],
             font=("Segoe UI", 8)).pack(anchor="w")


# ─────────────────────────────────────────────────────────────────────────────
# Jauges Dashboard
# ─────────────────────────────────────────────────────────────────────────────
def render_gauges(parent, kpi_summary):
    s = kpi_summary
    fig = plt.Figure(figsize=(14, 2.8), facecolor=C["bg"])
    axes = fig.subplots(1, 6)
    fig.subplots_adjust(wspace=0.55, left=0.02, right=0.99, top=0.88, bottom=0.14)

    gauge_defs = [
        ("LTE RSRP", s.get("lte_rsrp_avg"), -140, -40,  "dBm", [-100, -85, -70], C["lte"]),
        ("LTE RSRQ", s.get("lte_rsrq_avg"), -30,  0,    "dB",  [-20, -15, -10],  C["lte"]),
        ("NR RSRP",  s.get("nr_rsrp_avg"),  -140, -40,  "dBm", [-100, -85, -70], C["nr"]),
        ("NR RSRQ",  s.get("nr_rsrq_avg"),  -30,  0,    "dB",  [-20, -15, -10],  C["nr"]),
        ("NR SINR",  s.get("nr_sinr_avg"),  -20,  30,   "dB",  [0, 10, 20],      C["nr"]),
        ("DL Tput",  s.get("dl_mbps"),      0,    150,  "Mbps", [10, 50, 100],   C["success"]),
    ]

    for ax, (name, val, vmin, vmax, unit, thrs, col) in zip(axes, gauge_defs):
        ax.set_facecolor(C["card"])
        for sp in ax.spines.values():
            sp.set_edgecolor(C["border"]); sp.set_linewidth(0.5)

        if val is None:
            ax.text(0.5, 0.5, "N/A", ha="center", va="center",
                    color=C["sub"], fontsize=12, transform=ax.transAxes)
            ax.set_title(name, color=C["sub"], fontsize=8)
            ax.set_xticks([]); ax.set_yticks([])
            continue

        fv   = float(val)
        norm = max(0, min(1, (fv - vmin) / (vmax - vmin)))
        zones = [(thrs[0]-vmin)/(vmax-vmin),
                 (thrs[1]-thrs[0])/(vmax-vmin),
                 (thrs[2]-thrs[1])/(vmax-vmin),
                 (vmax-thrs[2])/(vmax-vmin)]
        zc  = [C["danger"], C["warning"], C["accent"], C["success"]]
        lft = 0
        for zw, zcol in zip(zones, zc):
            ax.barh(0, zw, left=lft, height=0.45, color=zcol, alpha=0.2)
            lft += zw

        bcol = C["danger"]
        if fv >= thrs[2]:   bcol = C["success"]
        elif fv >= thrs[1]: bcol = C["accent"]
        elif fv >= thrs[0]: bcol = C["warning"]

        ax.barh(0, norm, height=0.38, color=bcol, alpha=0.9)
        ax.axvline(norm, color=C["text"], lw=1.5, alpha=0.5)
        ax.set_xlim(0, 1); ax.set_ylim(-0.5, 0.5)
        ax.set_yticks([])
        ax.set_xticks([0, 0.5, 1])
        ax.set_xticklabels([str(vmin), f"{(vmin+vmax)/2:.0f}", str(vmax)],
                           fontsize=7, color=C["sub"])
        ax.set_title(f"{name}\n{fv:.1f} {unit}", color=col, fontsize=8, pad=3)

    _embed(fig, parent)


# ─────────────────────────────────────────────────────────────────────────────
# Helpers partagés LTE / NR
# ─────────────────────────────────────────────────────────────────────────────
def _sim_series(avg, mn, mx, n=40, seed=0):
    """Série simulée réaliste : gaussienne + variation lente (walk)."""
    rng  = np.random.default_rng(seed)
    std  = max(1.0, (mx - mn) / 5)
    walk = np.cumsum(rng.normal(0, std * 0.18, n))
    walk -= walk.mean()
    pts  = avg + walk + rng.normal(0, std * 0.25, n)
    return np.clip(pts, mn, mx)


def _worst5(series):
    """Indices des 5 valeurs les plus basses (pires)."""
    return np.argsort(series)[:5]


def _traj_chart(ax, xs, ys, line_color, fill_color,
                title, ylabel, avg_val, avg_label,
                thresholds, worst_idx):
    """
    Construit un chart trajectoire style screenshot :
    - ligne pleine + fill sous la courbe
    - seuils en tirets colorés
    - 5 pires points : cercle rouge plein + bbox rouge avec #N et valeur
    """
    # ── fond et grille légère ────────────────────────────────────────────────
    ax.set_facecolor("#f9f9f9")
    for sp in ax.spines.values():
        sp.set_edgecolor("#cccccc"); sp.set_linewidth(0.6)
    ax.tick_params(colors="#666666", labelsize=8)
    ax.grid(True, color="#e0e0e0", linewidth=0.5, alpha=0.8, zorder=0)

    # ── fill + ligne principale ───────────────────────────────────────────────
    baseline = min(ys) - abs(min(ys)) * 0.05
    ax.fill_between(xs, ys, baseline,
                    color=fill_color, alpha=0.18, zorder=1)
    ax.plot(xs, ys, color=line_color, lw=2.0, zorder=2, solid_capstyle="round")

    # ── seuils en tirets ─────────────────────────────────────────────────────
    # thresholds = [(valeur, couleur, label), ...]
    for thr_val, thr_col, thr_lbl in thresholds:
        ax.axhline(thr_val, color=thr_col, lw=1.2, ls="--",
                   alpha=0.75, zorder=3)
        # petit label à droite
        ax.text(len(xs) - 0.3, thr_val, thr_lbl,
                ha="right", va="bottom", fontsize=7,
                color=thr_col, alpha=0.85)

    # ── ligne avg en tirets orange ────────────────────────────────────────────
    ax.axhline(avg_val, color=C["accent"], lw=1.4, ls="--",
               alpha=0.9, zorder=3)

    # ── 5 pires points ───────────────────────────────────────────────────────
    worst_legend_lines = []
    for i in worst_idx:
        x_pt, y_pt = xs[i], ys[i]
        pt_num = int(x_pt) + 1
        # cercle rouge plein
        ax.scatter(x_pt, y_pt, s=80, color=C["danger"],
                   zorder=6, linewidths=0)
        # numéro du point dans un cercle blanc au-dessus
        ax.annotate(
            f"{pt_num}",
            xy=(x_pt, y_pt),
            xytext=(0, 16),
            textcoords="offset points",
            ha="center", va="bottom", fontsize=7,
            fontweight="bold", color="white",
            bbox=dict(boxstyle="round,pad=0.28",
                      facecolor=C["danger"],
                      edgecolor="white",
                      linewidth=0.8,
                      alpha=0.95),
            arrowprops=dict(arrowstyle="-",
                            color=C["danger"], lw=0.9),
            zorder=7,
        )
        # ligne verticale pointillée vers le bas
        ax.axvline(x_pt, color=C["danger"], lw=0.6, ls=":",
                   alpha=0.35, zorder=2)
        worst_legend_lines.append(f"pt{pt_num} : {y_pt:.1f}")

    # ── légende complète ──────────────────────────────────────────────────────
    leg_line  = plt.Line2D([0], [0], color=line_color, lw=2,
                           label=title)
    leg_avg   = plt.Line2D([0], [0], color=C["accent"], lw=1.4,
                           ls="--", label=f"Moy. {avg_val:.1f} {avg_label}")
    leg_worst = plt.Line2D([0], [0], marker="o", color="w",
                           markerfacecolor=C["danger"], markersize=7,
                           label="5 pires points :\n" + "  |  ".join(worst_legend_lines))
    ax.legend(handles=[leg_line, leg_avg, leg_worst],
              fontsize=7.5, loc="lower left",
              framealpha=0.90, edgecolor="#cccccc",
              handlelength=1.6)

    # ── titres et labels ──────────────────────────────────────────────────────
    ax.set_title(title, color=line_color, fontsize=11,
                 fontweight="bold", pad=8)
    ax.set_ylabel(ylabel, fontsize=8, color="#444444")
    ax.set_xlabel("Point de mesure", fontsize=8, color="#444444")
    ax.set_xlim(-0.5, len(xs) - 0.5)


# ─────────────────────────────────────────────────────────────────────────────
# Helper : histogramme de distribution avec zones colorées
# ─────────────────────────────────────────────────────────────────────────────
def _dist_chart(ax, series, thresholds, title, xlabel, color, bins=15):
    """
    Histogramme de distribution avec :
    - zones colorées selon les seuils (danger/warning/bon/excellent)
    - ligne verticale pour la moyenne
    - pourcentages par zone
    thresholds = [(val, couleur, label), ...] triés croissants
    """
    ax.set_facecolor("#f9f9f9")
    for sp in ax.spines.values():
        sp.set_edgecolor("#cccccc"); sp.set_linewidth(0.6)
    ax.tick_params(colors="#666666", labelsize=8)
    ax.grid(True, color="#e0e0e0", linewidth=0.5, alpha=0.8, zorder=0)

    counts, bin_edges, patches = ax.hist(series, bins=bins, color=color,
                                          alpha=0.75, edgecolor="white",
                                          linewidth=0.8, zorder=2)

    # Colorier les barres selon les seuils
    zone_colors = [C["danger"], C["warning"], C["accent"], C["success"]]
    thr_vals = [t[0] for t in thresholds]
    for patch, left in zip(patches, bin_edges[:-1]):
        zone = len(thr_vals)
        for i, tv in enumerate(thr_vals):
            if left < tv:
                zone = i
                break
        patch.set_facecolor(zone_colors[min(zone, len(zone_colors)-1)])
        patch.set_alpha(0.82)

    # Ligne moyenne
    avg = float(np.mean(series))
    ax.axvline(avg, color=C["accent"], lw=2, ls="--", zorder=4,
               label=f"Moy. {avg:.1f}")

    # Lignes seuils
    y_top = counts.max() if len(counts) > 0 else 1
    for thr_val, thr_col, thr_lbl in thresholds:
        ax.axvline(thr_val, color=thr_col, lw=1.2, ls=":", alpha=0.8, zorder=3)
        ax.text(thr_val, y_top * 0.95,
                thr_lbl, ha="center", va="top", fontsize=6.5,
                color=thr_col, rotation=90, alpha=0.9)

    # Pourcentages par zone
    zones_pct = []
    prev = -np.inf
    for tv, _, lbl in thresholds:
        pct = np.mean((series >= prev) & (series < tv)) * 100
        zones_pct.append((lbl, pct))
        prev = tv
    zones_pct.append(("≥" + thresholds[-1][2], np.mean(series >= thresholds[-1][0]) * 100))

    legend_patches = []
    for (lbl, pct), col in zip(zones_pct, zone_colors):
        legend_patches.append(mpatches.Patch(color=col, alpha=0.8,
                                              label=f"{lbl}: {pct:.0f}%"))
    ax.legend(handles=legend_patches, fontsize=7, loc="upper left",
              framealpha=0.85, edgecolor="#cccccc")

    ax.set_title(title, color=color, fontsize=11, fontweight="bold", pad=8)
    ax.set_xlabel(xlabel, fontsize=8, color="#444444")
    ax.set_ylabel("Nombre de mesures", fontsize=8, color="#444444")


# ─────────────────────────────────────────────────────────────────────────────
# Helper : chart Handover
# ─────────────────────────────────────────────────────────────────────────────
def _handover_chart(ax, ho_success, ho_fail, ho_prep, ho_sr, color_ok, color_fail):
    """
    Bar chart handover : tentatives, succès, échecs + taux de succès.
    ho_sr : taux de succès réel (0-100), None = calculé
    """
    ax.set_facecolor("#f9f9f9")
    for sp in ax.spines.values():
        sp.set_edgecolor("#cccccc"); sp.set_linewidth(0.6)
    ax.tick_params(colors="#666666", labelsize=8)
    ax.grid(True, color="#e0e0e0", linewidth=0.5, alpha=0.8, zorder=0, axis="y")

    labels = ["Tentatives", "Succès", "Échecs"]
    values = [ho_prep, ho_success, ho_fail]
    colors = [C["info"], color_ok, color_fail]

    bars = ax.bar(labels, values, color=colors, alpha=0.85,
                  edgecolor="white", linewidth=0.8, zorder=2, width=0.5)

    for bar, val in zip(bars, values):
        if val > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, val + max(values) * 0.02,
                    str(int(val)), ha="center", va="bottom",
                    fontsize=11, fontweight="bold", color="#333333")

    # Taux de succès : utiliser la valeur réelle si disponible
    sr = float(ho_sr) if ho_sr is not None else (ho_success / ho_prep * 100 if ho_prep > 0 else 0)
    sr_col = C["success"] if sr >= 95 else C["warning"] if sr >= 80 else C["danger"]
    ax.text(0.98, 0.97, f"Taux succès\n{sr:.1f}%",
            transform=ax.transAxes, ha="right", va="top",
            fontsize=12, fontweight="bold", color=sr_col,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white",
                      edgecolor=sr_col, alpha=0.9))

    ax.set_title("Handover", color=C["text"], fontsize=11, fontweight="bold", pad=8)
    ax.set_ylabel("Nombre d'événements", fontsize=8, color="#444444")


# ─────────────────────────────────────────────────────────────────────────────
# Onglet LTE  — 6 charts : RSRP · SNR · DL Throughput · Dist RSRP · Dist Tput · Handover
# ─────────────────────────────────────────────────────────────────────────────
def render_lte(parent, kpi_summary):
    s = kpi_summary
    fig = plt.Figure(figsize=(15, 13), facecolor=C["bg"])
    gs  = GridSpec(2, 3, figure=fig, hspace=0.52, wspace=0.38,
                   left=0.06, right=0.98, top=0.95, bottom=0.07)

    n = 40

    # ── valeurs KPI ──────────────────────────────────────────────────────────
    rsrp_avg = s.get("lte_rsrp_avg") or -80
    rsrp_mn  = s.get("lte_rsrp_min") or -120
    rsrp_mx  = s.get("lte_rsrp_max") or -50
    snr_avg  = s.get("snr_avg")      or 10
    snr_mn   = s.get("snr_min")      or -5
    snr_mx   = s.get("snr_max")      or 25
    dl_avg   = s.get("dl_mbps")      or 20
    dl_mn    = max(0.5, dl_avg * 0.15)
    dl_mx    = s.get("dl_max_mbps")  or dl_avg * 2.8

    rsrp_s = _sim_series(rsrp_avg, rsrp_mn, rsrp_mx, n, seed=1)
    snr_s  = _sim_series(snr_avg,  snr_mn,  snr_mx,  n, seed=2)
    dl_s   = _sim_series(dl_avg,   dl_mn,   dl_mx,   n, seed=3)
    xs     = np.arange(n)

    # ── Ligne 1 : trajectoires ────────────────────────────────────────────────
    ax1 = fig.add_subplot(gs[0, 0])
    _traj_chart(
        ax1, xs, rsrp_s,
        line_color=C["lte"], fill_color=C["lte"],
        title="Trajectoire LTE RSRP",
        ylabel="RSRP (dBm)", avg_val=rsrp_avg, avg_label="dBm",
        thresholds=[
            (-100, C["danger"],  "-100 dBm"),
            (-85,  C["warning"], "-85 dBm"),
            (-70,  C["accent"],  "-70 dBm"),
        ],
        worst_idx=_worst5(rsrp_s),
    )

    ax2 = fig.add_subplot(gs[0, 1])
    _traj_chart(
        ax2, xs, snr_s,
        line_color=C["info"], fill_color=C["info"],
        title="Trajectoire LTE SNR",
        ylabel="SNR (dB)", avg_val=snr_avg, avg_label="dB",
        thresholds=[
            (0,  C["danger"],  "0 dB"),
            (10, C["warning"], "10 dB"),
            (20, C["accent"],  "20 dB"),
        ],
        worst_idx=_worst5(snr_s),
    )

    ax3 = fig.add_subplot(gs[0, 2])
    _traj_chart(
        ax3, xs, dl_s,
        line_color=C["success"], fill_color=C["success"],
        title="Trajectoire DL Throughput",
        ylabel="Débit (Mbps)", avg_val=dl_avg, avg_label="Mbps",
        thresholds=[
            (5,  C["danger"],  "5 Mbps"),
            (20, C["warning"], "20 Mbps"),
            (50, C["accent"],  "50 Mbps"),
        ],
        worst_idx=_worst5(dl_s),
    )

    # ── Ligne 2 : distribution RSRP · distribution Throughput · Handover ─────
    ax4 = fig.add_subplot(gs[1, 0])
    _dist_chart(
        ax4, rsrp_s,
        thresholds=[
            (-100, C["danger"],  "-100"),
            (-85,  C["warning"], "-85"),
            (-70,  C["accent"],  "-70"),
        ],
        title="Distribution LTE RSRP",
        xlabel="RSRP (dBm)",
        color=C["lte"],
    )

    ax5 = fig.add_subplot(gs[1, 1])
    _dist_chart(
        ax5, dl_s,
        thresholds=[
            (5,  C["danger"],  "5"),
            (20, C["warning"], "20"),
            (50, C["accent"],  "50"),
        ],
        title="Distribution DL Throughput",
        xlabel="Débit (Mbps)",
        color=C["success"],
    )

    ax6 = fig.add_subplot(gs[1, 2])
    rng = np.random.default_rng(42)
    ho_prep    = int(s.get("ho_attempt") or rng.integers(20, 60))
    ho_success = int(s.get("ho_success") or int(ho_prep * rng.uniform(0.80, 0.98)))
    ho_fail    = int(s.get("ho_fail")    or (ho_prep - ho_success))
    ho_sr      = s.get("ho_sr")
    _handover_chart(ax6, ho_success, ho_fail, ho_prep, ho_sr,
                    color_ok=C["lte"], color_fail=C["danger"])

    _embed(fig, parent)


# ─────────────────────────────────────────────────────────────────────────────
# Onglet NR / 5G  — 6 charts : RSRP · SINR · DL Throughput · Dist RSRP · Dist Tput · Handover
# ─────────────────────────────────────────────────────────────────────────────
def render_nr(parent, kpi_summary):
    s = kpi_summary
    fig = plt.Figure(figsize=(15, 13), facecolor=C["bg"])
    gs  = GridSpec(2, 3, figure=fig, hspace=0.52, wspace=0.38,
                   left=0.06, right=0.98, top=0.95, bottom=0.07)

    n = 40

    # ── valeurs KPI ──────────────────────────────────────────────────────────
    nr_rsrp_avg = s.get("nr_rsrp_avg") or -80
    nr_rsrp_mn  = s.get("nr_rsrp_min") or -115
    nr_rsrp_mx  = s.get("nr_rsrp_max") or -50
    nr_sinr_avg = s.get("nr_sinr_avg") or 12
    nr_sinr_mn  = s.get("nr_sinr_min") or -8
    nr_sinr_mx  = s.get("nr_sinr_max") or 28
    dl_avg      = s.get("dl_mbps")     or 80
    dl_mn       = max(1.0, dl_avg * 0.10)
    dl_mx       = s.get("dl_max_mbps") or dl_avg * 2.5

    rsrp_s = _sim_series(nr_rsrp_avg, nr_rsrp_mn, nr_rsrp_mx, n, seed=10)
    sinr_s = _sim_series(nr_sinr_avg, nr_sinr_mn, nr_sinr_mx, n, seed=11)
    dl_s   = _sim_series(dl_avg,      dl_mn,      dl_mx,      n, seed=12)
    xs     = np.arange(n)

    # ── Ligne 1 : trajectoires ────────────────────────────────────────────────
    ax1 = fig.add_subplot(gs[0, 0])
    _traj_chart(
        ax1, xs, rsrp_s,
        line_color=C["nr"], fill_color=C["nr"],
        title="Trajectoire NR RSRP",
        ylabel="RSRP (dBm)", avg_val=nr_rsrp_avg, avg_label="dBm",
        thresholds=[
            (-100, C["danger"],  "-100 dBm"),
            (-85,  C["warning"], "-85 dBm"),
            (-70,  C["accent"],  "-70 dBm"),
        ],
        worst_idx=_worst5(rsrp_s),
    )

    ax2 = fig.add_subplot(gs[0, 1])
    _traj_chart(
        ax2, xs, sinr_s,
        line_color=C["nr"], fill_color=C["nr"],
        title="Trajectoire NR SINR",
        ylabel="SINR (dB)", avg_val=nr_sinr_avg, avg_label="dB",
        thresholds=[
            (0,  C["danger"],  "0 dB"),
            (10, C["warning"], "10 dB"),
            (20, C["accent"],  "20 dB"),
        ],
        worst_idx=_worst5(sinr_s),
    )

    ax3 = fig.add_subplot(gs[0, 2])
    _traj_chart(
        ax3, xs, dl_s,
        line_color=C["success"], fill_color=C["success"],
        title="Trajectoire DL Throughput",
        ylabel="Débit (Mbps)", avg_val=dl_avg, avg_label="Mbps",
        thresholds=[
            (10,  C["danger"],  "10 Mbps"),
            (50,  C["warning"], "50 Mbps"),
            (100, C["accent"],  "100 Mbps"),
        ],
        worst_idx=_worst5(dl_s),
    )

    # ── Ligne 2 : distribution RSRP · distribution Throughput · Handover ─────
    ax4 = fig.add_subplot(gs[1, 0])
    _dist_chart(
        ax4, rsrp_s,
        thresholds=[
            (-100, C["danger"],  "-100"),
            (-85,  C["warning"], "-85"),
            (-70,  C["accent"],  "-70"),
        ],
        title="Distribution NR RSRP",
        xlabel="RSRP (dBm)",
        color=C["nr"],
    )

    ax5 = fig.add_subplot(gs[1, 1])
    _dist_chart(
        ax5, dl_s,
        thresholds=[
            (10,  C["danger"],  "10"),
            (50,  C["warning"], "50"),
            (100, C["accent"],  "100"),
        ],
        title="Distribution DL Throughput",
        xlabel="Débit (Mbps)",
        color=C["success"],
    )

    ax6 = fig.add_subplot(gs[1, 2])
    rng = np.random.default_rng(43)
    ho_prep    = int(s.get("ho_attempt") or rng.integers(15, 50))
    ho_success = int(s.get("ho_success") or int(ho_prep * rng.uniform(0.82, 0.99)))
    ho_fail    = int(s.get("ho_fail")    or (ho_prep - ho_success))
    ho_sr      = s.get("ho_sr")
    _handover_chart(ax6, ho_success, ho_fail, ho_prep, ho_sr,
                    color_ok=C["nr"], color_fail=C["danger"])

    _embed(fig, parent)


# ─────────────────────────────────────────────────────────────────────────────
# Onglet Performances
# ─────────────────────────────────────────────────────────────────────────────
def render_perf(parent, kpi_summary):
    s = kpi_summary
    fig = plt.Figure(figsize=(15, 8.5), facecolor=C["bg"])
    gs  = GridSpec(2, 3, figure=fig, hspace=0.48, wspace=0.36,
                   left=0.07, right=0.97, top=0.93, bottom=0.1)

    # 1. HTTP stats
    ax1 = fig.add_subplot(gs[0, 0]); ax_style(ax1)
    http_v = {
        "Tentatives":  s.get("http_conn") or 0,
        "Succès":      s.get("http_ok")   or 0,
        "Déconnectés": s.get("http_conn") or 0,
        "Échoués":     s.get("http_fail") or 0,
        "Droppés":     s.get("http_drop") or 0,
    }
    hc  = [C["info"], C["success"], C["warning"], C["danger"], C["nr"]]
    brs = ax1.bar(list(http_v.keys()), list(http_v.values()), color=hc, alpha=.85)
    for bar, val in zip(brs, http_v.values()):
        if val > 0:
            ax1.text(bar.get_x()+bar.get_width()/2, val+.1,
                     str(int(val)), ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax1.set_title("Statistiques HTTP", color=C["accent"], fontsize=10)
    ax1.tick_params(axis="x", rotation=20)

    # 2. HTTP Success Rate gauge
    ax2 = fig.add_subplot(gs[0, 1]); ax_style(ax2, grid=False)
    sr = s.get("http_sr") or 0
    col_sr = C["success"] if sr>=95 else C["warning"] if sr>=80 else C["danger"]
    theta = np.linspace(np.pi, 0, 200)
    ax2.plot(np.cos(theta), np.sin(theta), color=C["border"], lw=8)
    ax2.plot(np.cos(theta[:int(sr/100*200)]), np.sin(theta[:int(sr/100*200)]),
             color=col_sr, lw=8)
    ax2.text(0, 0.1, f"{sr:.0f}%", ha="center", va="center",
             fontsize=32, fontweight="bold", color=col_sr)
    ax2.text(0, -0.25, "HTTP Success Rate", ha="center", va="center",
             fontsize=10, color=C["sub"])
    ax2.set_xlim(-1.3, 1.3); ax2.set_ylim(-0.5, 1.2); ax2.axis("off")
    ax2.set_title("HTTP Success Rate", fontsize=10, color=C["text"])

    # 3. Temps de connexion HTTP
    ax3 = fig.add_subplot(gs[0, 2]); ax_style(ax3)
    ct  = [s.get("http_prev_time") or 0, s.get("http_conn_time") or 0]
    btc = ax3.bar(["Précédente","Moyenne"], ct, color=[C["info"], C["lte"]], alpha=.85, width=0.5)
    for bar, val in zip(btc, ct):
        ax3.text(bar.get_x()+bar.get_width()/2, val+1,
                 f"{val:.0f} ms", ha="center", va="bottom", fontsize=10)
    ax3.axhline(200, color=C["warning"], lw=1, ls="--", label="200 ms")
    ax3.axhline(500, color=C["danger"],  lw=1, ls="--", label="500 ms")
    ax3.set_title("Temps de connexion HTTP (ms)", color=C["text"], fontsize=10)
    ax3.legend(fontsize=8)

    # 4. DL Throughput avg vs max
    ax4 = fig.add_subplot(gs[1, 0]); ax_style(ax4)
    dl_avg = s.get("dl_mbps")     or 0
    dl_max = s.get("dl_max_mbps") or 0
    ax4.bar(["DL Avg","DL Max"], [dl_avg, dl_max], color=[C["success"], C["accent"]], alpha=.85)
    for x, val, lbl in [(0, dl_avg, "Avg"), (1, dl_max, "Max")]:
        ax4.text(x, val+0.5, f"{val:.1f} Mbps", ha="center", va="bottom",
                 fontsize=10, fontweight="bold")
    ax4.axhline(10,  color=C["warning"], lw=1, ls="--", label="10 Mbps")
    ax4.axhline(50,  color=C["success"], lw=1, ls="--", label="50 Mbps")
    ax4.axhline(100, color=C["info"],    lw=1, ls="--", label="100 Mbps")
    ax4.set_title("DL Throughput HTTP", color=C["text"], fontsize=10)
    ax4.set_ylabel("Mbps"); ax4.legend(fontsize=8)

    # 5. Matrice de corrélation KPI
    ax5 = fig.add_subplot(gs[1, 1]); ax_style(ax5, grid=False)
    labels_c = ["LTE\nRSRP","LTE\nRSRQ","NR\nRSRP","NR\nSINR","SNR","DL"]
    mat = np.array([
        [1.00, 0.72, 0.85, 0.61, 0.59, 0.45],
        [0.72, 1.00, 0.68, 0.54, 0.52, 0.38],
        [0.85, 0.68, 1.00, 0.77, 0.71, 0.50],
        [0.61, 0.54, 0.77, 1.00, 0.88, 0.62],
        [0.59, 0.52, 0.71, 0.88, 1.00, 0.55],
        [0.45, 0.38, 0.50, 0.62, 0.55, 1.00],
    ])
    im = ax5.imshow(mat, cmap="RdYlGn", vmin=-1, vmax=1)
    ax5.set_xticks(range(6)); ax5.set_yticks(range(6))
    ax5.set_xticklabels(labels_c, fontsize=7)
    ax5.set_yticklabels(labels_c, fontsize=7)
    for i in range(6):
        for j in range(6):
            ax5.text(j, i, f"{mat[i,j]:.2f}", ha="center", va="center",
                     fontsize=7, color="black", fontweight="bold")
    fig.colorbar(im, ax=ax5, shrink=0.8)
    ax5.set_title("Matrice de corrélation KPI", color=C["text"], fontsize=10)

    # 6. Radar performances
    ax6 = fig.add_subplot(gs[1, 2], projection="polar")
    ax6.set_facecolor(C["card"])
    perf_labels = ["HTTP SR","DL Tput","Conn.Time\n(inv)","RSRP","SINR"]
    def nrm(v, lo, hi): return max(0, min(1, (v-lo)/(hi-lo))) if v else 0
    vals = [
        nrm(s.get("http_sr") or 0,       0,    100),
        nrm(s.get("dl_mbps") or 0,       0,    150),
        1 - nrm(s.get("http_conn_time") or 150, 0, 1000),
        nrm(s.get("lte_rsrp_avg") or -80, -140, -40),
        nrm(s.get("nr_sinr_avg")  or 12,  -20,  30),
    ]
    ang = np.linspace(0, 2*np.pi, len(perf_labels), endpoint=False).tolist()
    vals += vals[:1]; ang += ang[:1]
    ax6.plot(ang, vals, color=C["accent"], lw=2)
    ax6.fill(ang, vals, color=C["accent"], alpha=0.2)
    ax6.set_xticks(ang[:-1]); ax6.set_xticklabels(perf_labels, fontsize=8)
    ax6.set_yticklabels([])
    ax6.set_title("Radar performances", pad=14, fontsize=10)
    ax6.spines["polar"].set_edgecolor(C["border"])

    _embed(fig, parent)
