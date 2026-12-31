"""
=============================================================================
ANALYSE 09 : ECONOMETRIE VISION PAR ORDINATEUR SUR LES PLANCHES ORIGINALES
(11 027 planches propres Qwen2.5-VL-3B x Master v2, euros constants 2025, Garamond)
=============================================================================
Etapes :
  1. Audit de calibration VLM, decouverte via l'audit humain en aveugle (N=50)
     du bug d'URL double '|' sur Coutau-Begarie (2 933 lots exclus -> 11 027
     planches propres sur 5 maisons), et exclusion des 3 artefacts 3B
     (is_planche_tableau 92.4%, has_large_panel 0.1%, has_female_character 95.4%).
  2. Statistiques descriptives & tests non-parametriques (Kruskal-Wallis, Mann-Whitney).
  3. Etape 1 — Liquidite (LPM FE Auteur + controle Probit AME, lots sains).
  4. Etape 2 — Prix marteau reel 2025 (MCO FE Auteur + Maison + Annee + Surface
     + Dedicace + Signature, SE clusterisees par auteur) + Triptyque de Bourguet.
  5. Tests de robustesse (hors crayonnes, hors Top 5 auteurs, + tranche_tome).
  6. Analyse croisee et test de synergie : Glamour x Couleur & Femme 1er plan x Couleur
     (4 cellules, tests de Wald de super-additivite, liquidite & prix FE, robustesse).
  7. Audit humain en aveugle (N=50 total / N=36 hors bug URL '|') : Accord,
     Kappa de Cohen, F1, Spearman, Fisher p-values + figure fig09d.
  8. Generation de 4 figures HD en police GARAMOND :
     - rapports_analyses/fig09a_vision_cases_bulles_couleur_realisme.png
     - rapports_analyses/fig09b_vision_forest_plot_et_bourguet.png
     - rapports_analyses/fig09c_vision_interaction_glamour_femme_couleur.png
     - rapports_analyses/fig09d_audit_humain_vs_ia.png
=============================================================================
"""
import os
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(ROOT, "rapports_analyses")
MASTER_PQ = os.path.join(ROOT, "bd_master_standardise.parquet")
VISION_PQ = os.path.join(ROOT, "planches_vision_features.parquet")

# Charte permanente GARAMOND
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
    "xtick.labelsize": 10.2,
    "ytick.labelsize": 10.2,
    "legend.fontsize": 9.5,
    "axes.edgecolor": "#CCCCCC",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.alpha": 0.28,
    "grid.linestyle": "--",
})

BLUE_DARK = "#1F4E79"
BLUE_MID  = "#4A90D9"
RED_DARK  = "#C0392B"
ORANGE    = "#E67E22"
GREEN     = "#27AE60"
GREY      = "#7F8C8D"

def fmt_p(p):
    if pd.isna(p):
        return "NaN"
    if p < 1e-4:
        return f"{p:.2e}"
    return f"{p:.4f}"

def within_fe_ols(d, y_col, x_cols, fe_col, cluster_col=None):
    g = d[fe_col]
    y_dm = d[y_col] - d[y_col].groupby(g).transform("mean")
    X_dm = d[x_cols] - d[x_cols].groupby(g).transform("mean")
    keep = [c for c in X_dm.columns if X_dm[c].std() > 1e-10]
    X_dm = X_dm[keep]
    if cluster_col is not None:
        return sm.OLS(y_dm, X_dm).fit(cov_type="cluster", cov_kwds={"groups": d[cluster_col]})
    return sm.OLS(y_dm, X_dm).fit(cov_type="HC1")


