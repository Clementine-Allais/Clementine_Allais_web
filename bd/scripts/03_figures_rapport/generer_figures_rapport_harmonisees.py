# ==============================================================================
# Générateur Unifié des Figures du Rapport & Preprint — Charte Garamond Sobre
# Projet BD : "La planche de bande dessinée ou unicité reproductible"
#
# Charte graphique unique (alignée sur les graphiques LaTeX du manuscrit) :
#   - Police       : Garamond (serif) + STIX math, zéro encadré commentaire
#   - Palette      : Bleu ardoise (#24527A), Bordeaux (#923232), Gris ardoise (#6E7B8B),
#                    Sable/Ocre doux (#C79A5B / #F3ECE1), Gris perle (#D5D9DF)
#   - Axes         : Fond blanc pur, spines haut/droite masqués, grille fine #E5E7EB
#   - Significatif : Point plein si p < 0,05 ; point évidé (fond blanc) si ns
#   - Données      : 100 % synchronisé sur Master v2 (IPC INSEE 2015=100,00) et
#                    les notebooks exécutés 01a à 08 (modèle intrinsèque sans maison)
#   - Exports      : PNG 300 DPI + PDF vectoriel dans figures/rapport_preprint/
#                    ET mise à jour harmonisée dans figures/analyses/ & cycle_marche/
# ==============================================================================

from pathlib import Path
import re
import warnings
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib as mpl
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data" / "03_processed"
OUT_PREPRINT = ROOT / "figures" / "rapport_preprint"
OUT_ANALYSES = ROOT / "figures" / "analyses"
OUT_CYCLE = ROOT / "figures" / "cycle_marche"
OUT_PREPRINT.mkdir(parents=True, exist_ok=True)
OUT_ANALYSES.mkdir(parents=True, exist_ok=True)
OUT_CYCLE.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------------------
# 1. CHARTE GRAPHIQUE UNIQUE (GARAMOND SOBRE — STYLE ÉDITORIAL PSL)
# ------------------------------------------------------------------------------
NAVY      = "#24527A"   # Primaire : Originaux, Planches, 2015-2022, Auteur
NAVY_SOFT = "#8FAAC2"   # Primaire atténué (non significatif en barres)
BURGUNDY  = "#923232"   # Secondaire : Albums EO, 2023-2026, Couleur/Femme
BURG_SOFT = "#CFA1A1"   # Secondaire atténué
SLATE     = "#5F6B7A"   # Neutre / Contrôle / Année
SAND      = "#C69B59"   # Accent sobre : Matérialité / Fenêtre
CREAM     = "#F3ECE1"   # Plage de fond douce (2012-2014)
PEARL     = "#D7DCE2"   # Part inexpliquée (résidu / expertise)
INK       = "#222222"   # Texte principal
MUTED     = "#555555"   # Texte secondaire / légendes
GRID      = "#E5E7EB"   # Grille fine

mpl.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Garamond", "EB Garamond", "Georgia", "Times New Roman"],
    "mathtext.fontset": "stix",
    "axes.edgecolor": "#4A4A4A",
    "axes.linewidth": 0.75,
    "axes.labelcolor": INK,
    "axes.titlesize": 12,
    "axes.labelsize": 11,
    "xtick.color": INK,
    "ytick.color": INK,
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 9.8,
    "legend.frameon": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

def style_ax(ax, grid_axis="y", zero_x=False, zero_y=False):
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    if grid_axis:
        ax.grid(axis=grid_axis, linestyle="--", linewidth=0.6, color=GRID, zorder=0)
        ax.set_axisbelow(True)
    if zero_x:
        ax.axvline(0, color="#666666", linestyle="--", linewidth=0.85, zorder=1)
    if zero_y:
        ax.axhline(0, color="#666666", linestyle="--", linewidth=0.85, zorder=1)

def save_fig(fig, stem, extra_png_paths=None):
    p_png = OUT_PREPRINT / f"{stem}.png"
    p_pdf = OUT_PREPRINT / f"{stem}.pdf"
    fig.savefig(p_png, dpi=300, bbox_inches="tight", facecolor="white")
    fig.savefig(p_pdf, bbox_inches="tight", facecolor="white")
    if extra_png_paths:
        for ep in extra_png_paths:
            fig.savefig(ep, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"  [OK] {stem}.png (+ .pdf)")

def fmt_eur(x):
    return f"{int(round(x)):,}".replace(",", "\u202f") + " €"

def fmt_int(x):
    return f"{int(round(x)):,}".replace(",", "\u202f")

def fmt_p_fr(p):
    if p < 0.0001:
        return "< 0,0001"
    return f"{p:.4f}".replace(".", ",")

def fmt_pct(v, signed=True, dec=1, unit=" %"):
    s = f"{v:+.{dec}f}" if signed else f"{v:.{dec}f}"
    return s.replace("-", "\u2212").replace(".", ",") + unit

def fit_fe_within(d, y_col, x_cols, cat_cols, group_col="auteur_canonique"):
    sub = d[[y_col, group_col] + x_cols + cat_cols].dropna().copy()
    sub = sub[sub[group_col].isin(sub[group_col].value_counts()[lambda s: s >= 2].index)].copy()
    X = sub[x_cols].astype(float).copy()
    for c in cat_cols:
        dm = pd.get_dummies(sub[c].astype(str), prefix=c, drop_first=True, dtype=float)
        X = pd.concat([X, dm], axis=1)
    y = sub[y_col].astype(float)
    g = sub[group_col]
    y_w = y - y.groupby(g).transform("mean")
    X_w = X - X.groupby(g).transform("mean")
    keep = X_w.std() > 1e-10
    X_w = X_w.loc[:, keep]
    m = sm.OLS(y_w, X_w).fit(cov_type="cluster", cov_kwds={"groups": g})
    return m, sub

# ------------------------------------------------------------------------------
# 2. CHARGEMENT DES DONNÉES MASTER v2 + VISION
# ------------------------------------------------------------------------------
print("Chargement des données Master v2 et Vision...")
df = pd.read_parquet(DATA_DIR / "bd_master_standardise.parquet")
vis = pd.read_parquet(DATA_DIR / "planches_vision_features.parquet")
orig = df[df["est_oeuvre_originale"] == True].copy()
orig_v = orig[orig["prix_reel_2025"] > 0].copy()

# ==============================================================================
# FIGURE 1 (p. 9) — Dimensions à l'échelle, prix médians et taux de vente (NB 04)
# ==============================================================================
def make_fig_01():
    pl = df[(df["nature_lot"] == "planche_originale") & df["surface_cm2"].notna() & (~df["surface_hors_norme"].fillna(False))].copy()
    bins = [0, 900, 1400, 2000, 1e9]
    labels = ["< 900", "900–1 400", "1 400–2 000", "≥ 2 000"]
    pl["fmt"] = pd.cut(pl["surface_cm2"], bins=bins, labels=labels, right=False)
    # Hauteur & largeur médianes (h = max, w = min)
    h_val = np.maximum(pl["hauteur_cm"].fillna(0), pl["largeur_cm"].fillna(0))
    w_val = np.minimum(pl["hauteur_cm"].fillna(0), pl["largeur_cm"].fillna(0))
    pl["h_max"] = np.where((pl["hauteur_cm"] > 0) & (pl["largeur_cm"] > 0), h_val, np.nan)
    pl["w_min"] = np.where((pl["hauteur_cm"] > 0) & (pl["largeur_cm"] > 0), w_val, np.nan)

    rows = []
    for lb in labels:
        g = pl[pl["fmt"] == lb]
        gv = g[g["prix_reel_2025"] > 0]
        gs = g[g["eligible_hurdle_stage1"] == True]
        rows.append({
            "h": g["h_max"].median(),
            "w": g["w_min"].median(),
            "n": len(g),
            "med": gv["prix_reel_2025"].median(),
            "taux": gs["est_vendu"].mean() * 100,
        })

    fig, ax = plt.subplots(figsize=(9.2, 4.4))
    ax.set_xlim(-2.6, 8.6)
    ax.set_ylim(-2.55, 3.65)
    ax.axis("off")

    scale = 0.052  # cm -> coord
    xs = [0.4, 2.55, 4.85, 7.25]
    baseline_y = 0.25

    for x_c, r in zip(xs, rows):
        rw = r["w"] * scale
        rh = r["h"] * scale
        rect = Rectangle((x_c - rw / 2, baseline_y), rw, rh,
                         facecolor="#F4F6F9", edgecolor=NAVY, linewidth=1.15)
        ax.add_patch(rect)

    # Ligne de base sous les feuilles
    ax.plot([-2.3, 8.4], [baseline_y, baseline_y], color="#666666", lw=0.75)

    # Étiquettes de lignes à gauche
    row_y = [-0.25, -0.82, -1.42, -2.02]
    row_lbls = ["Dimensions (cm)", "Planches", "Prix médian", "Taux de vente"]
    for y_r, lbl in zip(row_y, row_lbls):
        ax.text(-2.25, y_r, lbl, ha="left", va="center", fontsize=10.5, style="italic", color=MUTED)

    # Séparateurs discrets
    ax.plot([-2.3, 8.4], [-1.12, -1.12], color=GRID, lw=0.7)
    ax.plot([-2.3, 8.4], [-1.72, -1.72], color=GRID, lw=0.7)

    for x_c, r in zip(xs, rows):
        dim_txt = f"{r['h']:.1f} × {r['w']:.1f}".replace(".", ",")
        ax.text(x_c, row_y[0], dim_txt, ha="center", va="center", fontsize=10.5, color=INK)
        ax.text(x_c, row_y[1], fmt_int(r["n"]), ha="center", va="center", fontsize=10.5, color=INK)
        ax.text(x_c, row_y[2], fmt_eur(r["med"]), ha="center", va="center", fontsize=11, fontweight="bold", color=BURGUNDY)
        ax.text(x_c, row_y[3], f"{r['taux']:.1f} %".replace(".", ","), ha="center", va="center", fontsize=10.5, color=INK)

    save_fig(fig, "fig_01_formats_planches")

