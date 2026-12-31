"""
=============================================================================
ANALYSE 10 : MONOGRAPHIE ECONOMETRIQUE DE THORGAL (ROSINSKI vs REPRENEURS)
Supports, Evolution 2000-2026 & Effet Controle de la Maturite Artistique
(Master v2, euros constants 2025, police GARAMOND, p-values systematiques)
=============================================================================
Objectifs :
  1. Filtrage chirurgical du corpus Thorgal (311 lots : 283 serie mere + 28 spin-offs)
     avec reclassement documente de 9 lots originaux de Rosinski (peintures,
     couvertures et 2 planches couleur directe T.31 'Le Bouclier de Thor') mal
     classes dans le scraping brut en album/estampe/objet_3d/autre.
  2. Hierarchie des 6 segments d'objets Thorgal (Peintures/Couvertures Rosinski,
     Planches originales Rosinski, Dessins/Dedicaces, Albums serie mere,
     Estampes/Para-BD, Spin-offs 'Les Mondes de Thorgal').
  3. Evolution temporelle 2000-2026 (prix reel 2025 & taux de vente) par support.
  4. Effet de la periode de maturite artistique de Rosinski (Genese T.1-3,
     Age d'or T.4-12, Apogee tardive T.13-16, Encre tardive T.17-28,
     Couleur directe T.29-36) et test de l'evolution temporelle CONTROLEE
     par la maturite (M1 brut vs M2 + maturite vs M3 + surface + prestige).
  5. Generation de 2 figures HD en police GARAMOND :
     - rapports_analyses/fig10a_thorgal_types_et_evolution.png
     - rapports_analyses/fig10b_thorgal_maturite_et_evolution_controlee.png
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

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT_DIR = os.path.join(ROOT, "figures", "analyses")
MASTER_PQ = os.path.join(ROOT, "data", "03_processed", "bd_master_standardise.parquet")

# Charte permanente GARAMOND
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Garamond", "Georgia", "DejaVu Serif", "DejaVu Sans"],
    "font.sans-serif": ["Garamond", "DejaVu Sans"],
    "mathtext.fontset": "stix",
    "axes.unicode_minus": False,
    "font.size": 11.0,
    "axes.titlesize": 12.8,
    "axes.titleweight": "bold",
    "axes.labelsize": 11.0,
    "xtick.labelsize": 9.8,
    "ytick.labelsize": 9.8,
    "legend.fontsize": 9.2,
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
PURPLE    = "#6C3483"
GREY      = "#7F8C8D"


def fmt_p(p):
    if pd.isna(p):
        return "NaN"
    return f"{p:.2e}" if p < 1e-4 else f"{p:.4f}"


def main():
    df = pd.read_parquet(MASTER_PQ)
    df["lot_uid"] = df["lot_uid"].astype(str)

    t_lo = df["titre_brut"].fillna("").str.lower()
    d_lo = df["description_propre"].fillna("").str.lower()

    # 1. Filtrage chirurgical du corpus Thorgal (exclusion stricte des autres series Rosinski/Vance)
    other_series = (
        r"chninkel|landes perdues|skarbek|\bhans\b|\byans\b|\bwestern\b|"
        r"ramiro|attila|natacha|vae victis|alix|barbe.rouge|blueberry|blake|"
        r"tintin|spirou|gaston|asterix|lucky luke|largo winch|xiii\b"
    )
    m_title_th = t_lo.str.contains(r"\bthorgal\b|kriss de valnor|jeunesse de thorgal|mondes de thorgal", regex=True)
    m_desc_th  = d_lo.str.contains(r"\bthorgal\b", regex=True) & (~t_lo.str.contains(other_series, regex=True))
    m_bio_only = (~m_title_th) & d_lo.str.contains(
        r"dessinateur de thorgal|créateur de thorgal|auteur de thorgal|série thorgal.*mais|après thorgal",
        regex=True
    )
    th = df[(m_title_th | m_desc_th) & (~m_bio_only)].copy()

    th_all_lo = (th["titre_brut"].fillna("") + " " + th["description_propre"].fillna("") + " " + th["auteur_brut"].fillna("")).str.lower()
    spinoff_pat = r"mondes de thorgal|kriss de valnor|jeunesse de thorgal|de vita|surzhenko|vignaux|robin recht|giulio de vita|roman surzhenko|fred vignaux"
    is_t28_rosinski = (
        th_all_lo.str.contains("rosinski", regex=False)
        & th_all_lo.str.contains("kriss de valnor", regex=False)
        & (~th_all_lo.str.contains(r"mondes de thorgal|de vita|surzhenko|vignaux", regex=True))
    )
    th["is_spinoff"] = th_all_lo.str.contains(spinoff_pat, regex=True) & (~is_t28_rosinski)

    # 2. Reclassement chirurgical des 9 lots originaux Rosinski mal classes dans le scraping brut
    th["support_clean"] = th["nature_lot"].astype(str)
    reclass_peintures = {
        "artcurial_1875_953d975a-f699-4ca8-8a36-7e292ddf5478",  # Huile sur toile DVD Thorgal & Kriss (44 824 EUR)
        "artcurial_1394_4874e0a9-aaf4-4b46-a610-4491566d02bf",  # Gouache sur carton Au-dela des ombres (39 046 EUR)
        "coutaubegarie_79821_7276208",                          # Acrylique sur toile Entre les faux dieux (37 844 EUR)
        "artcurial_1329_cce0332a-37cd-44b5-a2ea-6e77545c19b5",  # Huile couverture T.2 L'Ile des Mers Gelees (37 458 EUR)
        "christies_14156_6086801",                              # Huile sur toile Village merovingien 2009 (21 557 EUR)
        "artcurial_1329_894b2787-c1bd-443d-b60d-8f9a6529432b",  # Gouache projet couv T.8 Alinoe (4 682 EUR)
    }
    reclass_planches_t31 = {
        "artcurial_2307_af836f38-485c-4262-a7bc-799c6fa64b1d",  # Planche 46 gouache couleur directe T.31 (15 854 EUR)
        "millon_3820_585690",                                   # Planche 14 acrylique couleur directe T.31 (4 000 EUR)
    }
    reclass_dedicaces = {
        "tessier_6086_1275936",                                 # Album T.6 EO + grand dessin pleine page dedicace (1 857 EUR)
        "tessier_162979_29008153",                              # Dedicace Kriss de Valnor dans T.9 (1 664 EUR)
    }
    th.loc[th["lot_uid"].isin(reclass_peintures), "support_clean"] = "couverture_ou_peinture_orig"
    th.loc[th["lot_uid"].isin(reclass_planches_t31), "support_clean"] = "planche_originale"
    th.loc[th["lot_uid"].isin(reclass_planches_t31), "numero_tome"] = 31.0
    th.loc[th["lot_uid"].isin(reclass_dedicaces), "support_clean"] = "dessin_ou_dedicace_orig"
    th.loc[th["lot_uid"] == "vermot_21721_4453338", "support_clean"] = "dessin_ou_dedicace_orig"  # Grande illustration hommage 100x80cm

    # Construction des 6 segments propres
    def map_segment(row):
        if row["is_spinoff"]:
            return "6. Spin-offs / Repreneurs"
        sc = row["support_clean"]
        if sc in ("couverture_originale", "couverture_ou_peinture_orig"):
            return "1. Couvertures & Peintures (Rosinski)"
        if sc == "planche_originale":
            return "2. Planches originales (Rosinski)"
        if sc in ("dessin_illustration", "dedicace", "dessin_ou_dedicace_orig"):
            return "3. Dessins & Dédicaces (Rosinski)"
        if sc in ("album", "lot_groupe", "periodique_ou_revue"):
            return "4. Albums BD (Série mère)"
        return "5. Estampes, Para-BD & Divers"

    th["segment"] = th.apply(map_segment, axis=1)
    th["periode_vente"] = pd.cut(th["vente_annee"], bins=[1999, 2011, 2016, 2021, 2026],
                                 labels=["2000–2011", "2012–2016", "2017–2021", "2022–2026"])

    th_v = th[(th["prix_reel_2025"].notna()) & (th["prix_reel_2025"] > 0)].copy()
    th_s = th[th["eligible_hurdle_stage1"] == True].copy()

    print("=" * 88)
    print(f"MONOGRAPHIE THORGAL : N = {len(th)} lots ({len(th_v)} vendus, CA reel 2025 = {th_v['prix_reel_2025'].sum():,.0f} EUR)")
    print("=" * 88)

    print("\n=== 1. HIERARCHIE DES 6 SEGMENTS D'OBJETS THORGAL (EUROS CONSTANTS 2025) ===")
    seg_order = [
        "1. Couvertures & Peintures (Rosinski)",
        "2. Planches originales (Rosinski)",
        "3. Dessins & Dédicaces (Rosinski)",
        "4. Albums BD (Série mère)",
        "5. Estampes, Para-BD & Divers",
        "6. Spin-offs / Repreneurs",
    ]
    tab_seg = pd.DataFrame({
        "n_tot": th.groupby("segment").size(),
        "n_vendus": th_v.groupby("segment").size(),
        "ca_2025": th_v.groupby("segment")["prix_reel_2025"].sum(),
        "part_ca_%": th_v.groupby("segment")["prix_reel_2025"].sum() / th_v["prix_reel_2025"].sum() * 100,
        "med_2025": th_v.groupby("segment")["prix_reel_2025"].median(),
        "q25_2025": th_v.groupby("segment")["prix_reel_2025"].quantile(0.25),
        "q75_2025": th_v.groupby("segment")["prix_reel_2025"].quantile(0.75),
        "max_2025": th_v.groupby("segment")["prix_reel_2025"].max(),
        "n_sains": th_s.groupby("segment").size(),
        "taux_vente_%": th_s.groupby("segment")["est_vendu"].mean() * 100,
    }).reindex(seg_order).round(1)
    print(tab_seg.to_string())

    grps_seg = [th_v.loc[th_v["segment"] == k, "prix_reel_2025"].values for k in seg_order]
    H_seg, p_kw_seg = stats.kruskal(*grps_seg)
    chi_seg, p_chi_seg = stats.chi2_contingency(pd.crosstab(th_s["segment"], th_s["est_vendu"]))[:2]
    # Test Rosinski planches vs Spin-offs planches
    pl_ros_p = th_v.loc[(~th_v["is_spinoff"]) & (th_v["support_clean"] == "planche_originale"), "prix_reel_2025"]
    pl_spi_p = th_v.loc[(th_v["is_spinoff"]) & (th_v["nature_lot"] == "planche_originale"), "prix_reel_2025"]
    _, p_mw_spin = stats.mannwhitneyu(pl_ros_p, pl_spi_p)
    print(f"  Kruskal-Wallis 6 segments (prix)       : H={H_seg:.2f}, p={fmt_p(p_kw_seg)}")
    print(f"  Chi2 6 segments (taux de vente)        : chi2={chi_seg:.2f}, p={fmt_p(p_chi_seg)}")
    print(f"  Mann-Whitney Planches Rosinski ({pl_ros_p.median():.0f} EUR, n={len(pl_ros_p)}) vs Spin-offs ({pl_spi_p.median():.0f} EUR, n={len(pl_spi_p)}) : decote {(pl_spi_p.median()/pl_ros_p.median()-1)*100:.1f}%, p={fmt_p(p_mw_spin)}")

    # 3. Evolution temporelle par support (Planches Rosinski, Peintures/Couvertures, Dessins, Albums propres)
    print("\n=== 2. EVOLUTION TEMPORELLE 2000-2026 PAR SUPPORT (EUROS CONSTANTS 2025) ===")
    evol_stats = {}
    for seg_k in seg_order[:5]:
        sv = th_v[th_v["segment"] == seg_k]
        ss = th_s[th_s["segment"] == seg_k]
        tp = pd.DataFrame({
            "n_vendus": sv.groupby("periode_vente", observed=False).size(),
            "med_2025": sv.groupby("periode_vente", observed=False)["prix_reel_2025"].median(),
            "q25_2025": sv.groupby("periode_vente", observed=False)["prix_reel_2025"].quantile(0.25),
            "q75_2025": sv.groupby("periode_vente", observed=False)["prix_reel_2025"].quantile(0.75),
            "ca_2025": sv.groupby("periode_vente", observed=False)["prix_reel_2025"].sum(),
            "n_sains": ss.groupby("periode_vente", observed=False).size(),
            "taux_vente_%": ss.groupby("periode_vente", observed=False)["est_vendu"].mean() * 100,
        }).round(1)
        grps = [sv.loc[sv["periode_vente"] == k, "prix_reel_2025"].values for k in tp.index if len(sv.loc[sv["periode_vente"] == k]) >= 2]
        H_t, p_kw_t = stats.kruskal(*grps) if len(grps) >= 2 else (np.nan, np.nan)
        rho_t, p_rho_t = stats.spearmanr(sv["vente_annee"], sv["prix_reel_2025"]) if len(sv) >= 5 else (np.nan, np.nan)
        # Test Chi2 liquidite 2000-2021 vs 2022-2026
        ct_l = pd.crosstab(ss["vente_annee"] >= 2022, ss["est_vendu"])
        p_fis_l = stats.fisher_exact(ct_l)[1] if ct_l.shape == (2, 2) else np.nan
        evol_stats[seg_k] = {"table": tp, "p_kw": p_kw_t, "rho": rho_t, "p_rho": p_rho_t, "p_liq": p_fis_l}
        print(f"\n--- {seg_k} (n_vendus={len(sv)}) ---")
        print(tp.to_string())
        print(f"  KW periodes p={fmt_p(p_kw_t)} | Spearman annee-prix rho={rho_t:+.3f} (p={fmt_p(p_rho_t)}) | Fisher liquidite <=2021 vs >=2022 p={fmt_p(p_fis_l)}")

    # 4. Etude approfondie des PLANCHES ORIGINALES ROSINSKI (N=58 vendues : 56 N&B T.1-24 + 2 couleur directe T.31)
    print("\n" + "=" * 88)
    print("3. MATURITE ARTISTIQUE DE ROSINSKI & EVOLUTION TEMPORELLE CONTROLEE (PLANCHES N=58)")
    print("=" * 88)
    pl_all = th[(~th["is_spinoff"]) & (th["support_clean"] == "planche_originale")].copy()
    pl_all["maturite"] = pd.cut(
        pl_all["numero_tome"],
        bins=[0, 3, 12, 16, 28, 36],
        labels=[
            "1. Genèse\n(T.1–3, 1980–81)",
            "2. Âge d'or\n(T.4–12, 1982–87)",
            "3. Apogée tardive\n(T.13–16, 1988–90)",
            "4. Encre tardive\n(T.17–28, 1991–04)",
            "5. Couleur directe\n(T.29–36, 2006–18)",
        ]
    )
    pl_v = pl_all[(pl_all["prix_reel_2025"].notna()) & (pl_all["prix_reel_2025"] > 0)].copy()
    pl_s = pl_all[pl_all["eligible_hurdle_stage1"] == True].copy()

    tab_mat = pd.DataFrame({
        "n_tot": pl_all.groupby("maturite", observed=False).size(),
        "n_vendus": pl_v.groupby("maturite", observed=False).size(),
        "med_2025": pl_v.groupby("maturite", observed=False)["prix_reel_2025"].median(),
        "q25_2025": pl_v.groupby("maturite", observed=False)["prix_reel_2025"].quantile(0.25),
        "q75_2025": pl_v.groupby("maturite", observed=False)["prix_reel_2025"].quantile(0.75),
        "mean_2025": pl_v.groupby("maturite", observed=False)["prix_reel_2025"].mean(),
        "n_sains": pl_s.groupby("maturite", observed=False).size(),
        "taux_vente_%": pl_s.groupby("maturite", observed=False)["est_vendu"].mean() * 100,
    }).round(1)
    print(tab_mat.to_string())
    grps_m = [pl_v.loc[pl_v["maturite"] == k, "prix_reel_2025"].values for k in tab_mat.index if len(pl_v.loc[pl_v["maturite"] == k]) >= 2]
    H_m, p_kw_m = stats.kruskal(*grps_m)
    # Fisher liquidite Age d'or (T.4-12) vs Apres Age d'or (T.13+)
    ct_ml = pd.crosstab(pl_s["numero_tome"] >= 13, pl_s["est_vendu"])
    _, p_fis_ml = stats.fisher_exact(ct_ml)
    print(f"  Kruskal-Wallis 5 periodes maturite (prix) : H={H_m:.2f}, p={fmt_p(p_kw_m)}")
    print(f"  Fisher taux de vente T.1-12 ({pl_s.loc[pl_s['numero_tome']<=12,'est_vendu'].mean()*100:.1f}%) vs T.13+ ({pl_s.loc[pl_s['numero_tome']>=13,'est_vendu'].mean()*100:.1f}%) : p={fmt_p(p_fis_ml)}")

    # Composition Periode de vente x Maturite (explication de l'illusion d'optique 2022-2026)
    print("\n--- Composition des planches vendues : Periode de vente x Maturite ---")
    ct_comp = pd.crosstab(pl_v["periode_vente"], pl_v["maturite"], margins=True)
    print(ct_comp.to_string())
    # Part de l'Age d'or T.4-12 par periode
    for per in ["2000–2011", "2012–2016", "2017–2021", "2022–2026"]:
        sub = pl_v[pl_v["periode_vente"] == per]
        pct_or = sub["numero_tome"].between(4, 12).mean() * 100
        pct_tard = (sub["numero_tome"] >= 13).mean() * 100
        print(f"  {per} (n={len(sub):2d}) : Age d'or T.4-12 = {pct_or:5.1f}% | Tardif T.13+ = {pct_tard:5.1f}% | med = {sub['prix_reel_2025'].median():7.0f} EUR")

    # Regressions MCO (HC3) : M1 (Periode brute) vs M2 (Periode + Maturite) vs M3 (+ Surface + Maison prestige)
    pl_v["log_p"] = np.log(pl_v["prix_reel_2025"])
    pl_v["log_surf"] = np.log(pl_v["surface_cm2"].clip(lower=10)).fillna(np.log(pl_v["surface_cm2"].median()))
    pl_v["is_prestige"] = pl_v["maison"].isin(["Artcurial", "Christie's", "Daniel Maghen Enchères"]).astype(float)
    pl_v["mat_code"] = pd.cut(pl_v["numero_tome"], bins=[0, 3, 12, 16, 28, 36],
                              labels=["m1_genese", "m2_age_or", "m3_apogee", "m4_tardif", "m5_coul_dir"])
    pl_v["per_code"] = pd.cut(pl_v["vente_annee"], bins=[1999, 2011, 2016, 2021, 2026],
                              labels=["p1_00_11", "p2_12_16", "p3_17_21", "p4_22_26"])

    d_per = pd.get_dummies(pl_v["per_code"], drop_first=True, dtype=float)
    d_mat = pd.get_dummies(pl_v["mat_code"], dtype=float).drop(columns=["m2_age_or"])  # ref = Age d'or T.4-12

    m1 = sm.OLS(pl_v["log_p"], sm.add_constant(d_per)).fit(cov_type="HC3")
    m2 = sm.OLS(pl_v["log_p"], sm.add_constant(pd.concat([d_per, d_mat], axis=1))).fit(cov_type="HC3")
    m3 = sm.OLS(pl_v["log_p"], sm.add_constant(pd.concat([d_per, d_mat, pl_v[["log_surf", "is_prestige"]]], axis=1))).fit(cov_type="HC3")

    for lbl_m, mod in [("M1 (Evolution BRUTE)", m1), ("M2 (CONTROLEE MATURITE ROSINSKI)", m2), ("M3 (+ Surface + Maison prestige)", m3)]:
        print(f"\n[{lbl_m}] N={int(mod.nobs)}, R2={mod.rsquared:.3f}, Adj-R2={mod.rsquared_adj:.3f}")
        for c in mod.params.index:
            if c != "const":
                b, se, pv = mod.params[c], mod.bse[c], mod.pvalues[c]
                print(f"  {c:16s} : beta={b:+.4f} ({(np.exp(b)-1)*100:+6.1f}%, IC95 [{(np.exp(b-1.96*se)-1)*100:+.1f}%; {(np.exp(b+1.96*se)-1)*100:+.1f}%]), p={fmt_p(pv)}")
        w = mod.t_test("p4_22_26 - p3_17_21 = 0")
        print(f"  Wald 2022-2026 vs 2017-2021 : {(np.exp(float(w.effect.item()))-1)*100:+.1f}% (p={fmt_p(float(w.pvalue))})")

    # Modele elargi M4 sur TOUS les originaux Rosinski (N=93 : planches + peintures/couvertures + dessins)
    orig_r = th_v[th_v["segment"].isin(seg_order[:3])].copy()
    orig_r["log_p"] = np.log(orig_r["prix_reel_2025"])
    orig_r["per_code"] = pd.cut(orig_r["vente_annee"], bins=[1999, 2011, 2016, 2021, 2026],
                                labels=["p1_00_11", "p2_12_16", "p3_17_21", "p4_22_26"])
    orig_r["is_peint_couv"] = (orig_r["segment"] == "1. Couvertures & Peintures (Rosinski)").astype(float)
    orig_r["is_dessin"]     = (orig_r["segment"] == "3. Dessins & Dédicaces (Rosinski)").astype(float)
    orig_r["is_prestige"]   = orig_r["maison"].isin(["Artcurial", "Christie's", "Daniel Maghen Enchères"]).astype(float)
    X4 = sm.add_constant(pd.concat([
        pd.get_dummies(orig_r["per_code"], drop_first=True, dtype=float),
        orig_r[["is_peint_couv", "is_dessin", "is_prestige"]],
    ], axis=1))
    m4 = sm.OLS(orig_r["log_p"], X4).fit(cov_type="HC3")
    w4 = m4.t_test("p4_22_26 - p3_17_21 = 0")
    print(f"\n[M4 — TOUS ORIGINAUX ROSINSKI (Planches + Peintures/Couv + Dessins)] N={int(m4.nobs)}, R2={m4.rsquared:.3f}")
    for c in m4.params.index:
        if c != "const":
            b, pv = m4.params[c], m4.pvalues[c]
            print(f"  {c:16s} : {(np.exp(b)-1)*100:+6.1f}% (p={fmt_p(pv)})")
    print(f"  Wald 2022-2026 vs 2017-2021 (M4) : {(np.exp(float(w4.effect.item()))-1)*100:+.1f}% (p={fmt_p(float(w4.pvalue))})")

    # =========================================================================
    # FIGURE 10A (GARAMOND HD) : HIERARCHIE DES SUPPORTS & EVOLUTION 2000-2026
    # =========================================================================
    fig, axes = plt.subplots(1, 2, figsize=(15.0, 6.0), dpi=160)

    # Panneau A : Hierarchie des 6 segments (echelle log prix median + Q25-Q75 + taux de vente)
    ax1 = axes[0]
    short_lbls = [
        "Couvertures &\nPeintures (Rosinski)",
        "Planches originales\n(Rosinski)",
        "Dessins &\nDédicaces (Rosinski)",
        "Spin-offs / Repreneurs\n(Mondes de Thorgal)",
        "Estampes &\nPara-BD",
        "Albums BD\n(Série mère)",
    ]
    seg_plot_order = [
        "1. Couvertures & Peintures (Rosinski)",
        "2. Planches originales (Rosinski)",
        "3. Dessins & Dédicaces (Rosinski)",
        "6. Spin-offs / Repreneurs",
        "5. Estampes, Para-BD & Divers",
        "4. Albums BD (Série mère)",
    ]
    y1 = np.arange(len(seg_plot_order))[::-1]
    cols1 = [PURPLE, BLUE_DARK, BLUE_MID, RED_DARK, ORANGE, GREY]
    for yi, sk, col in zip(y1, seg_plot_order, cols1):
        med = tab_seg.loc[sk, "med_2025"]
        q25 = tab_seg.loc[sk, "q25_2025"]
        q75 = tab_seg.loc[sk, "q75_2025"]
        nv  = int(tab_seg.loc[sk, "n_vendus"])
        tv  = tab_seg.loc[sk, "taux_vente_%"]
        ax1.barh(yi, med, height=0.56, color=col, alpha=0.88, edgecolor="#222222", lw=0.7)
        ax1.errorbar(med, yi, xerr=[[max(0, med - q25)], [max(0, q75 - med)]],
                     fmt="none", ecolor="#111111", elinewidth=1.4, capsize=4, zorder=5)
        ax1.text(q75 * 1.15, yi, f"{med:,.0f} €  [n={nv}, vente {tv:.0f}%]".replace(",", " "),
                 va="center", ha="left", fontsize=8.8, fontweight="bold", color="#111111")
    ax1.set_xscale("log")
    ax1.set_xlim(25, 280000)
    ax1.set_yticks(y1)
    ax1.set_yticklabels(short_lbls, fontsize=9.4)
    ax1.set_xlabel("Prix marteau médian en euros constants 2025 (échelle log, barres = Q25–Q75)")
    ax1.set_title(f"A. Hiérarchie des 6 segments Thorgal (N={len(th_v)} vendus, CA=1,24 M€)\nKW p={fmt_p(p_kw_seg)} | Planches Rosinski vs Spin-offs : -94 % (p={fmt_p(p_mw_spin)})", pad=10)

    # Panneau B : Evolution 2000-2026 Planches Rosinski vs Albums Serie mere (double axe)
    ax2 = axes[1]
    pers = ["2000–2011", "2012–2016", "2017–2021", "2022–2026"]
    x2 = np.arange(len(pers))
    pl_tab = evol_stats["2. Planches originales (Rosinski)"]["table"]
    al_tab = evol_stats["4. Albums BD (Série mère)"]["table"]

    # Indice base 100 en 2000-2011 pour comparer directement la trajectoire reelle des 2 supports
    idx_pl = pl_tab["med_2025"] / pl_tab.loc["2000–2011", "med_2025"] * 100
    idx_al = al_tab["med_2025"] / al_tab.loc["2000–2011", "med_2025"] * 100

    ax2.axhline(100, color="#666666", ls=":", lw=1.0)
    l1 = ax2.plot(x2, idx_pl.values, marker="o", ms=8, lw=2.5, color=BLUE_DARK,
                  label=f"Planches Rosinski (prix médian, KW p={fmt_p(evol_stats['2. Planches originales (Rosinski)']['p_kw'])})")
    l2 = ax2.plot(x2, idx_al.values, marker="s", ms=7.5, lw=2.3, color=RED_DARK,
                  label=f"Albums série mère (prix médian, KW p={fmt_p(evol_stats['4. Albums BD (Série mère)']['p_kw'])})")

    for xi, (vp, mp_e, va, ma_e, tv_a) in enumerate(zip(idx_pl.values, pl_tab["med_2025"].values,
                                                        idx_al.values, al_tab["med_2025"].values,
                                                        al_tab["taux_vente_%"].values)):
        ax2.text(xi, vp + 16, f"{mp_e:,.0f} €\n({vp:.0f})".replace(",", " "), ha="center", va="bottom",
                 fontsize=8.6, fontweight="bold", color=BLUE_DARK)
        ax2.text(xi, va - 18, f"{ma_e:.0f} €\n(vente {tv_a:.0f}%)", ha="center", va="top",
                 fontsize=8.3, fontweight="bold", color=RED_DARK)

    ax2.set_xticks(x2)
    ax2.set_xticklabels(pers, fontsize=9.8)
    ax2.set_ylabel("Indice du prix médian réel 2025 (Base 100 = 2000–2011)")
    ax2.set_ylim(10, max(idx_pl.max() + 70, 440))
    ax2.set_title("B. Divorce temporel 2000–2026 : Planches Rosinski vs Albums\n(Chute de liquidité Albums 2022–2026 : 56 % vs 78 %, Fisher p=" + fmt_p(evol_stats["4. Albums BD (Série mère)"]["p_liq"]) + ")", pad=10)
    ax2.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.92, fontsize=8.4)

    fig.tight_layout(pad=2.1)
    out_a = os.path.join(OUT_DIR, "fig10a_thorgal_types_et_evolution.png")
    fig.savefig(out_a, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"\nFigure 10A sauvegardee : {out_a}")

    # =========================================================================
    # 4. APPROCHE CONTINUE SANS SEUILS ARBITRAIRES + SCAN DE RUPTURE ENDOGENE
    # =========================================================================
    print("\n" + "=" * 88)
    print("4. MODELES CONTINUS SANS SEUILS ARBITRAIRES & SCAN SUP-WALD (PLANCHES N=58)")
    print("=" * 88)
    from patsy import dmatrix

    pl_v["t"] = pl_v["numero_tome"].astype(float)
    pl_v["lt"] = np.log(pl_v["t"])
    pl_v["lt2"] = pl_v["lt"] ** 2
    pl_v["yr_c"] = pl_v["vente_annee"].astype(float) - 2000.0
    pl_v["yr_c2"] = pl_v["yr_c"] ** 2

    # A. Lineaire continu t + periodes
    m_lin = sm.OLS(pl_v["log_p"], sm.add_constant(pd.concat([d_per, pl_v[["t"]]], axis=1))).fit(cov_type="HC3")
    # B. Log-Quadratique continu ln(t) + ln(t)^2 + periodes
    m_lq = sm.OLS(pl_v["log_p"], sm.add_constant(pd.concat([d_per, pl_v[["lt", "lt2"]]], axis=1))).fit(cov_type="HC3")
    t_peak_lq = float(np.exp(-m_lq.params["lt"] / (2 * m_lq.params["lt2"])))
    w_lq = m_lq.t_test("p4_22_26 - p3_17_21 = 0")
    # C. Spline cubique naturelle (df=3) sur ln(t) + periodes
    sp_m = dmatrix("cr(lt, df=3) - 1", data=pl_v, return_type="dataframe")
    sp_m.index = pl_v.index
    m_sp = sm.OLS(pl_v["log_p"], sm.add_constant(pd.concat([d_per, sp_m.iloc[:, :2]], axis=1))).fit(cov_type="HC3")
    w_sp = m_sp.t_test("p4_22_26 - p3_17_21 = 0")
    # D. 100 % continu sur les 2 axes : Annee + Annee^2 ET ln(t) + ln(t)^2 (ZERO tranche nulle part)
    m_2c = sm.OLS(pl_v["log_p"], sm.add_constant(pl_v[["yr_c", "yr_c2", "lt", "lt2"]])).fit(cov_type="HC3")
    yr_peak_2c = 2000.0 - float(m_2c.params["yr_c"] / (2 * m_2c.params["yr_c2"]))
    t_peak_2c = float(np.exp(-m_2c.params["lt"] / (2 * m_2c.params["lt2"])))
    # E. Scan endogene Sup-Wald sur toutes les coupures c = 3..16 (controle periode de vente)
    scan_rows = []
    for c_cut in range(3, 17):
        after_c = (pl_v["t"] > c_cut).astype(float)
        mk = sm.OLS(pl_v["log_p"], sm.add_constant(pd.concat([d_per, after_c.rename("after_c")], axis=1))).fit(cov_type="HC3")
        scan_rows.append({
            "cut": c_cut, "r2": mk.rsquared, "tval": abs(float(mk.tvalues["after_c"])),
            "pct": (np.exp(mk.params["after_c"]) - 1) * 100, "p": float(mk.pvalues["after_c"]),
            "wald_22_17_p": float(mk.t_test("p4_22_26 - p3_17_21 = 0").pvalue),
            "wald_22_17_pct": (np.exp(float(mk.t_test("p4_22_26 - p3_17_21 = 0").effect.item())) - 1) * 100,
        })
    df_scan = pd.DataFrame(scan_rows)
    best_row = df_scan.loc[df_scan["tval"].idxmax()]
    print(f"  [Lin continu t]   R2={m_lin.rsquared:.3f} | {(np.exp(m_lin.params['t'])-1)*100:+.1f}%/tome (p={fmt_p(m_lin.pvalues['t'])})")
    print(f"  [Log-Quad ln(t)]  R2={m_lq.rsquared:.3f}, AIC={m_lq.aic:.1f} | pic endogene = T.{t_peak_lq:.2f} (b_lt2 p={fmt_p(m_lq.pvalues['lt2'])}) | Wald 22-26 vs 17-21: {(np.exp(float(w_lq.effect.item()))-1)*100:+.1f}% (p={fmt_p(float(w_lq.pvalue))})")
    print(f"  [Spline df=3]     R2={m_sp.rsquared:.3f} | Wald 22-26 vs 17-21: {(np.exp(float(w_sp.effect.item()))-1)*100:+.1f}% (p={fmt_p(float(w_sp.pvalue))})")
    print(f"  [100% Continu 2D] R2={m_2c.rsquared:.3f}, AdjR2={m_2c.rsquared_adj:.3f}, AIC={m_2c.aic:.1f} | pic annee={yr_peak_2c:.1f} (yr p={fmt_p(m_2c.pvalues['yr_c'])}, yr2 p={fmt_p(m_2c.pvalues['yr_c2'])}) | pic tome=T.{t_peak_2c:.2f}")
    print(f"  [Scan Sup-Wald]   Coupure optimale endogene = apres Tome {int(best_row['cut'])} (T.1-{int(best_row['cut'])} vs T.{int(best_row['cut'])+1}+) : {best_row['pct']:+.1f}%, |t|={best_row['tval']:.2f}, p={fmt_p(best_row['p'])}, R2={best_row['r2']:.3f} | Wald 22-26 vs 17-21: {best_row['wald_22_17_pct']:+.1f}% (p={fmt_p(best_row['wald_22_17_p'])})")

    # =========================================================================
    # FIGURE 10B (GARAMOND HD) : TRAJECTOIRE TEMPORELLE CONTROLEE (PANNEAU UNIQUE SOBRE)
    # =========================================================================
    fig, ax2 = plt.subplots(1, 1, figsize=(8.8, 5.4), dpi=160)

    yr_grid = np.linspace(2002, 2025, 200)
    yc_g = yr_grid - 2000.0
    lt_ref = np.log(6.0)
    X_yr = pd.DataFrame({"const": 1.0, "yr_c": yc_g, "yr_c2": yc_g ** 2, "lt": lt_ref, "lt2": lt_ref ** 2})
    pr_yr = m_2c.get_prediction(X_yr).summary_frame(alpha=0.05)
    base_2005 = np.exp(m_2c.predict(pd.DataFrame({"const": [1.0], "yr_c": [5.0], "yr_c2": [25.0], "lt": [lt_ref], "lt2": [lt_ref ** 2]})).values[0])
    idx_hat = np.exp(pr_yr["mean"].values) / base_2005 * 100
    idx_lo  = np.exp(pr_yr["mean_ci_lower"].values) / base_2005 * 100
    idx_hi  = np.exp(pr_yr["mean_ci_upper"].values) / base_2005 * 100

    m_yr_brut = sm.OLS(pl_v["log_p"], sm.add_constant(pl_v[["yr_c", "yr_c2"]])).fit(cov_type="HC3")
    base_b = np.exp(m_yr_brut.predict(pd.DataFrame({"const": [1.0], "yr_c": [5.0], "yr_c2": [25.0]})).values[0])
    idx_brut = np.exp(m_yr_brut.predict(pd.DataFrame({"const": 1.0, "yr_c": yc_g, "yr_c2": yc_g ** 2})).values) / base_b * 100

    ax2.axhline(100, color="#666666", ls=":", lw=1.0)
    ax2.plot(yr_grid, idx_brut, color=GREY, ls="--", lw=2.2,
             label=f"Trajectoire brute sans contrôle tome (R²={m_yr_brut.rsquared:.2f})")
    ax2.plot(yr_grid, idx_hat, color=BLUE_DARK, lw=2.7,
             label=f"Trajectoire à numéro de tome constant (R² = {m_2c.rsquared:.2f})")
    ax2.fill_between(yr_grid, idx_lo, idx_hi, color=BLUE_MID, alpha=0.18, label="Intervalle de confiance 95 %")
    ax2.axvline(yr_peak_2c, color=GREEN, ls=":", lw=1.5)
    ax2.text(yr_peak_2c - 0.3, 468, "Sommet ≈ 2020", ha="right", va="top",
             fontsize=8.8, style="italic", color=GREEN)

    ax2.set_xlim(2002, 2025.5)
    ax2.set_ylim(20, 510)
    ax2.set_xlabel("Année de vente")
    ax2.set_ylabel("Indice de prix réel 2025 à tome constant (Base 100 = 2005)")
    ax2.set_title("Évolution réelle du prix des planches Thorgal (2000–2026)\nÀ numéro de tome constant (N = 58)", pad=10)
    ax2.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.92, fontsize=8.4)

    fig.tight_layout(pad=1.6)
    out_b = os.path.join(OUT_DIR, "fig10b_thorgal_maturite_et_evolution_controlee.png")
    fig.savefig(out_b, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"Figure 10B (panneau unique sobre) sauvegardee : {out_b}")


if __name__ == "__main__":
    main()