def main():
    df = pd.read_parquet(MASTER_PQ)
    dv = pd.read_parquet(VISION_PQ)
    df["lot_uid"] = df["lot_uid"].astype(str)
    dv["lot_uid"] = dv["lot_uid"].astype(str)
    dv_ok = dv[dv["status"] == "ok"].copy()
    mask_pipe = dv_ok["url_image"].astype(str).str.contains(r"\|")
    n_pipe = int(mask_pipe.sum())
    dv_clean = dv_ok[~mask_pipe].copy()

    m = df.merge(dv_clean, on="lot_uid", how="inner")
    print("=" * 84)
    print(f"FUSION MASTER v2 x VISION : {len(dv_ok):,} status=='ok' -> -{n_pipe:,} URL doubles '|' (Coutau-Begarie) -> {len(m):,} planches PROPRES")
    print("=" * 84)

    # Conversion propre des variables retenues (apres audit de calibration)
    for c in ["has_speech_bubbles", "is_color", "female_is_prominent", "is_glamour_or_pinup",
              "has_main_hero_closeup", "has_rich_decor", "is_sketch_or_unfinished",
              "is_standalone_gag", "is_opening_plate_or_title"]:
        m[c] = m[c].map({True: 1.0, False: 0.0})

    m["num_panels"] = pd.to_numeric(m["num_panels"], errors="coerce")
    m["num_bubbles"] = pd.to_numeric(m["num_bubbles"], errors="coerce")
    m["style_realisme_score"] = pd.to_numeric(m["style_realisme_score"], errors="coerce")

    # Variables derivees propres (remplacant les 3 artefacts VLM-3B)
    m["planche_1_case"]   = (m["num_panels"] == 1).astype(float)
    m["planche_2_4"]      = m["num_panels"].between(2, 4).astype(float)
    m["planche_5_7"]      = m["num_panels"].between(5, 7).astype(float)
    m["planche_8p"]       = (m["num_panels"] >= 8).astype(float)
    m["planche_aeree"]    = (m["num_panels"] <= 4).astype(float)
    m["log_panels"]       = np.log(m["num_panels"].clip(lower=1))
    m["log_bubbles"]      = np.log1p(m["num_bubbles"].clip(lower=0))
    m["sans_bulles"]      = (1.0 - m["has_speech_bubbles"])
    m["triptyque_strict"] = ((m["planche_aeree"] == 1) & (m["female_is_prominent"] == 1) & (m["has_main_hero_closeup"] == 1)).astype(float)
    m["fem_x_aeree"]      = m["female_is_prominent"] * m["planche_aeree"]
    m["glam_x_aeree"]     = m["is_glamour_or_pinup"] * m["planche_aeree"]

    m["log_surf"] = np.log(m["surface_cm2"].clip(lower=10)).fillna(np.log(m["surface_cm2"].median()))
    m["surf_miss"] = m["surface_cm2"].isna().astype(float)
    m["ded_int"] = m["dedicace"].fillna(False).astype(float)
    m["signe_int"] = m["signe"].fillna(False).astype(float)
    m["tranche_cases"] = pd.cut(m["num_panels"], bins=[0, 1, 4, 7, 100],
                                labels=["1 case\n(Tableau)", "2–4 cases\n(Aérée)", "5–7 cases\n(Standard)", "8+ cases\n(Dense)"])

    print("\n--- Distribution style_realisme_score ---")
    print(m["style_realisme_score"].value_counts(dropna=False).sort_index().to_string())

    # =========================================================================
    # 1. DESCRIPTIFS BRUTS + TESTS NON-PARAMETRIQUES (KRUSKAL / MANN-WHITNEY)
    # =========================================================================
    mv = m[(m["prix_reel_2025"].notna()) & (m["prix_reel_2025"] > 0)].copy()
    ms = m[m["eligible_hurdle_stage1"] == True].copy()
    print(f"\nEchantillon vendus (prix_reel_2025 > 0) : N = {len(mv):,}")
    print(f"Echantillon liquidite (lots sains)      : N = {len(ms):,}")

    print("\n=== 1. STATISTIQUES DESCRIPTIVES PAR TRANCHE DE CASES (EUROS CONSTANTS 2025) ===")
    tab_c = pd.DataFrame({
        "n_vendus": mv.groupby("tranche_cases", observed=False).size(),
        "med_2025": mv.groupby("tranche_cases", observed=False)["prix_reel_2025"].median(),
        "q75_2025": mv.groupby("tranche_cases", observed=False)["prix_reel_2025"].quantile(0.75),
        "taux_vente_%": ms.groupby("tranche_cases", observed=False)["est_vendu"].mean() * 100,
    }).round(1)
    print(tab_c.to_string())
    grps_c = [mv.loc[mv["tranche_cases"] == k, "prix_reel_2025"].values for k in tab_c.index]
    H_c, p_kw_c = stats.kruskal(*grps_c)
    chi_vc, p_vc = stats.chi2_contingency(pd.crosstab(ms["tranche_cases"], ms["est_vendu"]))[:2]
    print(f"  Kruskal-Wallis prix 4 tranches cases : H={H_c:.2f}, p={fmt_p(p_kw_c)}")
    print(f"  Chi2 taux de vente 4 tranches cases  : chi2={chi_vc:.2f}, p={fmt_p(p_vc)}")

    print("\n=== 2. COMPARAISONS BRUTES BINAIRES (PRIX REEL 2025 & TAUX DE VENTE) ===")
    for col, lbl in [
        ("planche_1_case", "Planche 1 case (num_panels==1)"),
        ("sans_bulles", "Absence totale de bulles"),
        ("is_color", "Couleur directe vs N&B"),
        ("female_is_prominent", "Personnage feminin 1er plan"),
        ("is_glamour_or_pinup", "Registre glamour / pin-up"),
        ("has_main_hero_closeup", "Gros plan heros principal"),
        ("has_rich_decor", "Decor riche / detaille"),
        ("is_sketch_or_unfinished", "Crayonne / esquisse"),
        ("is_standalone_gag", "Gag autonome en 1 planche"),
        ("is_opening_plate_or_title", "Planche d'ouverture / titre"),
        ("triptyque_strict", "Triptyque Bourguet (aeree+fem+gros plan)"),
    ]:
        g1 = mv.loc[mv[col] == 1, "prix_reel_2025"]
        g0 = mv.loc[mv[col] == 0, "prix_reel_2025"]
        _, p_mw = stats.mannwhitneyu(g1, g0)
        s1 = ms.loc[ms[col] == 1, "est_vendu"]
        s0 = ms.loc[ms[col] == 0, "est_vendu"]
        _, p_ch = stats.chi2_contingency(pd.crosstab(ms[col], ms["est_vendu"]))[:2]
        print(f"  {lbl:42s} | n1={len(g1):5,d} | med {g0.median():6.0f} -> {g1.median():6.0f} EUR ({(g1.median()/g0.median()-1)*100:+5.1f}%, p={fmt_p(p_mw)}) | vente {s0.mean()*100:4.1f}% -> {s1.mean()*100:4.1f}% (p={fmt_p(p_ch)})")

    # =========================================================================
    # 2. ETAPE 2 (PRIX) : REGRESSION HEDONIQUE COMPLETE FE AUTEUR + CONTROLES
    # =========================================================================
    print("\n" + "=" * 84)
    print("3. ETAPE 2 — REGRESSION HEDONIQUE PRIX REEL 2025 (FE AUTEUR + ANNEE + MAISON + SURFACE)")
    print("=" * 84)
    vis_vars = [
        "planche_1_case", "planche_2_4", "planche_8p",  # ref = 5-7 cases (standard)
        "has_speech_bubbles", "is_color",
        "female_is_prominent", "is_glamour_or_pinup", "has_main_hero_closeup",
        "has_rich_decor", "is_sketch_or_unfinished",
        "is_standalone_gag", "is_opening_plate_or_title",
        "style_realisme_score",
    ]
    base_ctrl = ["log_surf", "surf_miss", "ded_int", "signe_int"]

    reg_p = mv[mv["auteur_valide_bedetheque"] == True].dropna(subset=vis_vars + ["auteur_canonique", "vente_annee", "maison"]).copy()
    vc = reg_p["auteur_canonique"].value_counts()
    reg_p = reg_p[reg_p["auteur_canonique"].isin(vc[vc >= 5].index)].copy()
    reg_p["log_p"] = np.log(reg_p["prix_reel_2025"])

    Xp = pd.concat([
        reg_p[vis_vars + base_ctrl],
        pd.get_dummies(reg_p["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(reg_p["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1)
    mp = within_fe_ols(pd.concat([reg_p[["log_p", "auteur_canonique"]], Xp], axis=1),
                       "log_p", list(Xp.columns), "auteur_canonique", "auteur_canonique")
    print(f"[Modele Prix Principal FE Auteur] N={len(reg_p):,}, auteurs={reg_p['auteur_canonique'].nunique()}, R2_within={mp.rsquared:.4f}")
    p_rows = []
    for c in vis_vars + ["log_surf", "ded_int", "signe_int"]:
        b, se, p = mp.params[c], mp.bse[c], mp.pvalues[c]
        pct = (np.exp(b) - 1) * 100
        lo  = (np.exp(b - 1.96 * se) - 1) * 100
        hi  = (np.exp(b + 1.96 * se) - 1) * 100
        p_rows.append({"var": c, "beta": b, "se": se, "pct": pct, "lo": lo, "hi": hi, "p": p})
        print(f"  {c:28s} : beta={b:+.4f} ({pct:+6.1f}%), SE={se:.4f}, p={fmt_p(p)}")

    # Modele Prix avec log(num_panels) et log1p(num_bubbles) continus
    Xp_cont = pd.concat([
        reg_p[["log_panels", "log_bubbles", "is_color", "female_is_prominent", "is_glamour_or_pinup",
               "has_main_hero_closeup", "has_rich_decor", "is_sketch_or_unfinished", "style_realisme_score"] + base_ctrl],
        pd.get_dummies(reg_p["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(reg_p["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1)
    mp_cont = within_fe_ols(pd.concat([reg_p[["log_p", "auteur_canonique"]], Xp_cont], axis=1),
                            "log_p", list(Xp_cont.columns), "auteur_canonique", "auteur_canonique")
    print("\n  [Variante continue log_panels & log_bubbles]")
    for c in ["log_panels", "log_bubbles"]:
        print(f"    {c:16s} : beta={mp_cont.params[c]:+.4f}, p={fmt_p(mp_cont.pvalues[c])}")

    # Modele Prix avec INTERACTIONS Bourguet (planche_aeree x female_is_prominent / glamour)
    Xp_int = pd.concat([
        reg_p[["planche_aeree", "female_is_prominent", "fem_x_aeree", "is_glamour_or_pinup", "glam_x_aeree",
               "has_main_hero_closeup", "has_speech_bubbles", "is_color", "has_rich_decor",
               "is_sketch_or_unfinished", "style_realisme_score"] + base_ctrl],
        pd.get_dummies(reg_p["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(reg_p["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1)
    mp_int = within_fe_ols(pd.concat([reg_p[["log_p", "auteur_canonique"]], Xp_int], axis=1),
                           "log_p", list(Xp_int.columns), "auteur_canonique", "auteur_canonique")
    print("\n  [Test Interaction Triptyque Bourguet — Prix FE Auteur]")
    for c in ["planche_aeree", "female_is_prominent", "fem_x_aeree", "is_glamour_or_pinup", "glam_x_aeree", "has_main_hero_closeup"]:
        b, p = mp_int.params[c], mp_int.pvalues[c]
        print(f"    {c:24s} : beta={b:+.4f} ({(np.exp(b)-1)*100:+6.1f}%), p={fmt_p(p)}")

    # Modele Prix avec Triptyque strict composite
    Xp_tr = pd.concat([
        reg_p[["triptyque_strict", "planche_aeree", "has_speech_bubbles", "is_color",
               "has_rich_decor", "is_sketch_or_unfinished", "style_realisme_score"] + base_ctrl],
        pd.get_dummies(reg_p["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(reg_p["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1)
    mp_tr = within_fe_ols(pd.concat([reg_p[["log_p", "auteur_canonique"]], Xp_tr], axis=1),
                          "log_p", list(Xp_tr.columns), "auteur_canonique", "auteur_canonique")
    print(f"    triptyque_strict (n={int(reg_p['triptyque_strict'].sum())}) : beta={mp_tr.params['triptyque_strict']:+.4f} ({(np.exp(mp_tr.params['triptyque_strict'])-1)*100:+6.1f}%), p={fmt_p(mp_tr.pvalues['triptyque_strict'])}")

    # =========================================================================
    # 3. ETAPE 1 (LIQUIDITE) : LPM FE AUTEUR + PROBIT CLUSTERISE (LOTS SAINS)
    # =========================================================================
    print("\n" + "=" * 84)
    print("4. ETAPE 1 — LIQUIDITE / PROBABILITE DE VENTE (LOTS SAINS, SE CLUSTERISEES)")
    print("=" * 84)
    reg_s = ms[ms["auteur_valide_bedetheque"] == True].dropna(subset=vis_vars + ["auteur_canonique", "vente_annee", "maison", "est_vendu"]).copy()
    vcs = reg_s["auteur_canonique"].value_counts()
    reg_s = reg_s[reg_s["auteur_canonique"].isin(vcs[vcs >= 5].index)].copy()
    reg_s["sold"] = reg_s["est_vendu"].astype(float)

    # Modele LPM FE Auteur (effets directs en points de pourcentage de proba de vente, comparables a Etape 2)
    Xs = pd.concat([
        reg_s[vis_vars + base_ctrl],
        pd.get_dummies(reg_s["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(reg_s["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1)
    mlpm = within_fe_ols(pd.concat([reg_s[["sold", "auteur_canonique"]], Xs], axis=1),
                         "sold", list(Xs.columns), "auteur_canonique", "auteur_canonique")
    print(f"[Modele Liquidite LPM FE Auteur] N={len(reg_s):,}, auteurs={reg_s['auteur_canonique'].nunique()}, taux moyen={reg_s['sold'].mean()*100:.1f}%")
    s_rows = []
    for c in vis_vars:
        b, se, p = mlpm.params[c], mlpm.bse[c], mlpm.pvalues[c]
        s_rows.append({"var": c, "pp": b * 100, "se_pp": se * 100, "p": p})
        print(f"  {c:28s} : {b*100:+6.2f} pts (SE={se*100:.2f}), p={fmt_p(p)}")

    # Verification Probit (sans FE auteur, avec notoriete BDGest + maison + annee + surface, SE clusterisees)
    reg_pr = ms[ms["auteur_valide_bedetheque"] == True].dropna(subset=vis_vars + ["auteur_nb_albums_collectionnes", "vente_annee", "maison", "est_vendu"]).copy()
    reg_pr["sold"] = reg_pr["est_vendu"].astype(float)
    reg_pr["log_alb"] = np.log1p(reg_pr["auteur_nb_albums_collectionnes"].clip(lower=0))
    Xpr = sm.add_constant(pd.concat([
        reg_pr[vis_vars + base_ctrl + ["log_alb"]],
        pd.get_dummies(reg_pr["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(reg_pr["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1))
    mprobit = sm.Probit(reg_pr["sold"], Xpr).fit(disp=False, cov_type="cluster", cov_kwds={"groups": reg_pr["auteur_canonique"]})
    mfx = mprobit.get_margeff(at="overall")
    mfx_df = mfx.summary_frame()
    print(f"\n[Controle Probit Effets Marginaux Moyens] N={len(reg_pr):,}, auteurs={reg_pr['auteur_canonique'].nunique()}, Pseudo-R2={mprobit.prsquared:.4f}")
    for c in vis_vars:
        if c in mfx_df.index:
            me, pv = mfx_df.loc[c, "dy/dx"] * 100, mfx_df.loc[c, "Pr(>|z|)"]
            print(f"  {c:28s} : AME={me:+6.2f} pts, p={fmt_p(pv)}")

    # =========================================================================
    # 4. TESTS DE ROBUSTESSE (HORS CRAYONNES, HORS TOP 5, + TRANCHE_TOME)
    # =========================================================================
    print("\n" + "=" * 84)
    print("5. TESTS DE ROBUSTESSE (ETAPE 2 PRIX FE AUTEUR)")
    print("=" * 84)
    # R1 : Hors crayonnes (is_sketch_or_unfinished == 0)
    r_nosk = reg_p[reg_p["is_sketch_or_unfinished"] == 0].copy()
    v_nosk = [c for c in vis_vars if c != "is_sketch_or_unfinished"]
    X_ns = pd.concat([r_nosk[v_nosk + base_ctrl], pd.get_dummies(r_nosk["vente_annee"], prefix="yr", drop_first=True, dtype=float), pd.get_dummies(r_nosk["maison"], prefix="m", drop_first=True, dtype=float)], axis=1)
    m_ns = within_fe_ols(pd.concat([r_nosk[["log_p", "auteur_canonique"]], X_ns], axis=1), "log_p", list(X_ns.columns), "auteur_canonique", "auteur_canonique")
    print(f"  [R1 Hors crayonnes] N={len(r_nosk):,}, aut={r_nosk['auteur_canonique'].nunique()}")
    for c in ["planche_1_case", "planche_2_4", "has_speech_bubbles", "is_color", "female_is_prominent", "is_glamour_or_pinup", "has_main_hero_closeup", "has_rich_decor"]:
        print(f"    {c:24s}: {(np.exp(m_ns.params[c])-1)*100:+6.1f}% (p={fmt_p(m_ns.pvalues[c])})")

    # R2 : Hors Top 5 CA auteurs
    top5 = reg_p.groupby("auteur_canonique")["prix_reel_2025"].sum().nlargest(5).index
    r_nt5 = reg_p[~reg_p["auteur_canonique"].isin(top5)].copy()
    X_nt5 = pd.concat([r_nt5[vis_vars + base_ctrl], pd.get_dummies(r_nt5["vente_annee"], prefix="yr", drop_first=True, dtype=float), pd.get_dummies(r_nt5["maison"], prefix="m", drop_first=True, dtype=float)], axis=1)
    m_nt5 = within_fe_ols(pd.concat([r_nt5[["log_p", "auteur_canonique"]], X_nt5], axis=1), "log_p", list(X_nt5.columns), "auteur_canonique", "auteur_canonique")
    print(f"  [R2 Hors Top 5 CA]  N={len(r_nt5):,}, aut={r_nt5['auteur_canonique'].nunique()}")
    for c in ["planche_1_case", "planche_2_4", "has_speech_bubbles", "is_color", "female_is_prominent", "is_glamour_or_pinup", "has_main_hero_closeup", "has_rich_decor", "is_sketch_or_unfinished"]:
        print(f"    {c:24s}: {(np.exp(m_nt5.params[c])-1)*100:+6.1f}% (p={fmt_p(m_nt5.pvalues[c])})")

    # R3 : Sous-echantillon avec numero_tome (controle tranche_tome)
    r_tm = reg_p[reg_p["numero_tome"].notna()].copy()
    vct = r_tm["auteur_canonique"].value_counts()
    r_tm = r_tm[r_tm["auteur_canonique"].isin(vct[vct >= 3].index)].copy()
    X_tm = pd.concat([
        r_tm[vis_vars + base_ctrl],
        pd.get_dummies(r_tm["tranche_tome"], prefix="tm", drop_first=True, dtype=float),
        pd.get_dummies(r_tm["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(r_tm["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1)
    m_tm = within_fe_ols(pd.concat([r_tm[["log_p", "auteur_canonique"]], X_tm], axis=1), "log_p", list(X_tm.columns), "auteur_canonique", "auteur_canonique")
    print(f"  [R3 Avec controle tranche_tome] N={len(r_tm):,}, aut={r_tm['auteur_canonique'].nunique()}")
    for c in ["planche_1_case", "has_speech_bubbles", "is_color", "female_is_prominent", "is_glamour_or_pinup", "has_main_hero_closeup", "has_rich_decor", "is_sketch_or_unfinished"]:
        print(f"    {c:24s}: {(np.exp(m_tm.params[c])-1)*100:+6.1f}% (p={fmt_p(m_tm.pvalues[c])})")

    # Modele realisme par niveau (1-2 vs 3 vs 4, en FE auteur et SANS FE auteur)
    reg_p["real_12"] = (reg_p["style_realisme_score"] <= 2).astype(float)
    reg_p["real_4"]  = (reg_p["style_realisme_score"] >= 4).astype(float)
    Xr_no = sm.add_constant(pd.concat([
        reg_p[["real_12", "real_4", "is_color", "has_rich_decor", "is_sketch_or_unfinished"] + base_ctrl],
        pd.get_dummies(reg_p["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(reg_p["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1))
    mr_no = sm.OLS(reg_p["log_p"], Xr_no).fit(cov_type="cluster", cov_kwds={"groups": reg_p["auteur_canonique"]})
    print("\n  [Style realisme INTER-auteurs (sans FE auteur, ref=Score 3)]")
    for c, nm in [("real_12", "Caricatural (1-2) vs 3"), ("real_4", "Realiste (4) vs 3")]:
        print(f"    {nm:26s}: {(np.exp(mr_no.params[c])-1)*100:+6.1f}% (p={fmt_p(mr_no.pvalues[c])})")

    # =========================================================================
    # 5. FIGURES HD EN GARAMOND : fig09a & fig09b
    # =========================================================================
    # --- FIG 09A : Densite de cases (Prix reel & FE) + Attributs plastiques (Couleur, Bulles, Decor, Crayonne) ---
    fig, axes = plt.subplots(1, 2, figsize=(14.8, 5.8), dpi=160)

    # Panneau A : Effets FE intra-auteur par tranche de cases (vs 5-7 cases) + med brut
    ax1 = axes[0]
    tr_lbls = ["1 case\n(Tableau)", "2–4 cases\n(Aérée)", "5–7 cases\n(Réf. = 0%)", "8+ cases\n(Dense)"]
    tr_keys = ["planche_1_case", "planche_2_4", None, "planche_8p"]
    vals_tr, lo_tr, hi_tr, p_tr = [], [], [], []
    for k in tr_keys:
        if k is None:
            vals_tr.append(0.0); lo_tr.append(0.0); hi_tr.append(0.0); p_tr.append(None)
        else:
            b, se, pv = mp.params[k], mp.bse[k], mp.pvalues[k]
            v = (np.exp(b) - 1) * 100
            vals_tr.append(v)
            lo_tr.append(v - (np.exp(b - 1.96 * se) - 1) * 100)
            hi_tr.append((np.exp(b + 1.96 * se) - 1) * 100 - v)
            p_tr.append(pv)
    x1 = np.arange(len(tr_lbls))
    ax1.axhline(0, color="#444444", ls="--", lw=1.0)
    cols1 = [RED_DARK if v < -3 else (GREEN if v > 3 else BLUE_DARK) for v in vals_tr]
    bars1 = ax1.bar(x1, vals_tr, width=0.52, color=[BLUE_DARK, BLUE_MID, "#BDC3C7", ORANGE], alpha=0.88, edgecolor="#222222", lw=0.7)
    ax1.errorbar(x1, vals_tr, yerr=[lo_tr, hi_tr], fmt="none", ecolor="#111111", elinewidth=1.5, capsize=5, zorder=5)
    for xi, (v, hi_e, lo_e, pv) in enumerate(zip(vals_tr, hi_tr, lo_tr, p_tr)):
        if pv is not None:
            ps = f"p={pv:.1e}" if pv < 0.001 else f"p={pv:.3f}"
            y_txt = (v + hi_e + 1.8) if v >= 0 else (v - lo_e - 2.2)
            va = "bottom" if v >= 0 else "top"
            ax1.text(xi, y_txt, f"{v:+.1f}%\n({ps})", ha="center", va=va, fontsize=9.0, fontweight="bold", color="#111111")
    ax1.set_xticks(x1)
    ax1.set_xticklabels(tr_lbls, fontsize=9.8)
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax1.set_ylabel("Écart de prix réel 2025 vs 5–7 cases (FE auteur)")
    ax1.set_title(f"A. Effet intra-auteur du nombre de cases (N={len(reg_p):,})\nContrôles : auteur, année, maison, surface, dédicace, signature", pad=10)
    y_min1 = min([v - l for v, l in zip(vals_tr, lo_tr)]) - 12
    y_max1 = max([v + h for v, h in zip(vals_tr, hi_tr)]) + 14
    ax1.set_ylim(min(-18, y_min1), max(25, y_max1))

    # Panneau B : Attributs plastiques & narratifs majeurs (FE auteur)
    ax2 = axes[1]
    pl_items = [
        ("is_color", "Couleur\ndirecte"),
        ("has_rich_decor", "Décor\nriche"),
        ("has_speech_bubbles", "Bulles\nde texte"),
        ("is_opening_plate_or_title", "Planche\nd'ouverture"),
        ("is_standalone_gag", "Gag\nautonome"),
        ("is_sketch_or_unfinished", "Crayonné /\nesquisse"),
    ]
    v2, l2, h2, p2, c2 = [], [], [], [], []
    for k, _ in pl_items:
        b, se, pv = mp.params[k], mp.bse[k], mp.pvalues[k]
        v = (np.exp(b) - 1) * 100
        v2.append(v)
        l2.append(v - (np.exp(b - 1.96 * se) - 1) * 100)
        h2.append((np.exp(b + 1.96 * se) - 1) * 100 - v)
        p2.append(pv)
        c2.append(GREEN if (pv < 0.05 and v > 0) else (RED_DARK if (pv < 0.05 and v < 0) else GREY))
    x2 = np.arange(len(pl_items))
    ax2.axhline(0, color="#444444", ls="--", lw=1.0)
    ax2.bar(x2, v2, width=0.56, color=c2, alpha=0.88, edgecolor="#222222", lw=0.7)
    ax2.errorbar(x2, v2, yerr=[l2, h2], fmt="none", ecolor="#111111", elinewidth=1.4, capsize=4.5, zorder=5)
    for xi, (v, he, le, pv) in enumerate(zip(v2, h2, l2, p2)):
        ps = f"p={pv:.1e}" if pv < 0.001 else f"p={pv:.3f}"
        y_txt = (v + he + 1.8) if v >= 0 else (v - le - 2.2)
        va = "bottom" if v >= 0 else "top"
        ax2.text(xi, y_txt, f"{v:+.1f}%\n({ps})", ha="center", va=va, fontsize=8.4, fontweight="bold", color="#111111")
    ax2.set_xticks(x2)
    ax2.set_xticklabels([x[1] for x in pl_items], fontsize=9.2)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax2.set_ylabel("Effet intra-auteur sur le prix réel 2025 (%)")
    ax2.set_title("B. Effets plastiques & narratifs (FE auteur, IC 95 %)\nVert = hausse p < 0,05 | Rouge = baisse p < 0,05 | Gris = ns", pad=10)
    ax2.set_ylim(min(-45, min([v - l for v, l in zip(v2, l2)]) - 14), max(45, max([v + h for v, h in zip(v2, h2)]) + 15))

    fig.tight_layout(pad=2.0)
    out_a = os.path.join(OUT_DIR, "fig09a_vision_cases_bulles_couleur_realisme.png")
    fig.savefig(out_a, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"\nFigure 09A sauvegardee : {out_a}")

    # --- FIG 09B : Forest Plot complet (Prix FE vs Liquidite LPM FE) & Focus Triptyque Bourguet ---
    fig, axes = plt.subplots(1, 2, figsize=(15.0, 6.2), dpi=160)

    # Panneau A : Forest Plot Prix FE (toutes variables visuelles)
    ax1 = axes[0]
    fp_order = [
        ("is_color", "Couleur directe"),
        ("is_glamour_or_pinup", "Glamour / Pin-up"),
        ("female_is_prominent", "Femme au 1er plan"),
        ("has_main_hero_closeup", "Gros plan héros"),
        ("has_rich_decor", "Décor riche"),
        ("is_opening_plate_or_title", "Planche d'ouverture"),
        ("planche_1_case", "1 case (Tableau)"),
        ("planche_2_4", "2–4 cases (Aérée)"),
        ("planche_8p", "8+ cases (Dense)"),
        ("has_speech_bubbles", "Bulles de texte"),
        ("is_standalone_gag", "Gag autonome"),
        ("is_sketch_or_unfinished", "Crayonné / esquisse"),
    ]
    y1 = np.arange(len(fp_order))[::-1]
    ax1.axvline(0, color="#333333", ls="--", lw=1.1)
    max_x1, min_x1 = 15, -15
    for yi, (k, lbl) in zip(y1, fp_order):
        b, se, pv = mp.params[k], mp.bse[k], mp.pvalues[k]
        v = (np.exp(b) - 1) * 100
        lo = (np.exp(b - 1.96 * se) - 1) * 100
        hi = (np.exp(b + 1.96 * se) - 1) * 100
        max_x1 = max(max_x1, hi)
        min_x1 = min(min_x1, lo)
        col = GREEN if (pv < 0.05 and v > 0) else (RED_DARK if (pv < 0.05 and v < 0) else GREY)
        ax1.errorbar(v, yi, xerr=[[v - lo], [hi - v]], fmt="o", color=col, markersize=7.5, elinewidth=1.8, capsize=4)
        ps = f"p={pv:.1e}" if pv < 0.001 else f"p={pv:.3f}"
        ax1.text(hi + 1.5, yi, f"{v:+.1f}% ({ps})", va="center", ha="left", fontsize=8.5, fontweight="bold", color=col)
    ax1.set_yticks(y1)
    ax1.set_yticklabels([x[1] for x in fp_order], fontsize=9.5)
    ax1.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax1.set_xlabel("Effet sur le prix marteau réel 2025 (FE auteur, IC 95 %)")
    ax1.set_title(f"A. Synthèse économétrique — Valorisation (N={len(reg_p):,}, {reg_p['auteur_canonique'].nunique()} aut.)", pad=10)
    ax1.set_xlim(min_x1 - 8, max_x1 + 26)

    # Panneau B : Liquidite (points de pourcentage de probabilite de vente, FE auteur)
    ax2 = axes[1]
    ax2.axvline(0, color="#333333", ls="--", lw=1.1)
    max_x2, min_x2 = 5, -5
    for yi, (k, lbl) in zip(y1, fp_order):
        b, se, pv = mlpm.params[k] * 100, mlpm.bse[k] * 100, mlpm.pvalues[k]
        lo, hi = b - 1.96 * se, b + 1.96 * se
        max_x2 = max(max_x2, hi)
        min_x2 = min(min_x2, lo)
        col = GREEN if (pv < 0.05 and b > 0) else (RED_DARK if (pv < 0.05 and b < 0) else GREY)
        ax2.errorbar(b, yi, xerr=[[b - lo], [hi - b]], fmt="s", color=col, markersize=7.0, elinewidth=1.8, capsize=4)
        ps = f"p={pv:.1e}" if pv < 0.001 else f"p={pv:.3f}"
        ax2.text(hi + 0.6, yi, f"{b:+.1f} pts ({ps})", va="center", ha="left", fontsize=8.5, fontweight="bold", color=col)
    ax2.set_yticks(y1)
    ax2.set_yticklabels(["" for _ in fp_order])
    ax2.set_xlabel("Effet sur la probabilité de vente en points de % (FE auteur, IC 95 %)")
    ax2.set_title(f"B. Synthèse économétrique — Liquidité (N={len(reg_s):,}, lots sains)", pad=10)
    ax2.set_xlim(min_x2 - 3, max_x2 + 12)

    fig.tight_layout(pad=2.0)
    out_b = os.path.join(OUT_DIR, "fig09b_vision_forest_plot_et_bourguet.png")
    fig.savefig(out_b, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"Figure 09B sauvegardee : {out_b}")

    # =========================================================================
    # 6. ANALYSE CROISEE : GLAMOUR x COULEUR & FEMME 1ER PLAN x COULEUR
    # =========================================================================
    print("\n" + "=" * 84)
    print("6. INTERACTIONS CROISEES : GLAMOUR x COULEUR & FEMME 1ER PLAN x COULEUR")
    print("=" * 84)

    vis_no_fgc = [
        "planche_1_case", "planche_2_4", "planche_8p",
        "has_speech_bubbles", "has_main_hero_closeup",
        "has_rich_decor", "is_sketch_or_unfinished",
        "is_standalone_gag", "is_opening_plate_or_title",
        "style_realisme_score",
    ]
    inter_results = {}

    for target, other, title_lbl in [
        ("is_glamour_or_pinup", "female_is_prominent", "GLAMOUR x COULEUR"),
        ("female_is_prominent", "is_glamour_or_pinup", "FEMME 1ER PLAN x COULEUR"),
    ]:
        print(f"\n--- {title_lbl} ---")
        # Descriptifs bruts propres (dropna explicite sur les 2 variables)
        mv_c = mv.dropna(subset=[target, "is_color"]).copy()
        ms_c = ms.dropna(subset=[target, "is_color", "est_vendu"]).copy()
        for d in (mv_c, ms_c):
            d["cell"] = np.where((d[target] == 0) & (d["is_color"] == 0), "0_NB_Non",
                        np.where((d[target] == 1) & (d["is_color"] == 0), "1_NB_Oui",
                        np.where((d[target] == 0) & (d["is_color"] == 1), "2_Col_Non", "3_Col_Oui")))

        cell_order = ["0_NB_Non", "1_NB_Oui", "2_Col_Non", "3_Col_Oui"]
        desc_map = {}
        for cl in cell_order:
            gv = mv_c[mv_c["cell"] == cl]
            gs = ms_c[ms_c["cell"] == cl]
            n_aut = gv.loc[gv["auteur_valide_bedetheque"] == True, "auteur_canonique"].nunique()
            desc_map[cl] = {
                "n_vendus": len(gv), "n_aut": n_aut,
                "med": gv["prix_reel_2025"].median(),
                "q25": gv["prix_reel_2025"].quantile(0.25),
                "q75": gv["prix_reel_2025"].quantile(0.75),
                "n_sains": len(gs), "taux": gs["est_vendu"].mean() * 100,
            }
            print(f"  {cl:10s} | n_vendus={len(gv):5d} (aut={n_aut:3d}) | med={desc_map[cl]['med']:6.0f} EUR (Q25={desc_map[cl]['q25']:5.0f}, Q75={desc_map[cl]['q75']:5.0f}) | n_sains={len(gs):5d}, taux={desc_map[cl]['taux']:5.1f}%")

        grps = [mv_c.loc[mv_c["cell"] == cl, "prix_reel_2025"].values for cl in cell_order]
        H_i, p_kw_i = stats.kruskal(*grps)
        _, p_mw_30 = stats.mannwhitneyu(grps[3], grps[0])
        _, p_mw_31 = stats.mannwhitneyu(grps[3], grps[1])
        _, p_mw_32 = stats.mannwhitneyu(grps[3], grps[2])
        chi2_i, p_chi_i = stats.chi2_contingency(pd.crosstab(ms_c["cell"], ms_c["est_vendu"]))[:2]
        print(f"  Kruskal-Wallis 4 cellules (prix) : H={H_i:.2f}, p={fmt_p(p_kw_i)}")
        print(f"  Mann-Whitney Col+Oui vs NB_Non: p={fmt_p(p_mw_30)} | vs NB_Oui: p={fmt_p(p_mw_31)} | vs Col_Non: p={fmt_p(p_mw_32)}")
        print(f"  Chi2 4 cellules (liquidite)      : chi2={chi2_i:.2f}, p={fmt_p(p_chi_i)}")

        # Etape 2 : Prix FE Auteur (modele 4 cellules avec controle 'other' + modele total sans 'other')
        rp = reg_p.copy()
        rp["c_nb_oui"]  = ((rp[target] == 1) & (rp["is_color"] == 0)).astype(float)
        rp["c_col_non"] = ((rp[target] == 0) & (rp["is_color"] == 1)).astype(float)
        rp["c_col_oui"] = ((rp[target] == 1) & (rp["is_color"] == 1)).astype(float)

        n_cells = {
            "0_NB_Non": int(((rp[target] == 0) & (rp["is_color"] == 0)).sum()),
            "c_nb_oui": int(rp["c_nb_oui"].sum()),
            "c_col_non": int(rp["c_col_non"].sum()),
            "c_col_oui": int(rp["c_col_oui"].sum()),
        }
        aut_cells = {
            "c_nb_oui": int(rp.loc[rp["c_nb_oui"] == 1, "auteur_canonique"].nunique()),
            "c_col_non": int(rp.loc[rp["c_col_non"] == 1, "auteur_canonique"].nunique()),
            "c_col_oui": int(rp.loc[rp["c_col_oui"] == 1, "auteur_canonique"].nunique()),
        }

        Xp_c = pd.concat([
            rp[["c_nb_oui", "c_col_non", "c_col_oui", other] + vis_no_fgc + base_ctrl],
            pd.get_dummies(rp["vente_annee"], prefix="yr", drop_first=True, dtype=float),
            pd.get_dummies(rp["maison"], prefix="m", drop_first=True, dtype=float),
        ], axis=1)
        mp_c = within_fe_ols(pd.concat([rp[["log_p", "auteur_canonique"]], Xp_c], axis=1),
                             "log_p", list(Xp_c.columns), "auteur_canonique", "auteur_canonique")

        w_vs_nb  = mp_c.t_test("c_col_oui - c_nb_oui = 0")
        w_vs_col = mp_c.t_test("c_col_oui - c_col_non = 0")
        w_syn    = mp_c.t_test("c_col_oui - c_nb_oui - c_col_non = 0")

        print(f"  [FE Prix 4 cellules (avec controle {other}), N={len(rp):,}, aut={rp['auteur_canonique'].nunique()}]")
        for k in ["c_nb_oui", "c_col_non", "c_col_oui"]:
            b, se, pv = mp_c.params[k], mp_c.bse[k], mp_c.pvalues[k]
            print(f"    {k:10s} (n={n_cells[k]:4d}, aut={aut_cells[k]:3d}) : beta={b:+.4f} ({(np.exp(b)-1)*100:+6.1f}%, IC95 [{(np.exp(b-1.96*se)-1)*100:+.1f}%; {(np.exp(b+1.96*se)-1)*100:+.1f}%]), p={fmt_p(pv)}")
        print(f"    Wald Col+Oui vs NB+Oui   : {(np.exp(float(w_vs_nb.effect.item()))-1)*100:+.1f}%, p={fmt_p(float(w_vs_nb.pvalue))}")
        print(f"    Wald Col+Oui vs Col seul : {(np.exp(float(w_vs_col.effect.item()))-1)*100:+.1f}%, p={fmt_p(float(w_vs_col.pvalue))}")
        print(f"    Wald Synergie pure       : {(np.exp(float(w_syn.effect.item()))-1)*100:+.1f}% (dbeta={float(w_syn.effect.item()):+.4f}), p={fmt_p(float(w_syn.pvalue))}")

        # Effet TOTAL sans controler 'other' (car 99.4% des planches glamour sont aussi female_is_prominent)
        Xp_tot = pd.concat([
            rp[["c_nb_oui", "c_col_non", "c_col_oui"] + vis_no_fgc + base_ctrl],
            pd.get_dummies(rp["vente_annee"], prefix="yr", drop_first=True, dtype=float),
            pd.get_dummies(rp["maison"], prefix="m", drop_first=True, dtype=float),
        ], axis=1)
        mp_tot = within_fe_ols(pd.concat([rp[["log_p", "auteur_canonique"]], Xp_tot], axis=1),
                               "log_p", list(Xp_tot.columns), "auteur_canonique", "auteur_canonique")
        w_syn_tot = mp_tot.t_test("c_col_oui - c_nb_oui - c_col_non = 0")
        print(f"  [FE Prix EFFET TOTAL (sans separer {other})]")
        for k in ["c_nb_oui", "c_col_non", "c_col_oui"]:
            b, pv = mp_tot.params[k], mp_tot.pvalues[k]
            print(f"    {k:10s} : {(np.exp(b)-1)*100:+6.1f}%, p={fmt_p(pv)}")
        print(f"    Wald Synergie (total)    : {(np.exp(float(w_syn_tot.effect.item()))-1)*100:+.1f}%, p={fmt_p(float(w_syn_tot.pvalue))}")

        # Robustesse R1 (hors crayonnes) & R2 (hors Top 5) & R3 (hors Gibrat pour Glamour)
        r1 = rp[rp["is_sketch_or_unfinished"] == 0].copy()
        v1 = [c for c in vis_no_fgc if c != "is_sketch_or_unfinished"]
        X1 = pd.concat([r1[["c_nb_oui", "c_col_non", "c_col_oui", other] + v1 + base_ctrl],
                        pd.get_dummies(r1["vente_annee"], prefix="yr", drop_first=True, dtype=float),
                        pd.get_dummies(r1["maison"], prefix="m", drop_first=True, dtype=float)], axis=1)
        m1 = within_fe_ols(pd.concat([r1[["log_p", "auteur_canonique"]], X1], axis=1), "log_p", list(X1.columns), "auteur_canonique", "auteur_canonique")
        r2 = rp[~rp["auteur_canonique"].isin(top5)].copy()
        X2 = pd.concat([r2[["c_nb_oui", "c_col_non", "c_col_oui", other] + vis_no_fgc + base_ctrl],
                        pd.get_dummies(r2["vente_annee"], prefix="yr", drop_first=True, dtype=float),
                        pd.get_dummies(r2["maison"], prefix="m", drop_first=True, dtype=float)], axis=1)
        m2 = within_fe_ols(pd.concat([r2[["log_p", "auteur_canonique"]], X2], axis=1), "log_p", list(X2.columns), "auteur_canonique", "auteur_canonique")
        print(f"  [Robustesse Col+Oui] R1 Hors crayonnes: {(np.exp(m1.params['c_col_oui'])-1)*100:+.1f}% (p={fmt_p(m1.pvalues['c_col_oui'])}) | R2 Hors Top 5: {(np.exp(m2.params['c_col_oui'])-1)*100:+.1f}% (p={fmt_p(m2.pvalues['c_col_oui'])})")

        # Etape 1 : Liquidite LPM FE
        rs = reg_s.copy()
        rs["c_nb_oui"]  = ((rs[target] == 1) & (rs["is_color"] == 0)).astype(float)
        rs["c_col_non"] = ((rs[target] == 0) & (rs["is_color"] == 1)).astype(float)
        rs["c_col_oui"] = ((rs[target] == 1) & (rs["is_color"] == 1)).astype(float)
        Xs_c = pd.concat([
            rs[["c_nb_oui", "c_col_non", "c_col_oui", other] + vis_no_fgc + base_ctrl],
            pd.get_dummies(rs["vente_annee"], prefix="yr", drop_first=True, dtype=float),
            pd.get_dummies(rs["maison"], prefix="m", drop_first=True, dtype=float),
        ], axis=1)
        ml_c = within_fe_ols(pd.concat([rs[["sold", "auteur_canonique"]], Xs_c], axis=1),
                             "sold", list(Xs_c.columns), "auteur_canonique", "auteur_canonique")
        ws_syn = ml_c.t_test("c_col_oui - c_nb_oui - c_col_non = 0")
        print(f"  [FE Liquidite LPM N={len(rs):,}, n_col_oui={int(rs['c_col_oui'].sum())}]")
        for k in ["c_nb_oui", "c_col_non", "c_col_oui"]:
            print(f"    {k:10s} : {ml_c.params[k]*100:+6.2f} pts (p={fmt_p(ml_c.pvalues[k])})")
        print(f"    Wald Synergie Liquidite  : {float(ws_syn.effect.item())*100:+.2f} pts (p={fmt_p(float(ws_syn.pvalue))})")

        inter_results[target] = {
            "mp_c": mp_c, "mp_tot": mp_tot, "ml_c": ml_c,
            "n_cells": n_cells, "aut_cells": aut_cells,
            "w_syn": w_syn, "w_vs_nb": w_vs_nb, "w_vs_col": w_vs_col,
            "desc": desc_map,
        }

    # --- FIG 09C : Interaction Glamour x Couleur & Femme 1er plan x Couleur (Garamond HD) ---
    fig, axes = plt.subplots(1, 2, figsize=(15.0, 6.2), dpi=160)

    n_reg_fmt = f"{len(reg_p):,}".replace(",", " ")
    panels_cfg = [
        (
            axes[0], "is_glamour_or_pinup",
            f"A. Interaction Glamour / Pin-up × Couleur directe\n(FE auteur, N = {n_reg_fmt}, contrôle Femme 1er plan inclus)",
            ["N&B sans\nglamour\n(Réf.)", "N&B +\nGlamour", "Couleur\nsans glamour", "Couleur +\nGlamour"],
            RED_DARK,
        ),
        (
            axes[1], "female_is_prominent",
            f"B. Interaction Femme au 1er plan × Couleur directe\n(FE auteur, N = {n_reg_fmt}, contrôle Glamour inclus)",
            ["N&B sans\nfemme\n(Réf.)", "N&B +\nFemme 1er plan", "Couleur\nsans femme", "Couleur +\nFemme 1er plan"],
            BLUE_DARK,
        ),
    ]

    for ax, tgt, title_p, xlabels, col_hi in panels_cfg:
        res = inter_results[tgt]
        mp_c = res["mp_c"]
        n_cells = res["n_cells"]
        w_syn = res["w_syn"]

        keys = [None, "c_nb_oui", "c_col_non", "c_col_oui"]
        vals, lo_e, hi_e, pvs, ns = [], [], [], [], []
        for k in keys:
            if k is None:
                vals.append(0.0); lo_e.append(0.0); hi_e.append(0.0); pvs.append(None); ns.append(n_cells["0_NB_Non"])
            else:
                b, se, pv = mp_c.params[k], mp_c.bse[k], mp_c.pvalues[k]
                v = (np.exp(b) - 1) * 100
                vals.append(v)
                lo_e.append(v - (np.exp(b - 1.96 * se) - 1) * 100)
                hi_e.append((np.exp(b + 1.96 * se) - 1) * 100 - v)
                pvs.append(pv)
                ns.append(n_cells[k])

        x = np.arange(4)
        ax.axhline(0, color="#444444", ls="--", lw=1.0)
        bar_colors = ["#BDC3C7", BLUE_MID, ORANGE, col_hi]
        ax.bar(x, vals, width=0.54, color=bar_colors, alpha=0.90, edgecolor="#222222", lw=0.8, zorder=3)
        ax.errorbar(x, vals, yerr=[lo_e, hi_e], fmt="none", ecolor="#111111", elinewidth=1.5, capsize=5, zorder=5)

        # Reference additive line for bar 3 (beta_nb_oui + beta_col_non)
        add_b = mp_c.params["c_nb_oui"] + mp_c.params["c_col_non"]
        add_pct = (np.exp(add_b) - 1) * 100
        ax.plot([2.68, 3.32], [add_pct, add_pct], color="#111111", ls=":", lw=1.8, zorder=6)
        ax.text(2.63, add_pct, f"Somme additive\nattendue ({add_pct:+.1f}%)", ha="right", va="center",
                fontsize=8.4, style="italic", color="#333333")

        for xi, (v, he, le, pv, ni) in enumerate(zip(vals, hi_e, lo_e, pvs, ns)):
            if pv is None:
                ax.text(xi, 2.2, f"0,0 %\n(n={ni:,})".replace(",", " "), ha="center", va="bottom",
                        fontsize=8.6, color="#555555", fontweight="bold")
            else:
                ps = f"p={pv:.1e}" if pv < 0.001 else f"p={pv:.4f}"
                y_txt = v + he + 2.2
                ax.text(xi, y_txt, f"{v:+.1f} %\n({ps})\n[n={ni:,}]".replace(",", " "),
                        ha="center", va="bottom", fontsize=8.6, fontweight="bold",
                        color=col_hi if xi == 3 else "#111111")

        ax.set_xticks(x)
        ax.set_xticklabels(xlabels, fontsize=9.6)
        ax.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
        ax.set_ylabel("Écart de prix marteau réel 2025 vs Référence (FE auteur, IC 95 %)")
        ax.set_title(title_p, pad=11)
        ax.set_ylim(-14, max([v + h for v, h in zip(vals, hi_e)]) + 20)

    fig.tight_layout(pad=2.2)
    out_c = os.path.join(OUT_DIR, "fig09c_vision_interaction_glamour_femme_couleur.png")
    fig.savefig(out_c, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"\nFigure 09C sauvegardee : {out_c}")

    # =========================================================================
    # 7. AUDIT HUMAIN EN AVEUGLE (N=50 TOTAL / N=36 PROPRES) + FIG 09D
    # =========================================================================
    gold_csv = os.path.join(ROOT, "validation_humaine_gold_standard.csv")
    if os.path.exists(gold_csv):
        from sklearn.metrics import cohen_kappa_score, f1_score, accuracy_score
        dh = pd.read_csv(gold_csv, dtype={"lot_uid": str})
        ev_all = dh[dh["h_num_panels"].notna()].merge(dv, on="lot_uid", how="inner", suffixes=("_h", "_ai"))
        ev_all["is_cb_excl"] = (
            ev_all["url_image_ai"].astype(str).str.contains(r"\|")
            | (ev_all["status"] != "ok")
            | ev_all["num_panels"].isna()
        )
        ev_ok = ev_all[~ev_all["is_cb_excl"]].copy()

        fig, axes = plt.subplots(1, 2, figsize=(14.8, 5.8), dpi=160)

        # Panneau A : Kappa de Cohen & Accord (%) sur les N=36 planches propres (hors bug Coutau-Begarie)
        ax1 = axes[0]
        audit_specs = [
            ("h_female_prominent", "female_is_prominent", "Femme au 1er plan"),
            ("h_is_color", "is_color", "Couleur directe"),
            ("h_has_bubbles", "has_speech_bubbles", "Bulles de texte"),
            ("h_glamour", "is_glamour_or_pinup", "Glamour / Pin-up"),
            ("h_rich_decor", "has_rich_decor", "Décor riche (seuil large)"),
            ("h_is_tableau", "is_planche_tableau", "Planche tableau (artefact 3B écarté)"),
        ]
        labels_a, kappas_a, accs_a, pvals_a, cols_a = [], [], [], [], []
        for ch, ca, lbl in audit_specs:
            s = ev_ok[[ch, ca]].dropna()
            yh = s[ch].astype(int)
            ya = s[ca].map({True: 1, False: 0, 1: 1, 0: 0}).astype(int)
            acc = accuracy_score(yh, ya) * 100
            kap = float(cohen_kappa_score(yh, ya)) if (yh.nunique() > 1 and ya.nunique() > 1) else 0.0
            ct = pd.crosstab(yh, ya).reindex(index=[0, 1], columns=[0, 1], fill_value=0).values
            _, pf = stats.fisher_exact(ct)
            labels_a.append(lbl); kappas_a.append(kap); accs_a.append(acc); pvals_a.append(pf)
            cols_a.append(GREEN if kap >= 0.55 else (BLUE_MID if kap >= 0.40 else (ORANGE if kap >= 0.10 else RED_DARK)))

        y_a = np.arange(len(labels_a))[::-1]
        ax1.axvline(0.40, color="#666666", ls=":", lw=1.0, label="Seuil modéré (κ = 0,40)")
        ax1.axvline(0.60, color=GREEN, ls="--", lw=1.0, label="Seuil substantiel (κ = 0,60)")
        ax1.barh(y_a, kappas_a, height=0.56, color=cols_a, alpha=0.88, edgecolor="#222222", lw=0.7)
        for yi, kap, acc, pf in zip(y_a, kappas_a, accs_a, pvals_a):
            ps = f"p={pf:.1e}" if pf < 0.001 else f"p={pf:.3f}"
            ax1.text(max(kap, 0) + 0.02, yi, f"κ = {kap:.2f} | Accord {acc:.0f}% ({ps})",
                     va="center", ha="left", fontsize=8.8, fontweight="bold", color="#111111")
        ax1.set_yticks(y_a)
        ax1.set_yticklabels(labels_a, fontsize=9.6)
        ax1.set_xlim(-0.04, 1.24)
        ax1.set_xlabel("Kappa de Cohen (accord corrigé du hasard)")
        n_excl = int(ev_all["is_cb_excl"].sum())
        ax1.set_title(f"A. Audit humain en aveugle — Variables binaires (N = {len(ev_ok)} propres)\nAprès exclusion des {n_excl} lots Coutau-Bégarie défaillants", pad=10)
        ax1.legend(loc="lower right", frameon=True, facecolor="white", framealpha=0.9, fontsize=8.6)

        # Panneau B : Nombre de cases Humain vs IA (planches propres, + lots Coutau-Begarie si numeriques)
        ax2 = axes[1]
        s_ok = ev_ok[["h_num_panels", "num_panels"]].copy()
        s_ok["h_num_panels"] = pd.to_numeric(s_ok["h_num_panels"], errors="coerce")
        s_ok["num_panels"] = pd.to_numeric(s_ok["num_panels"], errors="coerce")
        s_ok = s_ok.dropna()
        xh_ok = s_ok["h_num_panels"].astype(float)
        xa_ok = s_ok["num_panels"].astype(float)
        rs_ok, ps_ok = stats.spearmanr(xh_ok, xa_ok)
        ev_cb = ev_all[ev_all["is_cb_excl"]].copy()
        xh_cb = pd.to_numeric(ev_cb["h_num_panels"], errors="coerce")
        xa_cb = pd.to_numeric(ev_cb["num_panels"], errors="coerce")
        cb_valid = xh_cb.notna() & xa_cb.notna()

        lim_max = float(max(xh_ok.max(), xa_ok.max(), xh_cb.max() if len(xh_cb) else 0)) + 1.5
        ax2.plot([0, lim_max], [0, lim_max], color="#555555", ls="--", lw=1.1, label="Accord parfait (y = x)")
        # Legere gigue pour lisibilite
        rng = np.random.default_rng(42)
        ax2.scatter(xh_ok + rng.uniform(-0.14, 0.14, len(xh_ok)),
                    xa_ok + rng.uniform(-0.14, 0.14, len(xa_ok)),
                    s=58, color=BLUE_DARK, alpha=0.85, edgecolor="white", lw=0.6,
                    label=f"5 maisons propres (n={len(s_ok)}, ρ={rs_ok:.3f}, p={ps_ok:.1e})", zorder=4)
        if cb_valid.any():
            ax2.scatter(xh_cb[cb_valid] + rng.uniform(-0.14, 0.14, int(cb_valid.sum())),
                        xa_cb[cb_valid] + rng.uniform(-0.08, 0.08, int(cb_valid.sum())),
                        s=64, marker="X", color=RED_DARK, alpha=0.90, edgecolor="white", lw=0.5,
                        label=f"Coutau-Bégarie URL '|' (n={int(cb_valid.sum())}, lots exclus)", zorder=5)
        ax2.set_xlabel("Nombre de cases compté par l'humain (mode aveugle)")
        ax2.set_ylabel("Nombre de cases prédit par l'IA (Qwen2.5-VL-3B)")
        ax2.set_xlim(0, lim_max)
        ax2.set_ylim(0, lim_max)
        ax2.set_title(f"B. Comptage de cases Humain vs IA (N = {len(s_ok)} propres)\nCorrélation de Spearman : ρ = {rs_ok:+.3f} (p = {ps_ok:.1e})", pad=10)
        ax2.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.92, fontsize=8.5)

        fig.tight_layout(pad=2.0)
        out_d = os.path.join(OUT_DIR, "fig09d_audit_humain_vs_ia.png")
        fig.savefig(out_d, dpi=160, bbox_inches="tight")
        plt.close(fig)
        print(f"Figure 09D sauvegardee : {out_d}")


if __name__ == "__main__":
    main()