# ==============================================================================
# FIGURE 4 (p. 19) — Schuiten vs Pratt (confrontation à Piette, NB 04)
# ==============================================================================
def make_fig_04():
    items = [
        ("François Schuiten", "Illustrations en couleur", 11, 24427, 25537, 32834, BURGUNDY),
        ("François Schuiten", "Planches en noir et blanc", 40, 3461, 5491, 8468, NAVY),
        ("Hugo Pratt", "Illustrations en couleur", 19, 7494, 16854, 31583, BURGUNDY),
        ("Hugo Pratt", "Planches en noir et blanc", 63, 5504, 13409, 25292, NAVY),
    ]
    fig, ax = plt.subplots(figsize=(9.2, 3.7))
    ys = [3.2, 2.35, 1.05, 0.2]

    # Headers
    ax.text(-21500, 4.05, "Catégorie d'œuvre", ha="left", va="center", fontsize=10, style="italic", color=MUTED)
    ax.text(-2600, 4.05, "Lots", ha="right", va="center", fontsize=10, style="italic", color=MUTED)
    ax.text(17500, 4.05, "Prix en euros de 2025 (Q25 – Médiane – Q75)", ha="center", va="center", fontsize=10, style="italic", color=MUTED)
    ax.text(44000, 4.05, "Médiane", ha="right", va="center", fontsize=10, style="italic", color=MUTED)
    ax.axhline(3.75, color=GRID, lw=0.8)

    # Group titles
    ax.text(-21500, 3.55, "François Schuiten", ha="left", va="center", fontsize=11, fontweight="bold", color=INK)
    ax.text(-21500, 1.42, "Hugo Pratt", ha="left", va="center", fontsize=11, fontweight="bold", color=INK)
    ax.axhline(1.75, color=GRID, lw=0.7)

    for y, (_, lbl, n, q1, med, q3, col) in zip(ys, items):
        ax.text(-20500, y, lbl, ha="left", va="center", fontsize=10.3, color=INK)
        ax.text(-2600, y, str(n), ha="right", va="center", fontsize=10.3, color=MUTED)
        ax.plot([q1, q3], [y, y], color=col, lw=3.2, solid_capstyle="round", alpha=0.82, zorder=3)
        ax.scatter([med], [y], color=col, s=55, zorder=4, edgecolors="white", linewidths=0.9)
        ax.text(44000, y, fmt_eur(med), ha="right", va="center", fontsize=10.5, fontweight="bold", color=col)

    for gx in [0, 10000, 20000, 30000]:
        ax.plot([gx, gx], [-0.25, 3.65], color=GRID, ls="--", lw=0.65, zorder=0)
        ax.text(gx, -0.52, fmt_int(gx), ha="center", va="top", fontsize=9.8, color=MUTED)
    ax.plot([0, 35000], [-0.25, -0.25], color="#555555", lw=0.75)

    ax.set_xlim(-22000, 45000)
    ax.set_ylim(-0.9, 4.35)
    ax.axis("off")
    save_fig(fig, "fig_04_schuiten_vs_pratt")

# ==============================================================================
# FIGURE 7 (p. 29) — Indice hédonique réel Originaux vs Albums EO (NB 03)
# ==============================================================================
def make_fig_07():
    # Exactement le même filtre et la même spécification que NB 03 Cell 5
    vend = df[df["vente_annee"].between(2005, 2025) & df["prix_hors_frais"].notna() & (df["prix_hors_frais"] > 0)].copy()
    txt = (vend["titre_brut"].fillna("") + " " + vend["description_propre"].fillna("")).str.lower()
    vend["is_eo"] = txt.str.contains(
        r"\be\.?o\.?\b|édition originale|edition originale|1ère édition|première édition|1re édition",
        regex=True
    )
    vend["is_lot_groupe"] = txt.str.contains(
        r"\bensemble\b|\blots? de \d|\bréunion\b|\bsérie complète\b|\b\d+\s*(?:albums|tomes|volumes)\b",
        regex=True
    )

    def hedonic_idx(sub_df, base_year=2008, min_author_n=10, include_nature=False):
        d = sub_df[sub_df["vente_annee"].between(2005, 2025) & sub_df["auteur_canonique"].notna()].copy()
        vc = d["auteur_canonique"].value_counts()
        d = d[d["auteur_canonique"].isin(vc[vc >= min_author_n].index)].copy()
        d["log_p_reel"] = np.log(d["prix_reel_2025"])
        d["ded_int"] = d["dedicace"].fillna(False).astype(float)
        d["grp_int"] = d["is_lot_groupe"].astype(float)
        yr_cols = []
        for yr in range(2005, 2026):
            if yr != base_year:
                cn = f"yr_{yr}"
                d[cn] = (d["vente_annee"] == yr).astype(float)
                yr_cols.append(cn)
        m_dum = pd.get_dummies(d["maison"], prefix="m", drop_first=True, dtype=float)
        X_parts = [d[yr_cols + ["ded_int", "grp_int"]], m_dum]
        if include_nature:
            X_parts.append(pd.get_dummies(d["nature_lot"], prefix="nat", drop_first=True, dtype=float))
        X = pd.concat(X_parts, axis=1)
        y = d["log_p_reel"]
        g = d["auteur_canonique"]
        X_dm = X - X.groupby(g).transform("mean")
        y_dm = y - y.groupby(g).transform("mean")
        mod = sm.OLS(y_dm, X_dm).fit(cov_type="HC1")
        n_obs = len(d)
        n_groups = g.nunique()
        dof_scale = np.sqrt((n_obs - X.shape[1]) / max(n_obs - X.shape[1] - n_groups, 1))
        out = {base_year: (100.0, 100.0, 100.0)}
        for yr in range(2005, 2026):
            if yr == base_year:
                continue
            cn = f"yr_{yr}"
            b = mod.params[cn]
            se = mod.bse[cn] * dof_scale
            out[yr] = (100 * np.exp(b), 100 * np.exp(b - 1.96 * se), 100 * np.exp(b + 1.96 * se))
        return out, n_obs

    idx_o, n_o = hedonic_idx(vend[vend["est_oeuvre_originale"] == True], include_nature=True)
    idx_a, n_a = hedonic_idx(vend[(vend["nature_lot"] == "album") & (vend["is_eo"] == True)], include_nature=False)
    print(f"    [Check Indice NB 03] Originaux N={n_o:,} (2014={idx_o[2014][0]:.1f}, 2022={idx_o[2022][0]:.1f}, 2025={idx_o[2025][0]:.1f}) | Albums EO N={n_a:,} (2019={idx_a[2019][0]:.1f}, 2025={idx_a[2025][0]:.1f})")

    yrs = list(range(2005, 2026))
    yo  = [idx_o[y][0] for y in yrs]; lo_o = [idx_o[y][1] for y in yrs]; hi_o = [idx_o[y][2] for y in yrs]
    ya  = [idx_a[y][0] for y in yrs]; lo_a = [idx_a[y][1] for y in yrs]; hi_a = [idx_a[y][2] for y in yrs]

    fig, ax = plt.subplots(figsize=(9.8, 4.7))
    ax.axvspan(2012, 2014, color=CREAM, alpha=0.95, zorder=0, label="Fenêtre 2012–2014")
    ax.axhline(100, color="#777777", ls="--", lw=0.85, zorder=1)

    ax.fill_between(yrs, lo_o, hi_o, color=NAVY, alpha=0.13, zorder=2)
    ax.plot(yrs, yo, color=NAVY, marker="o", markersize=4.8, lw=2.0, zorder=4,
            label=f"Œuvres originales (N = {fmt_int(n_o)})")

    ax.fill_between(yrs, lo_a, hi_a, color=BURGUNDY, alpha=0.12, zorder=2)
    ax.plot(yrs, ya, color=BURGUNDY, marker="s", markersize=4.4, lw=1.9, zorder=3,
            label=f"Albums en édition originale (N = {fmt_int(n_a)})")

    # Repères discrets aux points charnières (calculés dynamiquement)
    ax.annotate(f"{idx_o[2014][0]:.0f}", (2014, idx_o[2014][0]), xytext=(0, 8), textcoords="offset points",
                ha="center", fontsize=9.2, color=NAVY)
    ax.annotate(f"{idx_o[2022][0]:.0f}", (2022, idx_o[2022][0]), xytext=(0, 8), textcoords="offset points",
                ha="center", fontsize=9.5, fontweight="bold", color=NAVY)
    ax.annotate(f"{idx_o[2025][0]:.0f}", (2025, idx_o[2025][0]), xytext=(7, 0), textcoords="offset points",
                ha="left", va="center", fontsize=9.5, fontweight="bold", color=NAVY)
    ax.annotate(f"{idx_a[2019][0]:.0f}", (2019, idx_a[2019][0]), xytext=(0, -13), textcoords="offset points",
                ha="center", fontsize=9.2, color=BURGUNDY)
    ax.annotate(f"{idx_a[2025][0]:.0f}", (2025, idx_a[2025][0]), xytext=(7, 0), textcoords="offset points",
                ha="left", va="center", fontsize=9.5, fontweight="bold", color=BURGUNDY)

    style_ax(ax, grid_axis="y")
    ax.set_xticks(range(2005, 2026, 2))
    ax.set_xlim(2004.5, 2026.1)
    ax.set_ylim(35, 225)
    ax.set_ylabel("Indice de prix réels (base 100 en 2008, € 2025)")
    ax.legend(loc="upper left", ncol=1)
    plt.tight_layout()
    save_fig(fig, "fig_07_indice_hedonique_originaux_vs_albums",
             extra_png_paths=[OUT_CYCLE / "02_indice_hedonique_reel_originaux_vs_albums.png"])

# ==============================================================================
# FIGURE 8 (p. 31) — Invendus par gamme ex-ante (NB 05) — 1 panneau + 2 panneaux
# ==============================================================================
def make_fig_08():
    sain = df[(df["eligible_hurdle_stage1"] == True) & df["estimation_reelle_2025"].notna() & df["vente_annee"].between(2015, 2026)].copy()
    sain["per"] = np.where(sain["vente_annee"] <= 2022, "2015–2022", "2023–2026")
    sain["invendu"] = (sain["est_vendu"] == False).astype(int)

    def calc_bars(mask, bins, glbls):
        sub = sain[mask].copy()
        sub["gamme"] = pd.cut(sub["estimation_reelle_2025"], bins=bins, labels=glbls)
        out = []
        for g in glbls:
            dg = sub[sub["gamme"] == g]
            d1, d2 = dg[dg["per"] == "2015–2022"], dg[dg["per"] == "2023–2026"]
            hv1 = d1[d1["maison"] != "Vermot et Associés"]
            hv2 = d2[d2["maison"] != "Vermot et Associés"]
            out.append((g, d1["invendu"].mean()*100, d2["invendu"].mean()*100,
                        hv1["invendu"].mean()*100, hv2["invendu"].mean()*100))
        return out

    b_orig = calc_bars(sain["est_oeuvre_originale"] == True, [0, 300, 1500, 10000, 1e9],
                       ["< 300 €\n(Entrée)", "300–1 500 €\n(Milieu)", "1,5–10 k€\n(Haut)", "≥ 10 k€\n(Prestige)"])
    b_alb  = calc_bars(sain["nature_lot"] == "album", [0, 100, 300, 1000, 1e9],
                       ["< 100 €\n(Courant)", "100–300 €", "300–1 000 €", "≥ 1 000 €\n(Prestige)"])

    def plot_panel(ax, rows, title=None, show_legend=True):
        x = np.arange(len(rows))
        w = 0.34
        v1  = [r[1] for r in rows]; v2  = [r[2] for r in rows]
        hv1 = [r[3] for r in rows]; hv2 = [r[4] for r in rows]
        ax.bar(x - w/2, v1, width=w, color=NAVY, alpha=0.90, label="2015–2022", zorder=3)
        ax.bar(x + w/2, v2, width=w, color=BURGUNDY, alpha=0.90, label="2023–2026", zorder=3)
        ax.scatter(x - w/2, hv1, marker="D", s=34, color=INK, edgecolors="white", lw=0.7, zorder=5, label="Contrôle hors Vermot")
        ax.scatter(x + w/2, hv2, marker="D", s=34, color=INK, edgecolors="white", lw=0.7, zorder=5)
        for i in range(len(rows)):
            ax.text(x[i] - w/2, v1[i] + 0.85, f"{v1[i]:.1f} %".replace(".", ","), ha="center", va="bottom", fontsize=9.2, color=NAVY)
            ax.text(x[i] + w/2, v2[i] + 0.85, f"{v2[i]:.1f} %".replace(".", ","), ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=BURGUNDY)
        style_ax(ax, grid_axis="y")
        ax.set_xticks(x)
        ax.set_xticklabels([r[0] for r in rows])
        ax.set_ylim(0, 47)
        ax.set_ylabel("Part des lots invendus (%)")
        if title:
            ax.set_title(title, fontsize=11.5, fontweight="bold", pad=10)
        if show_legend:
            ax.legend(loc="upper right")

    # Version 1 panneau (Figure 8 exacte du PDF p. 31)
    fig, ax = plt.subplots(figsize=(8.6, 4.4))
    plot_panel(ax, b_orig, show_legend=True)
    plt.tight_layout()
    save_fig(fig, "fig_08_invendus_par_gamme_ex_ante")

    # Version 2 panneaux (légende horizontale partagée en bas : zéro collision avec 39,0 %)
    fig2, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.7), sharey=True)
    plot_panel(ax1, b_alb, "A. Albums imprimés (estimation réelle 2025)", show_legend=False)
    plot_panel(ax2, b_orig, "B. Œuvres originales (estimation réelle 2025)", show_legend=False)
    ax2.set_ylabel("")
    handles, labels = ax1.get_legend_handles_labels()
    fig2.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=9.8, bbox_to_anchor=(0.5, -0.02))
    plt.tight_layout(rect=[0, 0.06, 1, 1])
    save_fig(fig2, "fig_08b_barometre_albums_et_originaux",
             extra_png_paths=[OUT_ANALYSES / "fig08_barometre_souffrance_par_gamme.png"])

