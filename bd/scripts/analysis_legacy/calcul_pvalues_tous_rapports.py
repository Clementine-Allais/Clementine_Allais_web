"""
=============================================================================
CALCUL EXHAUSTIF DES P-VALUES POUR LES RAPPORTS 01 A 08 (MASTER v2)
=============================================================================
Fournit chaque test statistique exact (Mann-Whitney, Kruskal-Wallis, Chi2,
Wilcoxon, Spearman, Wald / OLS clusterise) associe aux graphiques et tableaux
des rapports 01 a 08 dans rapports_analyses/.
"""
import os
import re
import numpy as np
import pandas as pd
import statsmodels.api as sm
import statsmodels.formula.api as smf
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARQUET = os.path.join(ROOT, "bd_master_standardise.parquet")
BACKUP_REPRO = os.path.join(ROOT, "bd_master_standardise_backup_avant_audit_repro.parquet")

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
    df = pd.read_parquet(PARQUET)
    print(f"Master v2 charge : {len(df):,} lots.\n")

    # =========================================================================
    # R01 : THORGAL (Kruskal-Wallis prix + Chi2 taux de vente T.1-12 vs T.13+)
    # =========================================================================
    print("=== R01 : P-VALUES COMPLEMENTAIRES THORGAL ===")
    txt_all = (df["auteur_brut"].fillna("") + " " + df["auteur_canonique"].fillna("") + " " + df["titre_brut"].fillna("") + " " + df["description_propre"].fillna("")).str.lower()
    is_th = txt_all.str.contains("thorgal", regex=False) & ((df["auteur_canonique"].fillna("").str.lower().str.contains("rosinski")) | txt_all.str.contains("rosinski", regex=False)) & (~txt_all.str.contains(r"(?:mondes|jeunesse)\s+de\s+thorgal|de\s+vita|surzhenko|vignaux", regex=True))
    pl_th = df[(df["nature_lot"] == "planche_originale") & is_th & df["numero_tome"].notna()].copy()
    pl_th["tr"] = pd.cut(pl_th["numero_tome"], bins=[0, 3, 12, 16, 100], labels=["T1-3", "T4-12", "T13-16", "T17+"])
    pl_th_v = pl_th[pl_th["prix_reel_2025"].notna() & (pl_th["prix_reel_2025"] > 0)]
    grps = [pl_th_v.loc[pl_th_v["tr"] == k, "prix_reel_2025"].values for k in ["T1-3", "T4-12", "T13-16", "T17+"]]
    H, p_kw = stats.kruskal(*grps)
    print(f"  Kruskal-Wallis prix entre 4 tranches Thorgal (N={len(pl_th_v)}) : H={H:.2f}, p={fmt_p(p_kw)}")
    u_mw, p_mw = stats.mannwhitneyu(pl_th_v.loc[pl_th_v["numero_tome"] <= 12, "prix_reel_2025"], pl_th_v.loc[pl_th_v["numero_tome"] >= 13, "prix_reel_2025"])
    print(f"  Mann-Whitney prix T.1-12 vs T.13+ : U={u_mw:.1f}, p={fmt_p(p_mw)}")
    gs = pl_th[pl_th["eligible_hurdle_stage1"] == True].copy()
    gs["tardif"] = gs["numero_tome"] >= 13
    ct = pd.crosstab(gs["tardif"], gs["est_vendu"])
    _, p_fis = stats.fisher_exact(ct)
    print(f"  Fisher taux de vente T.1-12 ({gs.loc[~gs['tardif'],'est_vendu'].mean()*100:.1f}%, n={(~gs['tardif']).sum()}) vs T.13+ ({gs.loc[gs['tardif'],'est_vendu'].mean()*100:.1f}%, n={gs['tardif'].sum()}) : p={fmt_p(p_fis)}")

    # =========================================================================
    # R02 : AUDIT REPRODUCTION_OU_FACSIMILE & BIAIS PARA-BD
    # =========================================================================
    print("\n=== R02 : P-VALUES AUDIT REPRODUCTION & PARA-BD ===")
    if os.path.exists(BACKUP_REPRO):
        df_av = pd.read_parquet(BACKUP_REPRO)
        p_av = df_av.loc[(df_av["nature_lot"] == "reproduction_ou_facsimile") & (df_av["prix_hors_frais"] > 0), "prix_hors_frais"]
        p_ap = df.loc[(df["nature_lot"] == "reproduction_ou_facsimile") & (df["prix_hors_frais"] > 0), "prix_hors_frais"]
        _, p_mw_rep = stats.mannwhitneyu(p_av, p_ap)
        print(f"  Mann-Whitney prix HT reproduction Avant (n={len(p_av)}, med={p_av.median():.0f}) vs Apres (n={len(p_ap)}, med={p_ap.median():.0f}) : p={fmt_p(p_mw_rep)}")
        ct_v = np.array([[687, 1974 - 687], [136, 720 - 136]])
        chi2_v, p_chi_v, _, _ = stats.chi2_contingency(ct_v)
        print(f"  Chi2 part de Vermot dans reproduction (34.8% -> 18.9%) : chi2={chi2_v:.2f}, p={fmt_p(p_chi_v)}")
    # Test biais Para-BD chez Vermot : part d'originaux Top 5 classique (Herge, Franquin, Uderzo, Moebius, Peyo) vs Greg
    verm = df[(df["maison"] == "Vermot et Associés") & (df["auteur_valide_bedetheque"] == True)]
    v_top5 = verm["auteur_canonique"].isin(["Hergé", "Franquin, André", "Uderzo, Albert", "Moebius", "Peyo"])
    v_greg = verm["auteur_canonique"] == "Greg"
    ct_pb = np.array([
        [int(verm.loc[v_top5, "est_oeuvre_originale"].sum()), int((~verm.loc[v_top5, "est_oeuvre_originale"]).sum())],
        [int(verm.loc[v_greg, "est_oeuvre_originale"].sum()), int((~verm.loc[v_greg, "est_oeuvre_originale"]).sum())]
    ])
    chi2_pb, p_pb, _, _ = stats.chi2_contingency(ct_pb)
    print(f"  Chi2 part originaux Vermot Top 5 patrimonial ({ct_pb[0,0]/ct_pb[0].sum()*100:.1f}%) vs Greg ({ct_pb[1,0]/ct_pb[1].sum()*100:.1f}%) : chi2={chi2_pb:.1f}, p={fmt_p(p_pb)}")

    # =========================================================================
    # R03 : SORT DES INVENDUS & NORMES DE REUSSITE
    # =========================================================================
    print("\n=== R03 : P-VALUES INVENDUS & NORMES DE REUSSITE ===")
    sain = df[df["eligible_hurdle_stage1"] == True].copy()
    # Taux invendus originaux vs albums
    ori_s = sain[sain["est_oeuvre_originale"] == True]
    alb_s = sain[sain["nature_lot"] == "album"]
    ct_oa = np.array([
        [int((ori_s["est_vendu"] == False).sum()), int((ori_s["est_vendu"] == True).sum())],
        [int((alb_s["est_vendu"] == False).sum()), int((alb_s["est_vendu"] == True).sum())]
    ])
    c_oa, p_oa, _, _ = stats.chi2_contingency(ct_oa)
    print(f"  Chi2 invendus Originaux ({ct_oa[0,0]/ct_oa[0].sum()*100:.1f}%) vs Albums ({ct_oa[1,0]/ct_oa[1].sum()*100:.1f}%) : chi2={c_oa:.1f}, p={fmt_p(p_oa)}")
    # Recyclage invendus (reconstruit sur cles auteur+titre comme Notebook)
    sain["dt"] = pd.to_datetime(sain["vente_date_iso"], errors="coerce")
    sain["k_rec"] = sain["auteur_norm"].fillna("").str.strip().str.upper() + "||" + sain["titre_brut"].fillna("").str.lower().str.replace(r"[^a-z0-9]", "", regex=True).str[:40]
    s_rec = sain[sain["dt"].notna() & (sain["k_rec"].str.len() > 12)].sort_values(["k_rec", "dt"]).copy()
    s_rec["next_k"] = s_rec["k_rec"].shift(-1)
    s_rec["next_dt"] = s_rec["dt"].shift(-1)
    s_rec["next_vendu"] = s_rec["est_vendu"].shift(-1)
    s_rec["next_est"] = s_rec["estimation_moyenne"].shift(-1)
    s_rec["next_an"] = s_rec["vente_annee"].shift(-1)
    rec = s_rec[(s_rec["est_vendu"] == False) & (s_rec["k_rec"] == s_rec["next_k"]) & ((s_rec["next_dt"] - s_rec["dt"]).dt.days > 14)].copy()
    rec_e = rec[rec["estimation_moyenne"].notna() & rec["next_est"].notna() & (rec["estimation_moyenne"] > 0)].copy()
    rec_e["baisse"] = rec_e["next_est"] < rec_e["estimation_moyenne"]
    ct_b = pd.crosstab(rec_e["baisse"], rec_e["next_vendu"])
    cb, pb_rec, _, _ = stats.chi2_contingency(ct_b)
    print(f"  Chi2 succes 2e passage baisse est. ({rec_e.loc[rec_e['baisse'],'next_vendu'].mean()*100:.1f}%) vs maintenue ({rec_e.loc[~rec_e['baisse'],'next_vendu'].mean()*100:.1f}%) [n={len(rec_e)}] : chi2={cb:.1f}, p={fmt_p(pb_rec)}")
    rec_p1 = rec[rec["next_an"].between(2015, 2018)]
    rec_p2 = rec[rec["next_an"].between(2023, 2026)]
    ct_rp = np.array([
        [int((rec_p1["next_vendu"] == True).sum()), int((rec_p1["next_vendu"] == False).sum())],
        [int((rec_p2["next_vendu"] == True).sum()), int((rec_p2["next_vendu"] == False).sum())]
    ])
    crp, prp, _, _ = stats.chi2_contingency(ct_rp)
    print(f"  Chi2 recyclage 2015-2018 ({rec_p1['next_vendu'].mean()*100:.1f}%, n={len(rec_p1)}) vs 2023-2026 ({rec_p2['next_vendu'].mean()*100:.1f}%, n={len(rec_p2)}) : chi2={crp:.1f}, p={fmt_p(prp)}")
    # 175 vacations saines : Spearman Volume vs Valeur et Chaleur vs Valeur
    sain["sup_haute"] = np.where(sain["est_vendu"] == True, sain["prix_hors_frais"] > sain["estimation_haute"], np.nan)
    vac = sain.groupby(["maison", "vente_id"]).agg(n=("lot_uid", "size"), vol=("est_vendu", "mean"), ca=("prix_hors_frais", "sum"), est=("estimation_moyenne", "sum"), chal=("sup_haute", "mean")).reset_index()
    vac = vac[(vac["n"] >= 50) & (vac["est"] > 0) & (~((vac["maison"] == "Christie's") & (vac["vol"] > 0.998)))].copy()
    vac["val"] = vac["ca"] / vac["est"]
    rv1, pv1 = stats.spearmanr(vac["vol"], vac["val"])
    rv2, pv2 = stats.spearmanr(vac["chal"].dropna(), vac.loc[vac["chal"].notna(), "val"])
    print(f"  Vacations saines (N={len(vac)}) : Spearman(Vol, Val) rho={rv1:+.3f}, p={fmt_p(pv1)} | Spearman(Chaleur, Val) rho={rv2:+.3f}, p={fmt_p(pv2)}")

    # =========================================================================
    # R04 : INDICES HEDONIQUES REELS & PANIER ALBUMS EO ETALONS HORS NEUFS
    # =========================================================================
    print("\n=== R04 : P-VALUES CYCLE 2012-2014 & ALBUMS EO ===")
    d04 = df[df["vente_annee"].between(2005, 2025) & (df["prix_reel_2025"] > 0)].copy()
    txt_l = (d04["titre_brut"].fillna("") + " " + d04["description_propre"].fillna("")).str.lower()
    is_eo = txt_l.str.contains(r"\be\.?o\.?\b|édition originale|edition originale|1ère édition|première édition|1re édition", regex=True)
    # Test FE Originaux : 2022 vs 2008, 2025 vs 2022, 2014 vs 2008
    for lbl, sub, cols_cat in [
        ("Originaux (FE Aut+Maison+Nat)", d04[(d04["est_oeuvre_originale"]==True) & d04["auteur_valide_bedetheque"]], ["maison", "nature_lot"]),
        ("Albums EO (FE Aut+Maison)", d04[(d04["nature_lot"]=="album") & is_eo & d04["auteur_valide_bedetheque"]], ["maison"]),
    ]:
        vc = sub["auteur_canonique"].value_counts()
        s = sub[sub["auteur_canonique"].isin(vc[vc >= 5].index)].copy()
        s["log_p"] = np.log(s["prix_reel_2025"])
        # Ref = 2008
        yrs = sorted(s["vente_annee"].unique())
        yr_cols = []
        for y in yrs:
            if y == 2008: continue
            c = f"y_{int(y)}"
            s[c] = (s["vente_annee"] == y).astype(float)
            yr_cols.append(c)
        X = pd.concat([s[yr_cols]] + [pd.get_dummies(s[cc], prefix=cc[:3], drop_first=True, dtype=float) for cc in cols_cat], axis=1)
        m = within_fe_ols(pd.concat([s[["log_p", "auteur_canonique"]], X], axis=1), "log_p", list(X.columns), "auteur_canonique", "auteur_canonique")
        # Wald test 2025 vs 2022
        b14, p14 = m.params["y_2014"], m.pvalues["y_2014"]
        b22, p22 = m.params["y_2022"], m.pvalues["y_2022"]
        b25, p25 = m.params["y_2025"], m.pvalues["y_2025"]
        diff = b25 - b22
        se_diff = np.sqrt(m.cov_params().loc["y_2025", "y_2025"] + m.cov_params().loc["y_2022", "y_2022"] - 2 * m.cov_params().loc["y_2025", "y_2022"])
        p_25_22 = 2 * (1 - stats.norm.cdf(abs(diff / se_diff)))
        print(f"  [{lbl}] N={len(s):,} | 2014 vs 2008: {(np.exp(b14)-1)*100:+.1f}% (p={fmt_p(p14)}) | 2022 vs 2008: {(np.exp(b22)-1)*100:+.1f}% (p={fmt_p(p22)}) | 2025 vs 2008: {(np.exp(b25)-1)*100:+.1f}% (p={fmt_p(p25)}) | 2025 vs 2022: {(np.exp(diff)-1)*100:+.1f}% (p={fmt_p(p_25_22)})")

    # Panier albums EO etalons hors neufs (Avant 2017 vs 2020-2025)
    is_neuf = txt_l.str.contains(r"\b(?:état neuf|etat neuf|proche du neuf|proche neuf|comme neuf|neuf)\b", regex=True)
    alb_hn = d04[(d04["nature_lot"] == "album") & is_eo & (~is_neuf)].copy()
    alb_hn["txt"] = txt_l.loc[alb_hn.index]
    print("  Panier albums EO etalons hors etats neufs (2005-2016 vs 2020-2025, Mann-Whitney) :")
    for nom_t, pat in [
        ("Tintin au Congo", r"congo"),
        ("Tintin en Amérique", r"am[eé]rique"),
        ("Sceptre d'Ottokar", r"ottokar"),
        ("Lotus bleu", r"lotus bleu"),
        ("L'Île Noire", r"[iî]le noire"),
        ("Secret de l'Espadon", r"espadon"),
        ("La Marque jaune", r"marque jaune"),
        ("Blueberry EO (tous)", r"blueberry"),
    ]:
        sub_t = alb_hn[alb_hn["txt"].str.contains(pat, regex=True)]
        g1 = sub_t[sub_t["vente_annee"] <= 2016]["prix_reel_2025"]
        g2 = sub_t[sub_t["vente_annee"] >= 2020]["prix_reel_2025"]
        if len(g1) >= 5 and len(g2) >= 5:
            _, pmw = stats.mannwhitneyu(g1, g2)
            print(f"    {nom_t:22s} | n={len(g1):3d}->{len(g2):3d} | med {g1.median():6.0f} -> {g2.median():6.0f} EUR ({(g2.median()/g1.median()-1)*100:+5.1f}%) | p={fmt_p(pmw)}")

    # =========================================================================
    # R05 : P-VALUES MANN-WHITNEY DES 8 SOUS-CAS EFFET MORT (MASTER v2)
    # =========================================================================
    print("\n=== R05 : P-VALUES DES 8 SOUS-CAS EFFET MORT (MASTER v2) ===")
    od = df[(df["est_oeuvre_originale"] == True) & (df["prix_reel_2025"] > 0) & (df["auteur_valide_bedetheque"] == True) & df["auteur_decede_au_moment_vente"].notna()].copy()
    for nm in ["Cassini, Jean-Claude", "Serres, Patrice", "Cance, Louis", "Macherot, Raymond", "Gotlib", "Sempé", "Giraud, Jean", "Uderzo, Albert"]:
        sub_a = od[od["auteur_canonique"] == nm]
        g1 = sub_a[sub_a["auteur_decede_au_moment_vente"] == 0.0]["prix_reel_2025"]
        g2 = sub_a[sub_a["auteur_decede_au_moment_vente"] == 1.0]["prix_reel_2025"]
        if len(g1) >= 2 and len(g2) >= 2:
            _, pmw = stats.mannwhitneyu(g1, g2)
            print(f"  {nm:22s} | n={len(g1):3d}->{len(g2):3d} | med {g1.median():7.0f} -> {g2.median():7.0f} EUR | Mann-Whitney p={fmt_p(pmw)}")

    # =========================================================================
    # R06 : P-VALUES PAR TRANCHE DE DELAI & D'AGE (FIG 06, MASTER v2)
    # =========================================================================
    print("\n=== R06 : P-VALUES PAR TRANCHE DE FRAICHEUR ET D'AGE (MASTER v2) ===")
    viv = od[od["auteur_decede_au_moment_vente"] == 0.0].copy()
    viv["date_dt"] = pd.to_datetime(viv["vente_date_iso"], errors="coerce")
    ad = viv[["auteur_canonique", "date_dt"]].dropna().drop_duplicates().sort_values(["auteur_canonique", "date_dt"])
    ad["prev_d"] = ad.groupby("auteur_canonique")["date_dt"].shift(1)
    viv = viv.merge(ad, on=["auteur_canonique", "date_dt"], how="left")
    viv["delai_jours"] = (viv["date_dt"] - viv["prev_d"]).dt.days

    v1 = viv[viv["delai_jours"].notna() & (viv["delai_jours"] > 0)].copy()
    vc1 = v1["auteur_canonique"].value_counts()
    v1 = v1[v1["auteur_canonique"].isin(vc1[vc1 >= 5].index)].copy()
    v1["log_p"] = np.log(v1["prix_reel_2025"])
    v1["log_surf"] = np.log(v1["surface_cm2"].clip(lower=10)).fillna(np.log(v1["surface_cm2"].median()))
    v1["surf_miss"] = v1["surface_cm2"].isna().astype(float)
    v1["ded_int"] = v1["dedicace"].fillna(False).astype(float)
    lbls_d = ["<1m", "1-3m", "3-6m", "6-12m", "1-2a", ">2a"]
    v1["tr_d"] = pd.cut(v1["delai_jours"], bins=[0, 30, 90, 180, 365, 730, 10000], labels=lbls_d)
    d_cols = []
    for k in lbls_d[1:]:
        c = f"d_{k}"
        v1[c] = (v1["tr_d"] == k).astype(float)
        d_cols.append(c)
    Xv1 = pd.concat([v1[d_cols + ["log_surf", "surf_miss", "ded_int"]], pd.get_dummies(v1["nature_lot"], drop_first=True, dtype=float), pd.get_dummies(v1["vente_annee"], drop_first=True, dtype=float), pd.get_dummies(v1["maison"], drop_first=True, dtype=float)], axis=1)
    m_d = within_fe_ols(pd.concat([v1[["log_p", "auteur_canonique"]], Xv1], axis=1), "log_p", list(Xv1.columns), "auteur_canonique", "auteur_canonique")
    print("  Fraicheur par tranche (vs < 1 mois) :")
    for c in d_cols:
        print(f"    {c:8s}: {(np.exp(m_d.params[c])-1)*100:+5.1f}%, p={fmt_p(m_d.pvalues[c])}")

    v2 = viv[viv["auteur_annee_naissance"].notna() & viv["auteur_nb_albums_collectionnes"].notna()].copy()
    v2["age"] = v2["vente_annee"] - v2["auteur_annee_naissance"]
    v2 = v2[(v2["age"] >= 25) & (v2["age"] <= 95)].copy()
    v2["log_p"] = np.log(v2["prix_reel_2025"])
    v2["log_alb"] = np.log1p(v2["auteur_nb_albums_collectionnes"].clip(lower=0))
    v2["log_abo"] = np.log1p(v2["auteur_nb_abonnes_bdgest"].fillna(0).clip(lower=0))
    v2["log_surf"] = np.log(v2["surface_cm2"].clip(lower=10)).fillna(np.log(v2["surface_cm2"].median()))
    v2["surf_miss"] = v2["surface_cm2"].isna().astype(float)
    v2["ded_int"] = v2["dedicace"].fillna(False).astype(float)
    lbls_a = ["<45", "45-54", "55-64", "65-74", "75+"]
    v2["tr_a"] = pd.cut(v2["age"], bins=[20, 45, 55, 65, 75, 100], labels=lbls_a)
    a_cols = []
    for k in lbls_a[1:]:
        c = f"a_{k}"
        v2[c] = (v2["tr_a"] == k).astype(float)
        a_cols.append(c)
    Xv2 = sm.add_constant(pd.concat([v2[a_cols + ["log_alb", "log_abo", "log_surf", "surf_miss", "ded_int"]], pd.get_dummies(v2["nature_lot"], drop_first=True, dtype=float), pd.get_dummies(v2["vente_annee"], drop_first=True, dtype=float), pd.get_dummies(v2["maison"], drop_first=True, dtype=float)], axis=1))
    m_a = sm.OLS(v2["log_p"], Xv2).fit(cov_type="cluster", cov_kwds={"groups": v2["auteur_canonique"]})
    print("  Horizon d'age par tranche (vs < 45 ans) :")
    for c in a_cols:
        print(f"    {c:8s}: {(np.exp(m_a.params[c])-1)*100:+5.1f}%, p={fmt_p(m_a.pvalues[c])}")

    # =========================================================================
    # R07 : P-VALUES WILCOXON & BINOMIAL SUR LES 283 PAIRES VENTES REPETEES
    # =========================================================================
    print("\n=== R07 : P-VALUES WILCOXON & BINOMIAL VENTES REPETEES ===")
    ipc_map = df.dropna(subset=["vente_annee", "ipc_france_base2015"]).groupby("vente_annee")["ipc_france_base2015"].first().to_dict()
    ipc_2025 = ipc_map.get(2025, 118.4)
    vr = pd.concat([pd.read_csv(os.path.join(ROOT, fn)) for fn in ["ventes_repetees_couvertures.csv", "ventes_repetees_planches.csv"]], ignore_index=True)
    vr["y1"] = pd.to_numeric(vr["an1"], errors="coerce")
    vr["y2"] = pd.to_numeric(vr["an2"], errors="coerce")
    vr["delai"] = vr["y2"] - vr["y1"]
    vr = vr[(vr["prix1"] > 0) & (vr["prix2"] > 0) & vr["delai"].notna() & (vr["delai"] >= 0)].copy()
    vr["ret_nom"] = (vr["prix2"] / vr["prix1"] - 1) * 100
    vr["ret_reel"] = ((vr["prix2"] * ipc_2025 / vr["y2"].map(ipc_map)) / (vr["prix1"] * ipc_2025 / vr["y1"].map(ipc_map)) - 1) * 100
    vr["tr_d"] = pd.cut(vr["delai"], bins=[-0.1, 1.5, 3.5, 6.5, 100], labels=["0-1 an", "2-3 ans", "4-6 ans", "7+ ans"])
    for k in ["0-1 an", "2-3 ans", "4-6 ans", "7+ ans"]:
        s = vr[vr["tr_d"] == k]
        _, pw_n = stats.wilcoxon(s["ret_nom"])
        _, pw_r = stats.wilcoxon(s["ret_reel"])
        k_loss = int((s["ret_reel"] < 0).sum())
        p_bin = stats.binomtest(k_loss, len(s), 0.5).pvalue
        print(f"  {k:8s} (n={len(s):2d}) | Wilcoxon nom p={fmt_p(pw_n)} | Wilcoxon reel p={fmt_p(pw_r)} | Binomial pertes ({k_loss}/{len(s)}) p={fmt_p(p_bin)}")

    # =========================================================================
    # R08 : P-VALUES CHI2 & MANN-WHITNEY BAROMETRE SOUFFRANCE PAR GAMME
    # =========================================================================
    print("\n=== R08 : P-VALUES BAROMETRE SOUFFRANCE PAR GAMME (2015-22 vs 2023-26) ===")
    for titre_b, sub_df, bins, labels in [
        ("ALBUMS", df[df["nature_lot"] == "album"], [0, 100, 300, 1000, 1e9], ["< 100 EUR", "100-300 EUR", "300-1000 EUR", ">= 1000 EUR"]),
        ("ORIGINAUX", df[df["est_oeuvre_originale"] == True], [0, 300, 1500, 10000, 1e9], ["< 300 EUR", "300-1500 EUR", "1500-10000 EUR", ">= 10000 EUR"]),
    ]:
        print(f"  --- {titre_b} ---")
        d = sub_df[(sub_df["vente_annee"] >= 2015) & (sub_df["estimation_reelle_2025"] > 0)].copy()
        d["p2"] = d["vente_annee"] >= 2023
        d["gamme"] = pd.cut(d["estimation_reelle_2025"], bins=bins, labels=labels)
        d["sous_b"] = np.where(d["est_vendu"] == True, d["prix_hors_frais"] < d["estimation_basse"], np.nan)
        for g in labels:
            xg = d[d["gamme"] == g]
            xs = xg[xg["eligible_hurdle_stage1"] == True]
            xhv = xs[xs["maison"] != "Vermot et Associés"]
            xv = xg[(xg["est_vendu"] == True) & (xg["prix_reel_2025"] > 0)]
            _, p_inv = stats.chi2_contingency(pd.crosstab(xs["p2"], xs["est_vendu"]))[:2]
            _, p_hv  = stats.chi2_contingency(pd.crosstab(xhv["p2"], xhv["est_vendu"]))[:2]
            _, p_sb  = stats.chi2_contingency(pd.crosstab(xv["p2"], xv["sous_b"]))[:2]
            _, p_pr  = stats.mannwhitneyu(xv.loc[~xv["p2"], "prix_reel_2025"], xv.loc[xv["p2"], "prix_reel_2025"])
            print(f"    {g:15s} | p(invendus)={fmt_p(p_inv)} | p(inv. hors Vermot)={fmt_p(p_hv)} | p(<est.basse)={fmt_p(p_sb)} | p(prix reel MW)={fmt_p(p_pr)}")

if __name__ == "__main__":
    main()
