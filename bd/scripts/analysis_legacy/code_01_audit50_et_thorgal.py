"""
=============================================================================
ANALYSE 01 : AUDIT QUALITE 50 LOTS (numero_tome) & TEST COURBE EN CLOCHE
SPECIFIQUE SUR LES PLANCHES ORIGINALES DE THORGAL (GRZEGORZ ROSINSKI)
=============================================================================
Script reproductible associe au rapport :
  rapports_analyses/01_Effet_Numero_Tome_et_Courbe_Cloche_Thorgal.md
"""
import os
import numpy as np
import pandas as pd
import statsmodels.api as sm
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARQUET = os.path.join(ROOT, "bd_master_standardise.parquet")
OUT_FIG = os.path.join(ROOT, "rapports_analyses", "fig01_effet_tome_albums_vs_thorgal.png")

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Garamond", "Georgia", "DejaVu Serif", "DejaVu Sans"],
    "font.sans-serif": ["Garamond", "DejaVu Sans"],
    "mathtext.fontset": "stix",
    "axes.unicode_minus": False,
    "font.size": 11.0,
    "axes.titlesize": 13.0,
    "axes.titleweight": "bold",
    "axes.labelsize": 11.0,
    "xtick.labelsize": 10.5,
    "ytick.labelsize": 10.5,
    "legend.fontsize": 9.8,
    "axes.edgecolor": "#CCCCCC",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.alpha": 0.3,
    "grid.linestyle": "--",
})