# ==============================================================================
# FIGURE 9 (p. 34) — Effet du décès intra-auteur (91 switchers, NB 05)
# ==============================================================================
def make_fig_09():
    ov_d = orig_v[(orig_v["auteur_valide_bedetheque"] == True) & orig_v["auteur_decede_au_moment_vente"].notna()].copy()
    ov_d["decede"] = ov_d["auteur_decede_au_moment_vente"].astype(float)
    ov_d["log_p"] = np.log(ov_d["prix_reel_2025"])
    ov_d["lsurf"] = np.log(ov_d["surface_cm2"].clip(lower=10)).fillna(np.log(ov_d["surface_cm2"].median()))
    ov_d["surf_miss"] = ov_d["surface_cm2"].isna().astype(float)
    ov_d["ded"] = ov_d["dedicace"].fillna(False).astype(float)
    top5_ca = orig_v.groupby("auteur_canonique")["prix_reel_2025"].sum().nlargest(5).index

    sw_cnt = ov_d.groupby(["auteur_canonique", "decede"]).size().unstack(fill_value=0)
    strict_ids = sw_cnt[(sw_cnt.get(0.0, 0) >= 2) & (sw_cnt.get(1.0, 0) >= 2)].index
    sw_strict = ov_d[ov_d["auteur_canonique"].isin(strict_ids) & ov_d["auteur_annee_deces"].between(2001, 2025)].copy()
    sw_strict["pre_med"] = sw_strict["auteur_canonique"].map(
        sw_strict[sw_strict["decede"] == 0].groupby("auteur_canonique")["prix_reel_2025"].median()
    )

    specs = [
        ("Ensemble des auteurs", sw_strict),
        ("Hors Top 5 du chiffre d'affaires", sw_strict[~sw_strict["auteur_canonique"].isin(top5_ca)]),
        ("Grands auteurs (≥ 2 000 €)", sw_strict[sw_strict["pre_med"] >= 2000]),
        ("Intermédiaires (500–2 000 €)", sw_strict[(sw_strict["pre_med"] >= 500) & (sw_strict["pre_med"] < 2000)]),
        ("Petits et moyens (< 500 €)", sw_strict[sw_strict["pre_med"] < 500]),
    ]
    res = []
    for lbl, dsub in specs:
        m, su = fit_fe_within(dsub, "log_p", ["decede", "lsurf", "surf_miss", "ded"], ["vente_annee", "maison", "nature_lot"])
        b, se, pv = m.params["decede"], m.bse["decede"], m.pvalues["decede"]
        res.append((lbl, len(su), su["auteur_canonique"].nunique(),
                    (np.exp(b)-1)*100, (np.exp(b-1.96*se)-1)*100, (np.exp(b+1.96*se)-1)*100, pv))

    fig, ax = plt.subplots(figsize=(9.2, 4.1))
    ys = np.arange(len(res))[::-1]
    ax.axvline(0, color="#666666", ls="--", lw=0.85, zorder=1)
    for y, (lbl, n, k, eff, lo, hi, pv) in zip(ys, res):
        sig = pv < 0.05
        col = BURGUNDY if (sig and eff > 0) else (NAVY if sig else SLATE)
        ax.plot([lo, hi], [y, y], color=col, lw=2.0, zorder=3)
        ax.scatter([eff], [y], s=58, zorder=4,
                   facecolors=(col if sig else "white"), edgecolors=col, linewidths=1.5)
        sign_s = fmt_pct(eff)
        info = f"{sign_s}   (p = {pv:.3f})".replace(".", ",") if pv >= 0.001 else f"{sign_s}   (p < 0,001)"
        ax.text(46, y, info, ha="left", va="center", fontsize=9.8,
                fontweight=("bold" if sig else "normal"), color=(col if sig else MUTED))
        ax.text(-35, y, f"{lbl}  (n = {fmt_int(n)}, {k} aut.)", ha="right", va="center", fontsize=10.2, color=INK)

    style_ax(ax, grid_axis="x")
    ax.spines["left"].set_visible(False)
    ax.set_yticks([])
    ax.set_xlim(-32, 43)
    ax.set_xticks([-30, -20, -10, 0, 10, 20, 30, 40])
    ax.set_xticklabels(["−30 %", "−20 %", "−10 %", "0 %", "+10 %", "+20 %", "+30 %", "+40 %"])
    ax.set_xlabel("Variation du prix réel 2025 après le décès, à auteur égal (IC à 95 %)")
    # Extra margin for side text via subplots_adjust
    fig.subplots_adjust(left=0.38, right=0.78)
    save_fig(fig, "fig_09_effet_deces_intra_auteur",
             extra_png_paths=[OUT_ANALYSES / "fig05_effet_mort_et_inondation_successorale.png"])

# ==============================================================================
# FIGURE 11 (p. 38) — Vision IA : 6 critères audités & validés (NB 06, N=7 381)
# ==============================================================================
def make_fig_11_and_12():
    # Exactement le même périmètre que NB 06 (5 maisons propres, N=7 381, 438 auteurs)
    df_id = df.copy()
    df_id["lot_uid"] = df_id["lot_uid"].astype(str)
    vis_id = vis.copy()
    vis_id["lot_uid"] = vis_id["lot_uid"].astype(str)
    dv_ok = vis_id[(vis_id["status"] == "ok") & (~vis_id["url_image"].astype(str).str.contains(r"\|"))].copy()
    m = dv_ok.merge(
        df_id[["lot_uid", "maison", "prix_reel_2025", "vente_annee", "surface_cm2", "signe", "dedicace",
               "auteur_canonique", "auteur_valide_bedetheque", "eligible_hurdle_stage1", "est_vendu"]],
        on="lot_uid", how="inner"
    )
    mv = m[(m["prix_reel_2025"] > 0) & (m["auteur_valide_bedetheque"] == True)].copy()
    mv["log_p"] = np.log(mv["prix_reel_2025"])
    mv["lsurf"] = np.log(mv["surface_cm2"].clip(lower=10)).fillna(np.log(mv["surface_cm2"].median()))
    mv["surf_miss"] = mv["surface_cm2"].isna().astype(float)
    mv["sig"] = mv["signe"].fillna(False).astype(float)
    mv["ded"] = mv["dedicace"].fillna(False).astype(float)
    mv["num_panels"] = pd.to_numeric(mv["num_panels"], errors="coerce")
    mv["planche_1_case"] = (mv["num_panels"] == 1).astype(float)
    mv["planche_2_4"] = mv["num_panels"].between(2, 4).astype(float)
    mv["planche_8p"] = (mv["num_panels"] >= 8).astype(float)
    for col in ["has_speech_bubbles", "is_color", "female_is_prominent", "is_glamour_or_pinup", "is_sketch_or_unfinished"]:
        mv[col] = mv[col].map({True: 1.0, False: 0.0, 1: 1.0, 0: 0.0}).fillna(0.0)

    mv_f = mv[mv["num_panels"].notna()].copy()
    vc2 = mv_f["auteur_canonique"].value_counts()
    mv_f = mv_f[mv_f["auteur_canonique"].isin(vc2[vc2 >= 3].index)].copy()

    vis_vars = [
        ("planche_1_case", "Une seule case"),
        ("planche_2_4", "Deux à quatre cases"),
        ("planche_8p", "Huit cases ou plus"),
        ("has_speech_bubbles", "Présence de phylactères"),
        ("is_sketch_or_unfinished", "Crayonné ou esquisse non encrée"),
        ("is_color", "Couleur directe"),
        ("female_is_prominent", "Personnage féminin au premier plan"),
        ("is_glamour_or_pinup", "Registre glamour / pin-up"),
    ]
    x_cols = [c for c, _ in vis_vars] + ["lsurf", "sig", "ded"]
    mod_noM, su_noM = fit_fe_within(mv_f, "log_p", x_cols, ["vente_annee"], "auteur_canonique")
    mod_avM, _      = fit_fe_within(mv_f, "log_p", x_cols, ["vente_annee", "maison"], "auteur_canonique")
    print(f"    [Check Vision NB 06] N={len(su_noM):,}, auteurs={su_noM['auteur_canonique'].nunique()}")

    # --- FIGURE 11 (lollipop épuré style Clémentine, sans maison + repère losange à maison égale) ---
    fig, ax = plt.subplots(figsize=(9.5, 4.8))
    ys = [8.2, 7.3, 6.4, 4.9, 4.0, 3.1, 2.2, 1.3]

    # Headers
    ax.text(-28, 9.25, "Critères visuels audités", ha="left", va="center", fontsize=10, style="italic", color=MUTED)
    ax.text(6, 9.25, "Écart de prix en % (modèle intrinsèque sans maison)", ha="center", va="center", fontsize=10, style="italic", color=MUTED)
    ax.text(39, 9.25, "Sans maison", ha="right", va="center", fontsize=9.8, style="italic", color=MUTED)
    ax.text(47.5, 9.25, "p", ha="right", va="center", fontsize=9.8, style="italic", color=MUTED)
    ax.text(58, 9.25, "À maison ég.", ha="right", va="center", fontsize=9.5, style="italic", color=MUTED)

    ax.text(-28, 8.72, "Découpage de la planche (réf. 5–7 cases)", ha="left", va="center", fontsize=10.3, fontweight="bold", color=INK)
    ax.text(-28, 5.45, "Technique, texte et sujet", ha="left", va="center", fontsize=10.3, fontweight="bold", color=INK)
    ax.plot([-28, 58], [5.88, 5.88], color=GRID, lw=0.7)

    # Vertical grid in chart zone [-18, +28] -> mapped directly in x coordinates!
    # Shift x-axis: let's put the chart from x=0 to x=30 (representing -20% to +30%)? Even cleaner: use two axes!
    plt.close(fig)

    # Deux axes propres : gauche = labels, centre = lollipop [-22, +30], droite = colonnes chiffrées
    fig = plt.figure(figsize=(10.0, 4.9))
    ax_l = fig.add_axes([0.01, 0.12, 0.34, 0.78])
    ax_c = fig.add_axes([0.36, 0.12, 0.38, 0.78])
    ax_r = fig.add_axes([0.75, 0.12, 0.24, 0.78])
    for a in (ax_l, ax_r):
        a.axis("off")

    ax_c.axvline(0, color="#666666", ls="-", lw=0.85, zorder=1)
    for gx in [-20, -10, 10, 20, 30]:
        ax_c.axvline(gx, color=GRID, ls="--", lw=0.6, zorder=0)

    ax_l.set_ylim(0.6, 9.4); ax_c.set_ylim(0.6, 9.4); ax_r.set_ylim(0.6, 9.4)
    ax_l.set_xlim(0, 1); ax_r.set_xlim(0, 1)
    ax_c.set_xlim(-22, 30)

    ax_l.text(0.02, 8.78, "Découpage de la planche", ha="left", va="center", fontsize=10.4, fontweight="bold", color=INK)
    ax_l.text(0.02, 5.48, "Technique, texte et sujet", ha="left", va="center", fontsize=10.4, fontweight="bold", color=INK)
    ax_c.text(4, 9.15, "Écart de prix en %", ha="center", va="center", fontsize=10, style="italic", color=MUTED)
    ax_r.text(0.32, 9.15, "Écart", ha="right", va="center", fontsize=9.8, style="italic", color=MUTED)
    ax_r.text(0.66, 9.15, "p", ha="right", va="center", fontsize=9.8, style="italic", color=MUTED)
    ax_r.text(0.99, 9.15, "(maison)", ha="right", va="center", fontsize=9.2, style="italic", color=MUTED)

    for y, (col_name, lbl) in zip(ys, vis_vars):
        b1, p1 = mod_noM.params[col_name], mod_noM.pvalues[col_name]
        b2 = mod_avM.params[col_name]
        e1 = (np.exp(b1) - 1) * 100
        e2 = (np.exp(b2) - 1) * 100
        sig = p1 < 0.05
        col = (BURGUNDY if e1 > 0 else NAVY) if sig else SLATE

        ax_l.text(0.04, y, lbl, ha="left", va="center", fontsize=10.2, color=INK)
        ax_c.plot([0, e1], [y, y], color=col, lw=2.0, zorder=3)
        ax_c.scatter([e1], [y], s=52, zorder=4,
                     facecolors=(col if sig else "white"), edgecolors=col, linewidths=1.4)
        ax_c.scatter([e2], [y], marker="d", s=24, color=SLATE, alpha=0.65, zorder=5)

        ax_r.text(0.32, y, fmt_pct(e1), ha="right", va="center",
                  fontsize=10.0, fontweight=("bold" if sig else "normal"), color=(col if sig else MUTED))
        ax_r.text(0.66, y, fmt_p_fr(p1), ha="right", va="center", fontsize=9.5, color=MUTED)
        ax_r.text(0.99, y, f"({fmt_pct(e2)})", ha="right", va="center", fontsize=9.1, color=SLATE)

    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_visible(False)
    ax_c.set_yticks([])
    ax_c.set_xticks([-20, -10, 0, 10, 20, 30])
    ax_c.set_xticklabels(["−20", "−10", "0", "+10", "+20", "+30"])

    leg_el = [
        Line2D([0], [0], marker="o", color=BURGUNDY, lw=0, markersize=6.5, label="Effet significatif (p < 0,05, sans maison)"),
        Line2D([0], [0], marker="o", color=SLATE, markerfacecolor="white", markeredgewidth=1.3, lw=0, markersize=6.5, label="Non significatif (p ≥ 0,05)"),
        Line2D([0], [0], marker="d", color=SLATE, alpha=0.7, lw=0, markersize=5.2, label="Contrôle à maison égale"),
    ]
    fig.legend(handles=leg_el, loc="lower center", ncol=3, frameon=False, fontsize=9.2, bbox_to_anchor=(0.5, 0.01))
    save_fig(fig, "fig_11_vision_effets_planches")

    # --- FIGURE 12 (Couleur directe × Femme au 1er plan, + version 2 panneaux avec Glamour) ---
    def calc_inter(flag_col, ctrl_other):
        d = mv_f.copy()
        d["nb_oui"]   = ((d["is_color"] == 0) & (d[flag_col] == 1)).astype(float)
        d["coul_non"] = ((d["is_color"] == 1) & (d[flag_col] == 0)).astype(float)
        d["coul_oui"] = ((d["is_color"] == 1) & (d[flag_col] == 1)).astype(float)
        ctrl = [ctrl_other, "planche_1_case", "planche_2_4", "planche_8p", "has_speech_bubbles", "is_sketch_or_unfinished", "lsurf", "sig", "ded"]
        m_i, _ = fit_fe_within(d, "log_p", ["nb_oui", "coul_non", "coul_oui"] + ctrl, ["vente_annee"], "auteur_canonique")
        out = []
        for cn, lbl_c, lbl_f, col_hex in [
            ("nb_oui", "Noir et blanc", "Oui", NAVY),
            ("coul_non", "Couleur directe", "Non", SLATE),
            ("coul_oui", "Couleur directe", "Oui", BURGUNDY),
        ]:
            b, se, pv = m_i.params[cn], m_i.bse[cn], m_i.pvalues[cn]
            n_c = int(d[cn].sum())
            out.append((lbl_c, lbl_f, n_c, (np.exp(b)-1)*100, (np.exp(b-1.96*se)-1)*100, (np.exp(b+1.96*se)-1)*100, pv, col_hex))
        return out

    inter_fem = calc_inter("female_is_prominent", "is_glamour_or_pinup")
    inter_glm = calc_inter("is_glamour_or_pinup", "female_is_prominent")

    # Version 1 panneau (Figure 12 exacte p. 39, style tableau-forest plot épuré)
    fig = plt.figure(figsize=(9.4, 3.2))
    ax_l = fig.add_axes([0.01, 0.16, 0.37, 0.72])
    ax_c = fig.add_axes([0.39, 0.16, 0.45, 0.72])
    ax_r = fig.add_axes([0.85, 0.16, 0.14, 0.72])
    for a in (ax_l, ax_r):
        a.axis("off")
    ax_l.set_ylim(-0.5, 3.0); ax_c.set_ylim(-0.5, 3.0); ax_r.set_ylim(-0.5, 3.0)
    ax_l.set_xlim(0, 1); ax_r.set_xlim(0, 1)
    ax_c.set_xlim(-5, 95)

    ax_l.text(0.02, 2.75, "Couleur", ha="left", va="center", fontsize=9.8, style="italic", color=MUTED)
    ax_l.text(0.50, 2.75, "Femme 1er plan", ha="left", va="center", fontsize=9.8, style="italic", color=MUTED)
    ax_l.text(0.96, 2.75, "Lots", ha="right", va="center", fontsize=9.8, style="italic", color=MUTED)
    ax_c.text(42, 2.75, "Écart de prix et IC à 95 % (sans maison)", ha="center", va="center", fontsize=9.8, style="italic", color=MUTED)
    ax_r.text(0.95, 2.75, "Écart", ha="right", va="center", fontsize=9.8, style="italic", color=MUTED)

    ax_c.axvline(0, color="#666666", ls="--", lw=0.85, zorder=1)
    for gx in [20, 40, 60, 80]:
        ax_c.axvline(gx, color=GRID, ls="--", lw=0.6, zorder=0)

    for y, (lc, lf, nc, eff, lo, hi, pv, col) in zip([2.0, 1.05, 0.1], inter_fem):
        sig = pv < 0.05
        ax_l.text(0.02, y, lc, ha="left", va="center", fontsize=10.2, color=INK)
        ax_l.text(0.50, y, lf, ha="left", va="center", fontsize=10.2, color=INK)
        ax_l.text(0.96, y, fmt_int(nc), ha="right", va="center", fontsize=10.0, color=MUTED)
        ax_c.errorbar([eff], [y], xerr=[[eff - lo], [hi - eff]], fmt="o", color=col,
                      markerfacecolor=(col if sig else "white"), markersize=6.5, lw=1.9, capsize=3.5, zorder=4)
        ax_r.text(0.95, y, f"{eff:+.1f} %".replace(".", ","), ha="right", va="center",
                  fontsize=10.4, fontweight="bold", color=col)

    ax_c.spines["top"].set_visible(False)
    ax_c.spines["right"].set_visible(False)
    ax_c.spines["left"].set_visible(False)
    ax_c.set_yticks([])
    ax_c.set_xticks([0, 20, 40, 60, 80])
    ax_c.set_xticklabels(["0 %", "+20 %", "+40 %", "+60 %", "+80 %"])
    save_fig(fig, "fig_12_vision_couleur_femme")

    # Version 2 panneaux harmonisée pour figures/analyses/fig09c_vision_interaction_glamour_femme_couleur.png
    fig2, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.2, 3.8), sharey=True)
    for ax, rows_i, p_title in [
        (ax1, inter_glm, "A. Registre glamour × Couleur directe"),
        (ax2, inter_fem, "B. Femme au premier plan × Couleur directe"),
    ]:
        ys_i = [2, 1, 0]
        ax.axvline(0, color="#666666", ls="--", lw=0.85, zorder=1)
        for y, (lc, lf, nc, eff, lo, hi, pv, col) in zip(ys_i, rows_i):
            sig = pv < 0.05
            ax.errorbar([eff], [y], xerr=[[eff - lo], [hi - eff]], fmt="o", color=col,
                        markerfacecolor=(col if sig else "white"), markersize=6.8, lw=2.0, capsize=3.5, zorder=4)
            ax.text(hi + 3.0, y, f"{eff:+.1f} % (n={fmt_int(nc)})".replace(".", ","),
                    ha="left", va="center", fontsize=9.3, fontweight=("bold" if col == BURGUNDY else "normal"), color=col)
        style_ax(ax, grid_axis="x")
        ax.set_yticks(ys_i)
        ax.set_yticklabels(["N&B + Oui", "Couleur + Non", "Couleur + Oui"])
        ax.set_ylim(-0.6, 2.6)
        ax.set_xlim(-10, 155 if "glamour" in p_title else 125)
        ax.set_xlabel("Écart de prix réel 2025 vs N&B + Non (%, IC 95 %)")
        ax.set_title(p_title, fontsize=11.5, fontweight="bold", pad=8)
    plt.tight_layout()
    save_fig(fig2, "fig_12b_vision_synergie_glamour_femme",
             extra_png_paths=[OUT_ANALYSES / "fig09c_vision_interaction_glamour_femme_couleur.png"])