def main():
    df = pd.read_parquet(PARQUET)
    print(f"Dataset Master charge : {len(df):,} lots, {len(df.columns)} colonnes.\n")

    # =========================================================================
    # PARTIE 1 : AUDIT QUALITE STRATIFIE SUR 50 LOTS (25 REGEX + 25 DICO)
    # =========================================================================
    print("=" * 80)
    print("1. AUDIT QUALITE STRATIFIE SUR 50 LOTS (random_state=2026)")
    print("=" * 80)
    s_reg = df[df["source_tome"].isin(["regex_explicite", "regex_ordinal"])].sample(25, random_state=2026)
    s_dic = df[df["source_tome"] == "dictionnaire_serie"].sample(25, random_state=2026)

    print("\n--- ECHANTILLON A : 25 LOTS REGEX ---")
    for idx, (_, r) in enumerate(s_reg.iterrows(), 1):
        txt = f"{r['titre_brut']} || {str(r['description_propre'])[:110]}".replace("\n", " ")
        print(f"R{idx:02d} | T.{int(r['numero_tome']):2d} | {str(r['nature_lot']):20s} | {str(r['auteur_canonique']):18s} | {txt[:125]}")

    print("\n--- ECHANTILLON B : 25 LOTS DICTIONNAIRE ---")
    for idx, (_, r) in enumerate(s_dic.iterrows(), 1):
        txt = f"{r['titre_brut']} || {str(r['description_propre'])[:110]}".replace("\n", " ")
        print(f"D{idx:02d} | T.{int(r['numero_tome']):2d} | {str(r['nature_lot']):20s} | {str(r['auteur_canonique']):18s} | {txt[:125]}")

    # =========================================================================
    # PARTIE 2 : TEST DE LA COURBE EN CLOCHE SUR LES PLANCHES DE THORGAL
    # (100 % ROSINSKI — HORS SERIES DERIVEES LES MONDES / JEUNESSE DE THORGAL)
    # =========================================================================
    print("\n" + "=" * 80)
    print("2. FOCUS PLANCHES ORIGINALES DE THORGAL (ROSINSKI PUR)")
    print("=" * 80)
    txt_all = (
        df["auteur_brut"].fillna("") + " " +
        df["auteur_canonique"].fillna("") + " " +
        df["titre_brut"].fillna("") + " " +
        df["description_propre"].fillna("")
    ).str.lower()

    is_thorgal = txt_all.str.contains("thorgal", regex=False)
    is_spinoff = txt_all.str.contains(r"(?:mondes|jeunesse)\s+de\s+thorgal|de\s+vita|surzhenko|vignaux|roman\s+surzhenko", regex=True)
    is_rosinski = (df["auteur_canonique"].fillna("").str.lower().str.contains("rosinski")) | txt_all.str.contains("rosinski", regex=False)

    pl_thorgal_all = df[(df["nature_lot"] == "planche_originale") & is_thorgal & is_rosinski & (~is_spinoff)].copy()
    pl_thorgal_tome = pl_thorgal_all[pl_thorgal_all["numero_tome"].notna()].copy()
    pl_thorgal_vend = pl_thorgal_tome[pl_thorgal_tome["prix_reel_2025"].notna() & (pl_thorgal_tome["prix_reel_2025"] > 0)].copy()

    print(f"Total planches originales Thorgal (Rosinski pur) : {len(pl_thorgal_all)}")
    print(f"  dont avec numero_tome identifie                : {len(pl_thorgal_tome)}")
    print(f"  dont vendues avec prix reel 2025               : {len(pl_thorgal_vend)}")

    # Decoupage exact de Florian Bourguet (entretien 1:12:00) :
    # Tomes 1-3 (debuts), Tomes 4-12 (age d'or), Tomes 13-16 (fin classique), Tomes 17+ (tardifs)
    bins_b = [0, 3, 12, 16, 100]
    labels_b = ["Tomes 1-3\n(Débuts)", "Tomes 4-12\n(Âge d'or)", "Tomes 13-16\n(Fin classique)", "Tomes 17+\n(Tardifs)"]
    pl_thorgal_vend["tranche_bourguet"] = pd.cut(pl_thorgal_vend["numero_tome"], bins=bins_b, labels=labels_b)
    pl_thorgal_tome["tranche_bourguet"] = pd.cut(pl_thorgal_tome["numero_tome"], bins=bins_b, labels=labels_b)

    gs_th = pl_thorgal_tome[pl_thorgal_tome["eligible_hurdle_stage1"] == True]
    tab_b = pd.DataFrame({
        "n_vendus": pl_thorgal_vend.groupby("tranche_bourguet", observed=False).size(),
        "med_reel_2025": pl_thorgal_vend.groupby("tranche_bourguet", observed=False)["prix_reel_2025"].median(),
        "moy_reel_2025": pl_thorgal_vend.groupby("tranche_bourguet", observed=False)["prix_reel_2025"].mean(),
        "q25_reel_2025": pl_thorgal_vend.groupby("tranche_bourguet", observed=False)["prix_reel_2025"].quantile(0.25),
        "q75_reel_2025": pl_thorgal_vend.groupby("tranche_bourguet", observed=False)["prix_reel_2025"].quantile(0.75),
        "taux_vente_%": gs_th.groupby("tranche_bourguet", observed=False)["est_vendu"].mean() * 100,
    }).round(1)
    print("\n--- STATISTIQUES PAR TRANCHE BOURGUET (EUROS CONSTANTS 2025) ---")
    print(tab_b.to_string())

    # Detail tome par tome
    print("\n--- DETAIL TOME PAR TOME (PLANCHES VENDUES THORGAL / ROSINSKI PUR) ---")
    by_t = pl_thorgal_vend.groupby("numero_tome")["prix_reel_2025"].agg(["count", "median", "mean", "min", "max"]).round(0)
    print(by_t.to_string())

    # Liste des planches T.13+ pour transparence totale
    print("\n--- DETAIL DES PLANCHES THORGAL T.13+ (VERIFICATION MANUELLE) ---")
    for _, r in pl_thorgal_vend[pl_thorgal_vend["numero_tome"] >= 13].sort_values("numero_tome").iterrows():
        print(f"  T.{int(r['numero_tome']):2d} | {int(r['vente_annee'])} | {str(r['maison']):15s} | {r['prix_reel_2025']:8.0f} EUR | {str(r['titre_brut'])[:75]}")

    # Regression controlee OLS sur les planches Thorgal pures (log prix reel 2025 ~ tranche_bourguet + periode + maison)
    d = pl_thorgal_vend.copy()
    d["log_p"] = np.log(d["prix_reel_2025"])
    d["t1_3"] = (d["numero_tome"] <= 3).astype(float)
    d["t13_16"] = ((d["numero_tome"] >= 13) & (d["numero_tome"] <= 16)).astype(float)
    d["t17p"] = (d["numero_tome"] >= 17).astype(float)
    d["post_2015"] = (d["vente_annee"] >= 2015).astype(float)
    d["maison_top"] = d["maison"].isin(["Artcurial", "Christie's", "Daniel Maghen"]).astype(float)

    # Modele 1 : Sans controles (ecarts bruts en log)
    X1 = sm.add_constant(d[["t1_3", "t13_16", "t17p"]])
    m1 = sm.OLS(d["log_p"], X1).fit(cov_type="HC3")

    # Modele 2 : Avec controles (periode post-2015 + maisons prestige)
    X2 = sm.add_constant(d[["t1_3", "t13_16", "t17p", "post_2015", "maison_top"]])
    m2 = sm.OLS(d["log_p"], X2).fit(cov_type="HC3")

    # Modele 3 : Forme quadratique continue (tome + tome^2) pour tester formellement la concavite (cloche)
    d["tome_c"] = d["numero_tome"]
    d["tome_sq"] = d["numero_tome"] ** 2
    X3 = sm.add_constant(d[["tome_c", "tome_sq", "post_2015", "maison_top"]])
    m3 = sm.OLS(d["log_p"], X3).fit(cov_type="HC3")
    sommet_estime = -m3.params["tome_c"] / (2 * m3.params["tome_sq"]) if m3.params["tome_sq"] < 0 else np.nan

    print("\n--- REGRESSIONS ECONOMETRIQUES SUR PLANCHES THORGAL (ROSINSKI PUR, N=%d, ref=Tomes 4-12) ---" % len(d))
    for lbl_m, mod in [("M1 (brut, HC3)", m1), ("M2 (controle periode + maison prestige, HC3)", m2)]:
        print(f"\n  {lbl_m} | R2={mod.rsquared:.3f} | R2_adj={mod.rsquared_adj:.3f}")
        for col, name in [("t1_3", "Tomes 1-3 vs 4-12"), ("t13_16", "Tomes 13-16 vs 4-12"), ("t17p", "Tomes 17+ vs 4-12")]:
            b, p = mod.params[col], mod.pvalues[col]
            print(f"    {name:22s}: beta={b:+.3f} ({(np.exp(b)-1)*100:+5.1f}%), p={p:.4g}")

    print(f"\n  M3 (Forme quadratique continue tome + tome^2, HC3) | R2={m3.rsquared:.3f}")
    print(f"    tome     : beta={m3.params['tome_c']:+.4f} (p={m3.pvalues['tome_c']:.4g})")
    print(f"    tome^2   : beta={m3.params['tome_sq']:+.5f} (p={m3.pvalues['tome_sq']:.4g})")
    print(f"    Sommet theorique de la parabole : Tome {sommet_estime:.1f}")

    # =========================================================================
    # PARTIE 3 : GENERATION DE LA FIGURE 01 (2 PANNEAUX)
    # =========================================================================
    txt_low = (df["titre_brut"].fillna("") + " " + df["description_propre"].fillna("")).str.lower()
    is_eo = txt_low.str.contains(r"\be\.?o\.?\b|édition originale|edition originale|1ère édition|première édition|1re édition", regex=True)

    # Estimation des effets intra-auteur globaux (Albums EO vs Planches originales)
    def run_fe_global(mask, use_surf):
        dg = df[mask & df["numero_tome"].notna() & df["prix_reel_2025"].notna() & (df["prix_reel_2025"] > 0) & df["auteur_canonique"].notna()].copy()
        vc = dg["auteur_canonique"].value_counts()
        dg = dg[dg["auteur_canonique"].isin(vc[vc >= 5].index)].copy()
        dg["log_p"] = np.log(dg["prix_reel_2025"])
        dg["ded_int"] = dg["dedicace"].fillna(False).astype(float)
        for tr, col in [("Tome 1", "t1"), ("Tomes 2-3", "t2_3"), ("Tomes 11-20", "t11_20"), ("Tome 21+", "t21p")]:
            dg[col] = (dg["tranche_tome"] == tr).astype(float)
        bcols = ["t1", "t2_3", "t11_20", "t21p", "ded_int"]
        if use_surf:
            dg["log_surf"] = np.log(dg["surface_cm2"].clip(lower=10)).fillna(np.log(dg["surface_cm2"].median()))
            dg["surf_miss"] = dg["surface_cm2"].isna().astype(float)
            bcols += ["log_surf", "surf_miss"]
        Xg = pd.concat([
            dg[bcols],
            pd.get_dummies(dg["vente_annee"], prefix="yr", drop_first=True, dtype=float),
            pd.get_dummies(dg["maison"], prefix="m", drop_first=True, dtype=float),
        ], axis=1)
        g = dg["auteur_canonique"]
        mg = sm.OLS(dg["log_p"] - dg["log_p"].groupby(g).transform("mean"),
                    Xg - Xg.groupby(g).transform("mean")).fit(cov_type="cluster", cov_kwds={"groups": g})
        vals, errs = [], []
        for col in ["t1", "t2_3", None, "t11_20", "t21p"]:
            if col is None:
                vals.append(0.0); errs.append(0.0)
            else:
                b, se = mg.params[col], mg.bse[col]
                vals.append((np.exp(b) - 1) * 100)
                errs.append(1.96 * se * np.exp(b) * 100)
        return vals, errs, len(dg)

    alb_v, alb_e, n_alb = run_fe_global((df["nature_lot"] == "album") & is_eo, False)
    pla_v, pla_e, n_pla = run_fe_global(df["nature_lot"] == "planche_originale", True)

    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.8), dpi=160)

    # Panneau gauche : Loi opposee Globale (Albums EO vs Planches originales, FE auteur)
    ax1 = axes[0]
    x_lbl = ["Tome 1", "Tomes 2-3", "Tomes 4-10\n(Réf. = 0%)", "Tomes 11-20", "Tome 21+"]
    x_pos = np.arange(len(x_lbl))
    ax1.axhline(0, color="#444444", linewidth=1.0, linestyle="--", zorder=1)
    ax1.errorbar(x_pos - 0.08, alb_v, yerr=alb_e, fmt="-o", color="#C0392B", linewidth=2.2,
                 markersize=7, capsize=4, label=f"Albums EO (N={n_alb:,}) — Chute monotone")
    ax1.errorbar(x_pos + 0.08, pla_v, yerr=pla_e, fmt="-s", color="#1F4E79", linewidth=2.2,
                 markersize=7, capsize=4, label=f"Planches originales (N={n_pla:,}) — Cloche")
    for xi, (av, pv) in enumerate(zip(alb_v, pla_v)):
        if xi != 2:
            ax1.annotate(f"{av:+.0f}%", (xi - 0.08, av), textcoords="offset points", xytext=(-18 if xi == 0 else 0, 12 if av > 0 else -18),
                         ha="center", fontsize=8.5, fontweight="bold", color="#C0392B")
            ax1.annotate(f"{pv:+.0f}%", (xi + 0.08, pv), textcoords="offset points", xytext=(16 if xi in (0, 1) else 0, -16 if pv < 0 else 12),
                         ha="center", fontsize=8.5, fontweight="bold", color="#1F4E79")
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(x_lbl, fontsize=9)
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax1.set_ylabel("Écart de prix réel 2025 vs Tomes 4-10 (FE auteur)", fontsize=9.5)
    ax1.set_title("A. Loi inverse sur l'ensemble du marché\n(Effets fixes auteur + année + maison + surface)", fontsize=11, fontweight="bold", pad=10)
    ax1.legend(loc="upper right", frameon=True, facecolor="white", fontsize=8.5)
    ax1.set_ylim(-88, 118)

    # Panneau droit : Courbe en cloche pure sur les planches de Thorgal (Rosinski)
    ax2 = axes[1]
    meds = tab_b["med_reel_2025"].values
    q25s = tab_b["q25_reel_2025"].values
    q75s = tab_b["q75_reel_2025"].values
    ns   = tab_b["n_vendus"].values
    colors_bar = ["#6BAED6", "#1F4E79", "#E67E22", "#C0392B"]
    xp2 = np.arange(len(labels_b))
    bars = ax2.bar(xp2, meds, width=0.56, color=colors_bar, alpha=0.88, edgecolor="#222222", linewidth=0.7, zorder=3)
    # Barres IQR (Q25 - Q75)
    ax2.errorbar(xp2, meds, yerr=[meds - q25s, q75s - meds], fmt="none", ecolor="#222222",
                 elinewidth=1.4, capsize=5, zorder=4, label="Intervalle interquartile (Q25–Q75)")
    # Nuage des points individuels (jitter leger)
    rng = np.random.default_rng(42)
    for idx_t, lbl_t in enumerate(labels_b):
        sub_p = pl_thorgal_vend.loc[pl_thorgal_vend["tranche_bourguet"] == lbl_t, "prix_reel_2025"].values
        jitter = rng.uniform(-0.14, 0.14, size=len(sub_p))
        ax2.scatter(np.full_like(sub_p, idx_t, dtype=float) + jitter, sub_p,
                    color="#111111", alpha=0.35, s=22, zorder=5)
    for idx_t, (m_val, n_val, q75_val) in enumerate(zip(meds, ns, q75s)):
        ax2.text(idx_t, max(m_val, q75_val) + 1200, f"{m_val:,.0f} €\n(n={int(n_val)})".replace(",", " "),
                 ha="center", va="bottom", fontsize=9, fontweight="bold", color="#111111")
    ax2.set_xticks(xp2)
    ax2.set_xticklabels(labels_b, fontsize=9)
    ax2.yaxis.set_major_formatter(mtick.FuncFormatter(lambda x, pos: f"{int(x):,} €".replace(",", " ")))
    ax2.set_ylabel("Prix marteau réel (euros constants 2025)", fontsize=9.5)
    ax2.set_title(f"B. Vérification sur les planches de Thorgal (Rosinski pur, N={len(pl_thorgal_vend)})\nMédiane, Q25–Q75 et adjudications individuelles", fontsize=11, fontweight="bold", pad=10)
    ax2.set_ylim(0, max(pl_thorgal_vend["prix_reel_2025"].max(), q75s.max()) * 1.15)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", fontsize=8.5)

    fig.tight_layout(pad=2.0)
    fig.savefig(OUT_FIG, dpi=160, bbox_inches="tight")
    print(f"\nFigure sauvegardee : {OUT_FIG}")

if __name__ == "__main__":
    main()