# ==============================================================================
# FIGURE 13 (p. 41) — Shapley-Owen complet jusqu'à 100 % (sans maison, NB 08 C7)
# ==============================================================================
def make_fig_13():
    # Valeurs exactes issues de NB 08 C7 (Shapley-Owen sans maison)
    # Échantillon A (N=20 578, R²=67,8%) : Auteur 52.89, Matérialité 9.63, Année 4.44, Rareté 0.81, Résidu 32.22
    # Échantillon B (N=7 381, R²=76,7%)  : Auteur 67.12, Matérialité 4.24, Année 3.42, Vision 1.37, Rareté 0.59, Résidu 23.27
    bars = [
        ("Ensemble des originaux\n(N = 20 578, R² = 68 %)", [52.89, 9.63, 4.44, 0.00, 0.81, 32.22]),
        ("Planches avec image\n(N = 7 381, R² = 77 %)",    [67.12, 4.24, 3.42, 1.37, 0.59, 23.27]),
    ]
    comp_lbls = [
        "Dessinateur",
        "Matérialité et format",
        "Année de vente",
        "Contenu visuel (IA)",
        "Rareté et décès",
        "Part inexpliquée",
    ]
    comp_cols = [NAVY, SAND, SLATE, BURGUNDY, "#4A7C6F", PEARL]

    fig, ax = plt.subplots(figsize=(9.8, 3.5))
    ys = [1.0, 0.0]
    h = 0.46

    for y, (lbl, vals) in zip(ys, bars):
        left = 0.0
        for idx, (v, c) in enumerate(zip(vals, comp_cols)):
            if v <= 0:
                continue
            ax.barh(y, v, left=left, height=h, color=c, edgecolor="white", linewidth=1.1, zorder=3)
            if v >= 4.0:
                t_col = "white" if c in (NAVY, SLATE, BURGUNDY, "#4A7C6F") else INK
                ax.text(left + v / 2, y, f"{v:.1f} %".replace(".", ","),
                        ha="center", va="center", fontsize=9.8,
                        fontweight=("bold" if idx in (0, 5) else "normal"), color=t_col, zorder=4)
            left += v

    # Annotation fine pour le bloc Vision IA (1,4 %) sur la barre du bas
    x_vis = 67.12 + 4.24 + 3.42 + 1.37 / 2
    ax.annotate("Image (IA) : 1,4 %", xy=(x_vis, -h/2), xytext=(x_vis - 8, -0.52),
                ha="center", va="top", fontsize=9.2, fontweight="bold", color=BURGUNDY,
                arrowprops=dict(arrowstyle="-", color=BURGUNDY, lw=0.9))

    style_ax(ax, grid_axis="x")
    ax.spines["left"].set_visible(False)
    ax.set_yticks(ys)
    ax.set_yticklabels([b[0] for b in bars], fontsize=10.3)
    ax.set_xlim(0, 100)
    ax.set_ylim(-0.78, 1.55)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xticklabels(["0 %", "20 %", "40 %", "60 %", "80 %", "100 %"])
    ax.set_xlabel("Part de la variance totale du logarithme des prix (décomposition de Shapley-Owen, sans maison)")
    ax.legend(handles=[Rectangle((0,0),1,1, facecolor=c, edgecolor="white") for c in comp_cols],
              labels=comp_lbls, loc="upper center", bbox_to_anchor=(0.5, 1.24), ncol=3, frameon=False, fontsize=9.5)
    plt.tight_layout()
    save_fig(fig, "fig_13_shapley_variance_et_residu")

    # Version 2 panneaux harmonisée pour figures/analyses/fig11b_decomposition_variance_et_shap_originaux.png
    perm_vars = [
        ("Cote passée de l'auteur", 0.7162, 0.0156),
        ("Surface de l'œuvre", 0.0984, 0.0051),
        ("Dessin / illustration", 0.0379, 0.0014),
        ("Volume d'albums (BDGest)", 0.0285, 0.0010),
        ("Couverture originale", 0.0159, 0.0014),
        ("Signature", 0.0121, 0.0017),
        ("Auteur décédé", 0.0092, 0.0010),
        ("Dédicace", 0.0091, 0.0004),
        ("Fraîcheur d'apparition", 0.0083, 0.0013),
    ]
    fig2, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.2, 4.3), gridspec_kw={"width_ratios": [1.15, 1.0]})
    for y, (lbl, vals) in zip([1.0, 0.0], bars):
        left = 0.0
        for idx, (v, c) in enumerate(zip(vals, comp_cols)):
            if v <= 0:
                continue
            ax1.barh(y, v, left=left, height=0.45, color=c, edgecolor="white", lw=1.0, zorder=3)
            if v >= 4.0:
                t_col = "white" if c in (NAVY, SLATE, BURGUNDY, "#4A7C6F") else INK
                fs_seg = 8.1 if v < 5.0 else 9.3
                ax1.text(left + v / 2, y, f"{v:.1f} %".replace(".", ","),
                         ha="center", va="center", fontsize=fs_seg, fontweight=("bold" if idx in (0, 5) else "normal"), color=t_col)
            left += v
    style_ax(ax1, grid_axis="x")
    ax1.spines["left"].set_visible(False)
    ax1.set_yticks([1.0, 0.0])
    ax1.set_yticklabels([b[0] for b in bars], fontsize=9.8)
    ax1.set_xlim(0, 100); ax1.set_ylim(-0.55, 1.55)
    ax1.set_xticks([0, 20, 40, 60, 80, 100])
    ax1.set_xticklabels(["0 %", "20 %", "40 %", "60 %", "80 %", "100 %"])
    ax1.set_xlabel("Part de la variance expliquée (%)")
    ax1.set_title("A. Décomposition de Shapley-Owen (sans maison)", fontsize=11.3, fontweight="bold", pad=10)
    ax1.legend(handles=[Rectangle((0,0),1,1, facecolor=c, edgecolor="white") for c in comp_cols],
               labels=comp_lbls, loc="lower center", bbox_to_anchor=(0.48, -0.44), ncol=3, frameon=False, fontsize=8.8)

    y2 = np.arange(len(perm_vars))[::-1]
    vals2 = [p[1] for p in perm_vars]; sds2 = [p[2] for p in perm_vars]
    ax2.barh(y2, vals2, xerr=sds2, height=0.62, color=NAVY, alpha=0.90, capsize=2.5, error_kw={"lw": 0.9, "ecolor": INK}, zorder=3)
    for y_i, v_i, sd_i in zip(y2, vals2, sds2):
        ax2.text(v_i + sd_i + 0.015, y_i, f"{v_i:.3f}".replace(".", ","), va="center", ha="left", fontsize=9.0, color=INK)
    style_ax(ax2, grid_axis="x")
    ax2.set_yticks(y2)
    ax2.set_yticklabels([p[0] for p in perm_vars], fontsize=9.6)
    ax2.set_xlim(0, 0.85)
    ax2.set_xlabel("Perte de R² hors échantillon (2023–2026)")
    ax2.set_title("B. Prédiction 2023–2026 (R² = 0,44 ; erreur méd. 75 %)", fontsize=11.3, fontweight="bold", pad=10)
    plt.tight_layout()
    save_fig(fig2, "fig_13b_shapley_et_prediction_oos",
             extra_png_paths=[OUT_ANALYSES / "fig11b_decomposition_variance_et_shap_originaux.png"])

# ==============================================================================
# FIGURE 15 (p. 45) — Rang du tome : Albums EO vs Planches + contrôle FE Série
# ==============================================================================
def make_fig_15():
    # Exact values from NB 05 Cell 3 & Cell 5 (sans maison et avec maison)
    # Figure 15 principale : barres comparées Albums EO vs Planches (sans maison, NB 05 C5)
    cats = ["Tome 1", "Tomes 2 et 3", "Tomes 4 à 10", "Tomes 11 à 20", "Tomes 21 et suiv."]
    alb_e = [70.8, 39.6, 0.0, -47.6, -67.7]
    alb_s = [True, True, False, True, True]
    pl_e  = [-8.3, -14.2, 0.0, -5.7, -27.3]
    pl_s  = [False, True, False, False, True]

    fig, ax = plt.subplots(figsize=(9.5, 4.4))
    x = np.arange(len(cats))
    w = 0.34
    ax.axhline(0, color="#666666", lw=0.85, zorder=1)
    for i in range(len(cats)):
        if i == 2:
            ax.text(x[i], 3.5, "Référence", ha="center", va="bottom", fontsize=9.6, style="italic", color=MUTED)
            continue
        ax.bar(x[i] - w/2, alb_e[i], width=w, color=(BURGUNDY if alb_s[i] else BURG_SOFT), zorder=3)
        ax.bar(x[i] + w/2, pl_e[i],  width=w, color=(NAVY if pl_s[i] else NAVY_SOFT), zorder=3)
        # Labels
        va_a = "bottom" if alb_e[i] >= 0 else "top"
        dy_a = 2.2 if alb_e[i] >= 0 else -2.5
        ax.text(x[i] - w/2, alb_e[i] + dy_a, fmt_pct(alb_e[i], unit=""), ha="center", va=va_a,
                fontsize=9.3, fontweight="bold", color=BURGUNDY)
        va_p = "bottom" if pl_e[i] >= 0 else "top"
        dy_p = 2.2 if pl_e[i] >= 0 else -2.5
        ax.text(x[i] + w/2, pl_e[i] + dy_p, fmt_pct(pl_e[i], unit=""), ha="center", va=va_p,
                fontsize=9.3, fontweight=("bold" if pl_s[i] else "normal"), color=(NAVY if pl_s[i] else SLATE))

    style_ax(ax, grid_axis="y")
    ax.spines["bottom"].set_visible(False)
    ax.set_xticks(x)
    ax.set_xticklabels(cats)
    ax.set_ylim(-82, 85)
    ax.set_yticks([-60, -30, 0, 30, 60])
    ax.set_yticklabels(["−60 %", "−30 %", "0 %", "+30 %", "+60 %"])
    ax.set_ylabel("Écart de prix réel 2025 vs Tomes 4–10")
    ax.legend(handles=[
        Rectangle((0,0),1,1, facecolor=BURGUNDY),
        Rectangle((0,0),1,1, facecolor=NAVY),
        Rectangle((0,0),1,1, facecolor=NAVY_SOFT),
    ], labels=["Albums en édition originale (N = 4 512)", "Planches originales — significatif (N = 3 341)", "Planches — non significatif (p ≥ 0,05)"],
       loc="upper right", frameon=False, fontsize=9.2)
    plt.tight_layout()
    save_fig(fig, "fig_15_rang_tome_albums_vs_planches")

# ==============================================================================
# FIGURE 16 (p. 46) — Thorgal (Rosiński) : effet de composition 2017-21 vs 2022-26
# ==============================================================================
def make_fig_16():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(9.4, 2.55))
    periods = ["2017–2021", "2022–2026"]
    ys = [1, 0]
    cols = [NAVY, BURGUNDY]

    # Panneau A : Prix médian
    meds = [19119, 12063]
    ax1.barh(ys, meds, height=0.45, color=cols, zorder=3)
    for y, v, c in zip(ys, meds, cols):
        ax1.text(v + 450, y, fmt_eur(v), va="center", ha="left", fontsize=10.5, fontweight="bold", color=c)
    ax1.set_yticks(ys); ax1.set_yticklabels(periods, fontsize=10.5)
    ax1.set_xlim(0, 26500); ax1.set_xticks([])
    ax1.set_title("Prix médian d'une planche (€ 2025)", fontsize=11, fontweight="bold", loc="left", pad=8)
    for s in ("top", "right", "bottom"):
        ax1.spines[s].set_visible(False)

    # Panneau B : Part des tomes 4 à 12
    parts = [64.0, 33.3]
    ax2.barh(ys, parts, height=0.45, color=cols, zorder=3)
    for y, v, c in zip(ys, parts, cols):
        ax2.text(v + 2.0, y, f"{v:.0f} %", va="center", ha="left", fontsize=10.5, fontweight="bold", color=c)
    ax2.set_yticks(ys); ax2.set_yticklabels(periods, fontsize=10.5)
    ax2.set_xlim(0, 88); ax2.set_xticks([])
    ax2.set_title("Part des planches des tomes 4 à 12", fontsize=11, fontweight="bold", loc="left", pad=8)
    for s in ("top", "right", "bottom"):
        ax2.spines[s].set_visible(False)

    plt.tight_layout(w_pad=3.2)
    save_fig(fig, "fig_16_thorgal_effet_composition")

# ==============================================================================
# COMPLEMENT A — fig11a (Hurdle Vente vs Prix sans maison, harmonisé)
# ==============================================================================
def make_fig_11a_hurdle():
    # Valeurs exactes issues de NB 08 C3 (sans maison)
    rows = [
        ("Couverture originale",        +1.35, 0.4133, +70.3, 1e-18),
        ("Surface (× 2,7)",             +0.13, 0.8605, +69.3, 1e-30),
        ("Aquarelle ou gouache",        +9.04, 0.0006, +61.5, 1e-12),
        ("Œuvre signée",                +6.18, 1e-09,  +32.1, 1e-06),
        ("Fraîcheur (+1 log jour)",     +0.34, 0.3265,  +3.6, 0.00003),
        ("Dédicace sur l'œuvre",        +4.17, 0.0571, -36.4, 1e-06),
        ("Dessin ou illustration",      -2.82, 0.0431, -39.1, 1e-10),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.4, 4.4), sharey=True)
    ys = np.arange(len(rows))[::-1]

    for ax, idx_v, idx_p, title, xlabel, xlim in [
        (ax1, 1, 2, "A. Probabilité de vente (sans maison, N = 20 239)", "Effet marginal (points de pourcentage)", (-7, 14)),
        (ax2, 3, 4, "B. Prix réel à auteur constant (sans maison, N = 20 578)", "Variation de prix (%)", (-58, 95)),
    ]:
        ax.axvline(0, color="#666666", ls="--", lw=0.85, zorder=1)
        for y, r in zip(ys, rows):
            v, pv = r[idx_v], r[idx_p]
            sig = pv < 0.05
            col = (BURGUNDY if v > 0 else NAVY) if sig else SLATE
            ax.plot([0, v], [y, y], color=col, lw=2.2, zorder=3)
            ax.scatter([v], [y], s=58, zorder=4, facecolors=(col if sig else "white"), edgecolors=col, lw=1.5)
            dx = (0.45 if v >= 0 else -0.45) if idx_v == 1 else (3.0 if v >= 0 else -3.0)
            ha = "left" if v >= 0 else "right"
            unit = " pts" if idx_v == 1 else " %"
            ax.text(v + dx, y, fmt_pct(v, unit=unit), ha=ha, va="center",
                    fontsize=9.5, fontweight=("bold" if sig else "normal"), color=(col if sig else MUTED))
        style_ax(ax, grid_axis="x")
        ax.set_xlim(*xlim)
        ax.set_xlabel(xlabel)
        ax.set_title(title, fontsize=11.2, fontweight="bold", pad=10)

    ax1.set_yticks(ys)
    ax1.set_yticklabels([r[0] for r in rows], fontsize=10.3)
    plt.tight_layout(w_pad=2.2)
    save_fig(fig, "fig_hurdle_liquidite_vs_prix",
             extra_png_paths=[OUT_ANALYSES / "fig11a_hurdle_liquidite_vs_prix_originaux.png"])

# ==============================================================================
# COMPLEMENT B — fig10b (Thorgal rupture continue T.12, NB 07, harmonisé)
# ==============================================================================
def make_fig_10b_thorgal():
    # Filtrage chirurgical exact de NB 07 (N = 58 planches Rosiński Thorgal, incl. T.31)
    d_id = df.copy()
    d_id["lot_uid"] = d_id["lot_uid"].astype(str)
    t_lo = d_id["titre_brut"].fillna("").str.lower()
    d_lo = d_id["description_propre"].fillna("").str.lower()
    other_series = r"chninkel|landes perdues|skarbek|\bhans\b|\byans\b|\bwestern\b|ramiro|attila|natacha|vae victis|alix|barbe.rouge|blueberry|blake|tintin|spirou|gaston|asterix|lucky luke|largo winch|xiii\b"
    m_t = t_lo.str.contains(r"\bthorgal\b|kriss de valnor|jeunesse de thorgal|mondes de thorgal", regex=True)
    m_d = d_lo.str.contains(r"\bthorgal\b", regex=True) & (~t_lo.str.contains(other_series, regex=True))
    m_b = (~m_t) & d_lo.str.contains(r"dessinateur de thorgal|créateur de thorgal|auteur de thorgal|série thorgal.*mais|après thorgal", regex=True)
    th_all = d_id[(m_t | m_d) & (~m_b)].copy()

    all_lo = (th_all["titre_brut"].fillna("") + " " + th_all["description_propre"].fillna("") + " " + th_all["auteur_brut"].fillna("")).str.lower()
    spinoff_pat = r"mondes de thorgal|kriss de valnor|jeunesse de thorgal|de vita|surzhenko|vignaux|robin recht|giulio de vita|roman surzhenko|fred vignaux"
    is_t28 = all_lo.str.contains("rosinski", regex=False) & all_lo.str.contains("kriss de valnor", regex=False) & (~all_lo.str.contains(r"mondes de thorgal|de vita|surzhenko|vignaux", regex=True))
    th_all["is_spinoff"] = all_lo.str.contains(spinoff_pat, regex=True) & (~is_t28)

    th_all["support_clean"] = th_all["nature_lot"].astype(str)
    th_all.loc[th_all["lot_uid"].isin({
        "artcurial_1875_953d975a-f699-4ca8-8a36-7e292ddf5478",
        "artcurial_1394_4874e0a9-aaf4-4b46-a610-4491566d02bf",
        "coutaubegarie_79821_7276208",
        "artcurial_1329_cce0332a-37cd-44b5-a2ea-6e77545c19b5",
        "christies_14156_6086801",
        "artcurial_1329_894b2787-c1bd-443d-b60d-8f9a6529432b",
    }), "support_clean"] = "couverture_ou_peinture_orig"
    reclass_t31 = {"artcurial_2307_af836f38-485c-4262-a7bc-799c6fa64b1d", "millon_3820_585690"}
    th_all.loc[th_all["lot_uid"].isin(reclass_t31), "support_clean"] = "planche_originale"
    th_all.loc[th_all["lot_uid"].isin(reclass_t31), "numero_tome"] = 31.0
    th_all.loc[th_all["lot_uid"].isin({"tessier_6086_1275936", "tessier_162979_29008153", "vermot_21721_4453338"}), "support_clean"] = "dessin_ou_dedicace_orig"

    th = th_all[(~th_all["is_spinoff"]) & (th_all["support_clean"] == "planche_originale")
                & th_all["numero_tome"].notna() & (th_all["prix_reel_2025"] > 0)].copy()
    print(f"    [Check Thorgal NB 07] N={len(th)}, max tome={int(th['numero_tome'].max())}")

    th["t"] = th["numero_tome"].astype(float)
    th["log_p"] = np.log(th["prix_reel_2025"])
    th["ln_t"] = np.log(th["t"])
    th["ln_t2"] = th["ln_t"] ** 2
    th["per"] = pd.cut(th["vente_annee"], bins=[1999, 2011, 2016, 2021, 2030], labels=["2000–2011", "2012–2016", "2017–2021", "2022–2026"])
    m = smf.ols("log_p ~ ln_t + ln_t2 + C(per)", data=th).fit(cov_type="HC3")

    # Ajuster à période de référence 2017–2021
    b_p12 = m.params.get("C(per)[T.2012–2016]", 0.0)
    b_p17 = m.params.get("C(per)[T.2017–2021]", 0.0)
    b_p22 = m.params.get("C(per)[T.2022–2026]", 0.0)
    adj = np.where(th["per"] == "2000–2011", b_p17,
          np.where(th["per"] == "2012–2016", b_p17 - b_p12,
          np.where(th["per"] == "2022–2026", b_p17 - b_p22, 0.0)))
    th["p_adj"] = np.exp(th["log_p"] + adj)

    t_grid = np.linspace(1, th["t"].max(), 200)
    g_df = pd.DataFrame({"ln_t": np.log(t_grid), "ln_t2": np.log(t_grid)**2, "per": "2017–2021"})
    pr = m.get_prediction(g_df).summary_frame(alpha=0.05)

    fig, ax = plt.subplots(figsize=(9.2, 4.7))
    ax.axvline(12.5, color=BURGUNDY, ls="--", lw=1.2, zorder=2, label="Rupture endogène après le tome 12 (\u221256 %, p = 0,002)")
    ax.fill_between(t_grid, np.exp(pr["mean_ci_lower"]), np.exp(pr["mean_ci_upper"]), color=BURGUNDY, alpha=0.11, zorder=2)
    ax.plot(t_grid, np.exp(pr["mean"]), color=BURGUNDY, lw=2.1, zorder=4, label=f"Courbe continue (log-quadratique, R² = {m.rsquared:.2f})".replace(".", ","))
    ax.scatter(th["t"], th["p_adj"], color=NAVY, s=44, alpha=0.82, edgecolors="white", lw=0.6, zorder=5,
               label=f"Planches vendues (équiv. 2017–2021, N = {len(th)})")

    style_ax(ax, grid_axis="y")
    ax.set_yscale("log")
    ticks = [3000, 5000, 10000, 20000, 40000, 60000]
    ax.set_yticks(ticks)
    ax.set_yticklabels([fmt_eur(v) for v in ticks])
    ax.yaxis.set_minor_formatter(mpl.ticker.NullFormatter())
    ax.set_xlim(0.3, 32.5)
    ax.set_xlabel("Numéro de tome exact (Grzegorz Rosiński, série Thorgal)")
    ax.set_ylabel("Prix réel ajusté (euros constants 2025, échelle log)")
    ax.legend(loc="upper right", frameon=False, fontsize=9.4)
    plt.tight_layout()
    save_fig(fig, "fig_thorgal_rupture_tome12",
             extra_png_paths=[OUT_ANALYSES / "fig10b_thorgal_maturite_et_evolution_controlee.png"])

# ==============================================================================
# BONUS PREPRINT — Concentration (Gini 0,956) & Décote des repreneurs (5 séries)
# ==============================================================================
def make_fig_bonus_concentration_reprises():
    # Panneau A : Courbe de Lorenz CA vs Volume sur 1 655 auteurs (NB 04)
    ov_id = orig_v[orig_v["auteur_valide_bedetheque"] == True]
    ca_aut = np.sort(ov_id.groupby("auteur_canonique")["prix_reel_2025"].sum().values)
    vol_aut = np.sort(ov_id.groupby("auteur_canonique").size().values)
    p_x = np.linspace(0, 100, len(ca_aut) + 1)
    l_ca  = np.concatenate([[0], np.cumsum(ca_aut) / ca_aut.sum() * 100])
    l_vol = np.concatenate([[0], np.cumsum(vol_aut) / vol_aut.sum() * 100])

    # Panneau B : Décote des repreneurs (5 séries, NB 04 C7)
    reprises = [
        ("Blueberry",          14488,  883, -93.9, True),
        ("Thorgal",            11370,  708, -93.8, True),
        ("Spirou et Fantasio", 38247, 2662, -93.0, True),
        ("Lucky Luke",         45788, 5788, -87.4, True),
        ("Blake et Mortimer",   5571, 2378, -57.3, False),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.6, 4.4))
    ax1.plot([0, 100], [0, 100], color="#888888", ls="--", lw=0.9, label="Égalité parfaite")
    ax1.plot(p_x, l_vol, color=SLATE, lw=1.8, label="Volume de lots (Gini = 0,771)")
    ax1.plot(p_x, l_ca,  color=BURGUNDY, lw=2.3, label="Chiffre d'affaires (Gini = 0,956)")
    ax1.fill_between(p_x, l_ca, p_x, color=BURGUNDY, alpha=0.08)
    ax1.annotate("Top 1,2 % (20 auteurs)\n= 69,6 % du CA", xy=(98.8, 30.4), xytext=(52, 42),
                 fontsize=9.4, color=BURGUNDY, fontweight="bold",
                 arrowprops=dict(arrowstyle="->", color=BURGUNDY, lw=0.9))
    style_ax(ax1, grid_axis="both")
    ax1.set_xlim(0, 100); ax1.set_ylim(0, 100)
    ax1.set_xlabel("Part cumulée des dessinateurs classés par CA croissant (%)")
    ax1.set_ylabel("Part cumulée (%)")
    ax1.set_title("A. Artification sélective (1 655 auteurs, 106,0 M€)", fontsize=11.3, fontweight="bold", pad=10)
    ax1.legend(loc="upper left")

    ys = np.arange(len(reprises))[::-1]
    for y, (ser, m_cr, m_rep, dec, sig) in zip(ys, reprises):
        col = NAVY if sig else NAVY_SOFT
        ax2.barh(y, abs(dec), height=0.52, color=col, zorder=3)
        lbl_txt = fmt_pct(dec, signed=False) + (" (ns)" if not sig else "")
        ax2.text(abs(dec) + 1.8, y, lbl_txt, va="center", ha="left", fontsize=9.6,
                 fontweight=("bold" if sig else "normal"), color=(NAVY if sig else SLATE))
    style_ax(ax2, grid_axis="x")
    ax2.set_yticks(ys)
    ax2.set_yticklabels([r[0] for r in reprises], fontsize=10.3)
    ax2.set_xlim(0, 114)
    ax2.set_xlabel("Décote médiane des repreneurs par rapport au créateur (%)")
    ax2.set_title("B. Séries reprises : prime à la main fondatrice", fontsize=11.3, fontweight="bold", pad=10)

    plt.tight_layout(w_pad=2.8)
    save_fig(fig, "fig_bonus_concentration_et_reprises")

# ==============================================================================
# COMPLEMENT C — FIGURE 15b (Robustesse FE Auteur vs FE Auteur × Série, NB 05 §1bis)
# ==============================================================================
def make_fig_15b_fe_serie():
    _ACC_IN  = "àâäáãåçéèêëíìîïñóòôöõúùûüýÿÀÂÄÁÃÅÇÉÈÊËÍÌÎÏÑÓÒÔÖÕÚÙÛÜÝŸ"
    _ACC_OUT = "aaaaaaceeeeiiiinooooouuuuyyaaaaaaceeeeiiiinooooouuuuyy"
    _ACC_TBL = str.maketrans(_ACC_IN, _ACC_OUT)
    def _norm_s(s):
        return str(s or "").translate(_ACC_TBL).lower().replace("œ", "oe").replace("æ", "ae")
    _RE_JOURNAL = re.compile(r"(?:journal|hebdomadaire|magazine|edition|prepubli[a-z]*\s+dans|paru[a-z]*\s+dans|dans\s+le|dans)\s+(?:de\s+|du\s+|le\s+)?(?:tintin|spirou|pilote)\b")
    _RE_THORGAL_SP = re.compile(r"(?:mondes|jeunesse)\s+de\s+thorgal|de\s+vita|surzhenko|vignaux")
    SERIES_STRICT = [
        ("Tintin", r"\bherge\b", r"\btintin\b|\bsoviets\b|\bau congo\b|\ben amerique\b|\bcigares du pharaon\b|\blotus bleu\b|\boreille cassee\b|\bile noire\b|\bsceptre d.?ottokar\b|\bcrabe aux pinces\b|\betoile mysterieuse\b|\bsecret de la licorne\b|\btresor de rackham\b|\bboules de cristal\b|\btemple du soleil\b|\bpays de l.?or noir\b|\bobjectif lune\b|\bon a marche sur la lune\b|\baffaire tournesol\b|\bcoke en stock\b|\bau tibet\b|\bbijoux de la castafiore\b|\bvol 714\b|\bpicaros\b|\balph-?art\b"),
        ("Astérix", r"uderzo|conrad|ferri", r"\basterix\b|\bobelix\b|\bserpe d.?or\b|\btour de gaule\b|\bcombat des chefs\b|\bchez les bretons\b|\bet les normands\b|\bbouclier arverne\b|\bjeux olympiques\b|\ble chaudron\b|\ben hispanie\b|\bla zizanie\b|\bchez les helvetes\b|\bdomaine des dieux\b|\blauriers de cesar\b|\ble devin\b|\ben corse\b|\bcadeau de cesar\b|\bgrande traversee\b|\bchez les belges\b|\bgrand fosse\b|\bchez rahazade\b|\brose et le glaive\b|\brentree gauloise\b|\bciel lui tombe\b"),
        ("Blake et Mortimer", r"jacobs|juillard|aubin|sterne|ted benoit|schreder|berserik|van dongen|de moor", r"\bblake\b|\bmortimer\b|\bsecret de l.?espadon\b|\bgrande pyramide\b|\bmarque jaune\b|\benigme de l.?atlantide\b|\bmeteores\b|\bpiege diabolique\b|\baffaire du collier\b|\bprofesseur sato\b|\bmachination voronov\b|\betrange rendez-?vous\b|\bsarcophages du 6e\b|\bsanctuaire du gondwana\b|\btrente deniers\b|\bcinq lords\b|\bonde septimus\b|\bbaton de plutarque\b|\btestament de william\b"),
        ("Blueberry", r"giraud|moebius|blanc-?dumont|wilson|rouge", r"\bblueberry\b|\bfort navajo\b|\btonnerre a l.?ouest\b|\baigle solitaire\b|\bcavalier perdu\b|\bpiste des navajos\b|\betoile d.?argent\b|\bcheval de fer\b|\bpoing d.?acier\b|\bpiste des sioux\b|\bgeneral tete jaune\b|\ballemand perdu\b|\bballes d.?or\b|\bchihuahua pearl\b|\bhomme qui valait 500\b|\bballade pour un cercueil\b|\bangel face\b|\bnez casse\b|\blongue marche\b|\btribu fantome\b|\bderniere carte\b|\bbout de la piste\b|\barizona love\b|\btombstone\b|\bgeronimo\b|\bok corral\b"),
        ("Thorgal", r"rosinski", r"\bthorgal\b|\bmagicienne trahie\b|\bile des mers gelees\b|\bpays d.?aran\b|\bgalere noire\b|\bau-?dela des ombres\b|\bbrek zarith\b|\benfant des etoiles\b|\balinoe\b|\bles archers\b|\bpays qa\b|\btanatloc\b|\bcite du dieu perdu\b|\bentre terre et lumiere\b|\baaricia\b|\bmaitre des montagnes\b|\blouve\b|\bgardienne des cles\b|\bepee-?soleil\b|\bforteresse invisible\b|\bmarque des bannis\b|\bcouronne d.?ogotai\b|\barachnea\b|\bmal bleu\b|\broyaume sous le sable\b|\bkriss de valnor\b"),
        ("Spirou et Fantasio", r"franquin|fournier|janry|tome|rob-?vel|jije|yoann|morvan|munuera|schwartz|nic\b", r"\bspirou et fantasio\b|\bspirou\b|\bfantasio\b|\bchampignac\b|\bchapeaux noirs\b|\bcorne de rhinoceros\b|\bdictateur et le champignon\b|\bmauvaise tete\b|\brepaire de la murene\b|\bpirates du silence\b|\bgorille a bonne mine\b|\bmesozoique\b|\bprisonnier du bouddha\b|\bzorglub\b|\bombre du z\b|\bbretzelburg\b|\bfaiseur d.?or\b|\bglucose pour noemie\b|\babbaye truquee\b|\btora torapa\b|\btembo tabou\b|\bniokolo\b|\bcidre pour les etoiles\b|\bankou\b|\bkodo le tyran\b|\bharicots partout\b|\bcyanure\b|\bhorloger de la comete\b|\bvallee des bannis\b|\bvito la deveine\b|\brayon noir\b|\bluna fatale\b|\bmachine qui reve\b"),
        ("Lucky Luke", r"morris|achde", r"\blucky luke\b|\bdick digger\b|\bpat poker\b|\bdocteur doxey\b|\bphil defer\b|\bpieds-?bleus\b|\bjoss jamon\b|\bdalton\b|\boklahoma\b|\bmississippi\b|\bderricks\b|\bpainful gulch\b|\bbilly the kid\b|\bcollines noires\b|\bville fantome\b|\b20e de cavalerie\b|\bcalamity jane\b|\bla diligence\b|\bpied-?tendre\b|\bjesse james\b|\bwestern circus\b|\bcanyon apache\b|\bchasseur de primes\b|\bgrand duc\b|\bcavalier blanc\b|\bempereur smith\b|\bfil qui chante\b|\bsarah bernhardt\b|\bdaisy town\b|\bdaily star\b"),
        ("XIII", r"vance|jigounov", r"\bxiii\b|\bsoleil noir\b|\bla ou va l.?indien\b|\blarmes de l.?enfer\b|\bspads\b|\brouge total\b|\bjason fly\b|\bnuit du 3 aout\b|\btreize contre un\b|\bpour maria\b|\bel cascador\b|\bmontres d.?argent\b|\bsecret defense\b|\blachez les chiens\b|\bmontecristo\b|\bor de maximilien\b|\bversion irlandaise\b|\bdernier round\b"),
        ("Largo Winch", r"francq", r"\blargo\b|\bgroupe w\b|\bbusiness blues\b|\bdutch connection\b|\bmakiling\b|\bheure du tigre\b|\bvoir venise\b|\bgolden gate\b|\bprix de l.?argent\b|\bloi du dollar\b|\bgardiens du tao\b|\bvoie et la vertu\b|\bmer noire\b|\bcolere rouge\b"),
        ("Gil Jourdan", r"tillieux|gos\b", r"\bgil jourdan\b|\blibellule s.?evade\b|\bpopaine et vieux tableaux\b|\bvoiture immergee\b|\bcargos du crepuscule\b|\bxique-?xique\b|\bsurboum pour 4 roues\b|\bmoines rouges\b|\btrois taches\b|\bgant a trois doigts\b|\bchinois a deux roues\b|\bchaud et froid\b|\bpataques\b|\bcarats en vrac\b|\bpiste d.?un 33 tours\b|\bentre deux eaux\b"),
        ("Alix", r"martin, jacques|jailloux|morales|ferry|simon, christophe", r"\balix\b|\bsphinx d.?or\b|\bile maudite\b|\btiare d.?oribal\b|\bgriffe noire\b|\blegions perdues\b|\bdernier spartiate\b|\btombeau etrusque\b|\bdieu sauvage\b|\biorix le grand\b|\bprince du nil\b|\bfils de spartacus\b|\bspectre de carthage\b|\bproies du volcan\b|\benfant grec\b|\btour de babel\b|\bempereur de chine\b|\bvercingetorix\b"),
        ("Johan et Pirlouit", r"peyo|maury", r"\bjohan\b|\bpirlouit\b|\bbasenhau\b|\broucybeuf\b|\blutin du bois\b|\bpierre de lune\b|\bserment des vikings\b|\bsource des dieux\b|\bfleche noire\b|\bsire de montresor\b|\bflute a six schtroumpfs\b|\bsept fontaines\b|\bcastellac\b|\bpays maudit\b|\bmaltrochu\b"),
        ("Les Schtroumpfs", r"peyo|borecki|garray|diaz", r"\bschtroumpf"),
        ("L'Incal", r"moebius|giraud|janjetov|ladronn", r"\bincal\b|\bce qui est en bas\b|\bce qui est en haut\b|\bgalaxie qui songe\b|\bplanete difool\b"),
        ("Blacksad", r"guarnido", r"\bblacksad\b|\bquelque part entre les ombres\b|\barctic-?nation\b|\bame rouge\b|\bamarillo\b"),
        ("La Quête de l'Oiseau du Temps", r"loisel|lidwine|aouamri|mallie|etien", r"\boiseau du temps\b|\bconque de ramor\b|\btemple de l.?oubli\b|\brige\b|\boeuf des tenebres\b|\bami javin\b"),
        ("Valérian", r"mezieres", r"\bvalerian\b|\beaux mouvantes\b|\bmille planetes\b|\bpays sans etoile\b|\balflolol\b|\boiseaux du maitre\b|\bambassadeur des ombres\b|\bterres truquees\b|\bheros de l.?equinoxe\b|\bmetro chatelet\b|\bbrooklyn station\b|\binverloch\b|\bhypsis\b"),
        ("Buck Danny", r"hubinon|bergese|winis|formosa", r"\bbuck danny\b|\bjaps attaquent\b|\bmidway\b|\bfils du ciel\b|\btigres volants\b|\bdragon noir\b|\bbirmanie\b|\bmer rouge\b|\bpirates du desert\b|\bgangsters du petrole\b|\bpilotes d.?essai\b|\bciel de coree\b|\bavions sans pilotes\b|\bpatrouille a l.?aube\b|\blady x\b|\bmalaisie\b|\bsoucoupes volantes\b"),
        ("Corto Maltese", r"pratt|pellejero", r"\bcorto maltese\b|\bcorto\b|\bballade de la mer salee\b|\bcapricorne\b|\btoujours un peu plus loin\b|\bles celtiques\b|\bles ethiopiques\b|\ben siberie\b|\bfable de venise\b|\bsamarkand\b|\bhelvetiques\b"),
        ("Lanfeust de Troy", r"tarquin", r"\blanfeust\b|\bmagohamoth\b|\bthanos\b|\bcastel or-?azur\b|\beckmul\b|\bharuspice\b|\bcixi\b|\bpetaures\b|\bbete fabuleuse\b"),
        ("Tanguy et Laverdure", r"uderzo|jije|coutelis|serres|fernandez|garreta", r"\btanguy\b|\blaverdure\b|\becole des aigles\b|\bcocardes\b|\bdanger dans le ciel\b|\bcigognes\b|\bmirage sur l.?orient\b|\bcanon bleu\b|\bcap zero\b|\bpirates du ciel\b|\banges noirs\b|\bdestination pacifique\b|\bmururoa\b"),
        ("Michel Vaillant", r"graton|beneteau|bourgne", r"\bmichel vaillant\b|\bgrand defi\b|\bpilote sans visage\b|\bcircuit de la peur\b|\broute de nuit\b|\bsteve warson\b|\b8e pilote\b|\bhonneur du samourai\b|\bindianapolis\b|\bkonigsfeld\b|\bconcerto pour pilotes\b|\bcirque infernal\b"),
        ("Yoko Tsuno", r"leloup", r"\byoko tsuno\b|\btrio de l.?etrange\b|\borgue du diable\b|\bforge de vulcain\b|\baventures electroniques\b|\bmessage pour l.?eternite\b|\bvinea\b|\bfrontiere de la vie\b|\bfille du vent\b|\blumiere d.?ixo\b|\bspirale du temps\b|\bproie et l.?ombre\b"),
    ]
    _COMP_STRICT = [(name, re.compile(aut_re), re.compile(pat_re)) for name, aut_re, pat_re in SERIES_STRICT]
    def detect_serie(auteur, titre, desc):
        a_norm = _norm_s(auteur)
        txt_clean = _RE_JOURNAL.sub(" ", _norm_s(f"{titre or ''} | {desc or ''}"))
        for name, aut_re, pat_re in _COMP_STRICT:
            if aut_re.search(a_norm) and pat_re.search(txt_clean):
                if name == "Thorgal" and _RE_THORGAL_SP.search(txt_clean):
                    continue
                return name
        return None

    tome_mask = df["tranche_tome"].isin(["Tome 1", "Tomes 2-3", "Tomes 4-10", "Tomes 11-20", "Tome 21+"])
    df_t = df[tome_mask & (df["prix_reel_2025"] > 0) & df["auteur_canonique"].notna()].copy()
    df_t["serie_canonique"] = [detect_serie(a, t, d) for a, t, d in zip(df_t["auteur_canonique"], df_t["titre_brut"], df_t["description_propre"])]
    df_t["auteur_x_serie"] = np.where(df_t["serie_canonique"].notna(),
                                      df_t["auteur_canonique"].astype(str) + " | " + df_t["serie_canonique"].astype(str), None)
    tr_keys = ["Tome 1", "Tomes 2-3", "Tomes 11-20", "Tome 21+"]
    plot_store = {}
    for label, mask_type in [
        ("Albums EO", (df_t["nature_lot"] == "album") & (df_t["description_propre"].fillna("").str.contains(r"\beo\b|édition originale|edition originale", case=False, regex=True))),
        ("Planches", df_t["nature_lot"] == "planche_originale"),
    ]:
        sub_all = df_t[mask_type].copy()
        sub_all["log_p"] = np.log(sub_all["prix_reel_2025"])
        sub_all["ded"] = sub_all["dedicace"].fillna(False).astype(float)
        sub_all["lsurf"] = np.log(sub_all["surface_cm2"].fillna(sub_all["surface_cm2"].median()).clip(lower=10))
        t_cols = []
        for tk in tr_keys:
            cname = "t_" + tk.replace(" ", "_").replace("+", "p").replace("-", "_")
            sub_all[cname] = (sub_all["tranche_tome"] == tk).astype(float)
            t_cols.append((cname, tk))
        x_base = [c for c, _ in t_cols] + ["ded", "lsurf"]
        sub_ser = sub_all[sub_all["auteur_x_serie"].notna()].copy()
        m_a, s_a = fit_fe_within(sub_all, "log_p", x_base, ["vente_annee"], "auteur_canonique")
        m_s, s_s = fit_fe_within(sub_ser, "log_p", x_base, ["vente_annee"], "auteur_x_serie")
        plot_store[label] = (m_a, len(s_a), s_a["auteur_canonique"].nunique(), m_s, len(s_s), s_s["auteur_x_serie"].nunique())

    fig, axes = plt.subplots(1, 2, figsize=(11.4, 4.4), sharey=True)
    order_x = ["Tome 1", "Tomes 2–3", "Tomes 4–10\n(Réf.)", "Tomes 11–20", "Tome 21+"]
    col_map = {"Tome 1": "t_Tome_1", "Tomes 2–3": "t_Tomes_2_3", "Tomes 11–20": "t_Tomes_11_20", "Tome 21+": "t_Tome_21p"}
    x_pos = np.arange(len(order_x))
    for ax, (label, panel_title) in zip(axes, [
        ("Albums EO", "A. Albums en édition originale"),
        ("Planches", "B. Planches originales"),
    ]):
        m_a, na, ka, m_s, ns, ks = plot_store[label]
        ax.axhline(0, color="#666666", ls="--", lw=0.85, zorder=1)
        for offset, mod, col_hex, marker, leg in [
            (-0.14, m_a, NAVY, "o", f"Effet fixe auteur (N = {fmt_int(na)}, {ka} aut.)"),
            (+0.14, m_s, BURGUNDY, "s", f"Effet fixe auteur × série (N = {fmt_int(ns)}, {ks} couples)"),
        ]:
            ys, err_lo, err_hi = [], [], []
            for lbl in ["Tome 1", "Tomes 2–3", "REF", "Tomes 11–20", "Tome 21+"]:
                if lbl == "REF":
                    ys.append(0.0); err_lo.append(0.0); err_hi.append(0.0)
                else:
                    c = col_map[lbl]
                    b, se = mod.params[c], mod.bse[c]
                    val = (np.exp(b) - 1) * 100
                    lo = (np.exp(b - 1.96 * se) - 1) * 100
                    hi = (np.exp(b + 1.96 * se) - 1) * 100
                    ys.append(val); err_lo.append(val - lo); err_hi.append(hi - val)
            ax.errorbar(x_pos + offset, ys, yerr=[err_lo, err_hi], fmt=marker + "-", color=col_hex,
                        lw=1.75, markersize=5.8, capsize=3.2, zorder=3, label=leg)
        style_ax(ax, grid_axis="y")
        ax.set_xticks(x_pos)
        ax.set_xticklabels(order_x, fontsize=10)
        ax.set_yticks([-50, 0, 50, 100, 150])
        ax.set_yticklabels(["\u221250 %", "0 %", "+50 %", "+100 %", "+150 %"])
        ax.set_title(panel_title, fontsize=11.5, fontweight="bold", pad=8)
        ax.legend(frameon=False, fontsize=9.2, loc="upper right")
    axes[0].set_ylabel("Écart de prix réel 2025 vs Tomes 4–10 (sans maison)")
    plt.tight_layout(w_pad=2.0)
    save_fig(fig, "fig_15b_rang_tome_fe_auteur_vs_serie",
             extra_png_paths=[OUT_ANALYSES / "fig01b_effet_tome_fe_auteur_vs_serie.png"])

if __name__ == "__main__":
    print("\nGénération de la suite complète harmonisée (PNG 300 DPI + PDF vectoriel)...")
    make_fig_01()
    make_fig_04()
    make_fig_07()
    make_fig_08()
    make_fig_09()
    make_fig_11_and_12()
    make_fig_13()
    make_fig_15()
    make_fig_15b_fe_serie()
    make_fig_16()
    make_fig_11a_hurdle()
    make_fig_10b_thorgal()
    make_fig_bonus_concentration_reprises()
    print("\nTERMINÉ ! Toutes les figures harmonisées sont dans figures/rapport_preprint/ (+ mises à jour analyses/ & cycle_marche/).")
