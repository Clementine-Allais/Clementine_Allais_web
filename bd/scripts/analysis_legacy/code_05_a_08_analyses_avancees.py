"""
=============================================================================
SCRIPT REPRODUCTIBLE DES ANALYSES 05 A 08 SUR LE MASTER A JOUR
  - 05 : Effet mort de l'auteur & inondation successorale (FE intra-auteur)
  - 06 : Rarete des dessinateurs vivants (fraicheur + age) & biais estimation
  - 07 : Ventes repetees & decote sur reventes rapides (paires texte+dim)
  - 08 : Barometre de souffrance du marche par gamme ex-ante (2015-22 vs 23-26)
=============================================================================
"""
import os
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARQUET = os.path.join(ROOT, "bd_master_standardise.parquet")

def within_fe_ols(d, y_col, x_cols, fe_col, cluster_col=None):
    g = d[fe_col]
    y_dm = d[y_col] - d[y_col].groupby(g).transform("mean")
    X_dm = d[x_cols] - d[x_cols].groupby(g).transform("mean")
    # Drop zero-variance columns after demeaning
    keep = [c for c in X_dm.columns if X_dm[c].std() > 1e-10]
    X_dm = X_dm[keep]
    if cluster_col is not None:
        return sm.OLS(y_dm, X_dm).fit(cov_type="cluster", cov_kwds={"groups": d[cluster_col]})
    return sm.OLS(y_dm, X_dm).fit(cov_type="HC1")

def main():
    df = pd.read_parquet(PARQUET)
    orig = df[df["est_oeuvre_originale"] == True].copy()
    orig_v = orig[orig["prix_reel_2025"].notna() & (orig["prix_reel_2025"] > 0)].copy()
    print(f"Master charge : {len(df):,} lots | Originaux : {len(orig):,} | Originaux vendus : {len(orig_v):,}\n")

    # =========================================================================
    # 05. EFFET MORT DE L'AUTEUR & INONDATION SUCCESSORALE
    # =========================================================================
    print("=" * 80)
    print("05. EFFET MORT DE L'AUTEUR (ORIGINAUX, EUROS CONSTANTS 2025)")
    print("=" * 80)
    od = orig_v[orig_v["auteur_valide_bedetheque"] == True].copy()
    # Construction rigoureuse de post_mort (car auteur_decede_au_moment_vente est NaN pour les auteurs toujours vivants)
    # 0 = vivant au moment de la vente ; 1 = decede au moment de la vente ; NaN = date de deces inconnue pour un auteur decede
    od["post_mort"] = np.where(
        od["auteur_est_decede_global"] == False, 0.0,
        np.where(
            od["auteur_decede_au_moment_vente"].notna(),
            od["auteur_decede_au_moment_vente"].astype(float),
            np.where(
                od["auteur_annee_deces"].notna() & od["vente_annee"].notna(),
                (od["vente_annee"] >= od["auteur_annee_deces"]).astype(float),
                np.nan
            )
        )
    )
    od = od[od["post_mort"].notna()].copy()
    print(f"Originaux vendus avec auteur Bedetheque valide : {len(od):,}")
    med_v = od.loc[od["post_mort"] == 0, "prix_reel_2025"].median()
    med_d = od.loc[od["post_mort"] == 1, "prix_reel_2025"].median()
    print(f"Comparaison transversale brute : Vivant={med_v:,.0f} EUR vs Decede={med_d:,.0f} EUR ({(med_d/med_v-1)*100:+.1f}%)")
    top30 = od.groupby("auteur_canonique")["prix_reel_2025"].sum().nlargest(30).index
    od_no30 = od[~od["auteur_canonique"].isin(top30)]
    mv2 = od_no30.loc[od_no30["post_mort"] == 0, "prix_reel_2025"].median()
    md2 = od_no30.loc[od_no30["post_mort"] == 1, "prix_reel_2025"].median()
    print(f"Hors Top 30 CA auteurs         : Vivant={mv2:,.0f} EUR vs Decede={md2:,.0f} EUR ({(md2/mv2-1)*100:+.1f}%)")

    # Switchers stricts : auteurs decedes entre 2001 et 2025 ayant au moins 2 ventes avant ET 2 ventes apres deces
    sw_cnt = od.groupby(["auteur_canonique", "post_mort"]).size().unstack(fill_value=0)
    switchers = sw_cnt[(sw_cnt.get(0.0, 0) >= 2) & (sw_cnt.get(1.0, 0) >= 2)].index
    sw = od[od["auteur_canonique"].isin(switchers) & od["auteur_annee_deces"].between(2001, 2025)].copy()
    print(f"Auteurs 'switchers' stricts (>=2 avant & >=2 apres, dec. 2001-2025) : {sw['auteur_canonique'].nunique()} auteurs, N={len(sw):,} originaux vendus")

    # Calcul du niveau de gamme pre-deces par switcher
    pre_med = sw[sw["post_mort"] == 0].groupby("auteur_canonique")["prix_reel_2025"].median()
    sw["pre_med"] = sw["auteur_canonique"].map(pre_med)
    sw["log_p"] = np.log(sw["prix_reel_2025"])
    sw["log_surf"] = np.log(sw["surface_cm2"].clip(lower=10)).fillna(np.log(sw["surface_cm2"].median()))
    sw["surf_miss"] = sw["surface_cm2"].isna().astype(float)
    sw["ded_int"] = sw["dedicace"].fillna(False).astype(float)
    # Annees ecoulees depuis deces
    sw["ans_pm"] = np.where(sw["post_mort"] == 1, (sw["vente_annee"] - sw["auteur_annee_deces"]).clip(lower=0), np.nan)

    top5_sw = sw.groupby("auteur_canonique")["prix_reel_2025"].sum().nlargest(5).index
    for lbl, sub in [
        ("Tous switchers", sw),
        ("Hors Top 5 CA switchers", sw[~sw["auteur_canonique"].isin(top5_sw)]),
        ("Grands auteurs (pre-deces >= 2000 EUR)", sw[sw["pre_med"] >= 2000]),
        ("Intermediaires (500 - 2000 EUR)", sw[(sw["pre_med"] >= 500) & (sw["pre_med"] < 2000)]),
        ("Petits / Moyens (pre-deces < 500 EUR)", sw[sw["pre_med"] < 500]),
    ]:
        X_df = pd.concat([
            sub[["post_mort", "log_surf", "surf_miss", "ded_int"]],
            pd.get_dummies(sub["nature_lot"], prefix="nat", drop_first=True, dtype=float),
            pd.get_dummies(sub["vente_annee"], prefix="yr", drop_first=True, dtype=float),
            pd.get_dummies(sub["maison"], prefix="m", drop_first=True, dtype=float),
        ], axis=1)
        sub_reg = pd.concat([sub[["log_p", "auteur_canonique"]], X_df], axis=1)
        mod = within_fe_ols(sub_reg, "log_p", list(X_df.columns), "auteur_canonique", "auteur_canonique")
        b, p = mod.params["post_mort"], mod.pvalues["post_mort"]
        print(f"  [{lbl:40s}] N={len(sub):5,d} | aut={sub['auteur_canonique'].nunique():2d} | beta={b:+.3f} ({(np.exp(b)-1)*100:+5.1f}%), p={p:.4g}")

    # Dynamique post-mortem par horizon (0-2 ans, 3-5 ans, 6-9 ans, 10+ ans vs vivant)
    sw["pm_0_2"] = ((sw["post_mort"] == 1) & (sw["ans_pm"] <= 2)).astype(float)
    sw["pm_3_5"] = ((sw["post_mort"] == 1) & (sw["ans_pm"] >= 3) & (sw["ans_pm"] <= 5)).astype(float)
    sw["pm_6_9"] = ((sw["post_mort"] == 1) & (sw["ans_pm"] >= 6) & (sw["ans_pm"] <= 9)).astype(float)
    sw["pm_10p"] = ((sw["post_mort"] == 1) & (sw["ans_pm"] >= 10)).astype(float)
    X_dyn = pd.concat([
        sw[["pm_0_2", "pm_3_5", "pm_6_9", "pm_10p", "log_surf", "surf_miss", "ded_int"]],
        pd.get_dummies(sw["nature_lot"], prefix="nat", drop_first=True, dtype=float),
        pd.get_dummies(sw["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(sw["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1)
    m_dyn = within_fe_ols(pd.concat([sw[["log_p", "auteur_canonique"]], X_dyn], axis=1), "log_p", list(X_dyn.columns), "auteur_canonique", "auteur_canonique")
    print("  Dynamique post-mortem (tous switchers, ref=Vivant) :")
    for col, nm in [("pm_0_2", "0-2 ans"), ("pm_3_5", "3-5 ans"), ("pm_6_9", "6-9 ans"), ("pm_10p", "10+ ans")]:
        b, p = m_dyn.params[col], m_dyn.pvalues[col]
        print(f"    {nm:10s}: beta={b:+.3f} ({(np.exp(b)-1)*100:+5.1f}%), p={p:.4g}")

    # Etudes de cas d'auteurs switchers (volume annuel avant vs apres + prix median avant vs apres)
    print("  Sous-cas emblematiques (Avant vs Apres deces) :")
    for aut_pat in ["Serres", "Cance", "Cassini", "F'Murrr", "Macherot", "Sempé", "Giraud, Jean", "Uderzo"]:
        sub_a = sw[sw["auteur_canonique"].str.contains(aut_pat, case=False, regex=False)]
        if len(sub_a) == 0:
            continue
        an_dec = sub_a["auteur_annee_deces"].dropna().median()
        pre = sub_a[sub_a["post_mort"] == 0]
        post = sub_a[sub_a["post_mort"] == 1]
        if len(pre) >= 2 and len(post) >= 2:
            yr_pre = max(1, (an_dec - max(2000, pre["vente_annee"].min())))
            yr_post = max(1, (2026 - an_dec))
            v_pre, v_post = len(pre)/yr_pre, len(post)/yr_post
            mp_pre, mp_post = pre["prix_reel_2025"].median(), post["prix_reel_2025"].median()
            print(f"    {sub_a['auteur_canonique'].iloc[0]:20s} (dec.{int(an_dec)}) | n={len(pre)}->{len(post)} | vol/an x{v_post/v_pre:4.1f} | med {mp_pre:7,.0f} -> {mp_post:7,.0f} EUR ({(mp_post/mp_pre-1)*100:+5.1f}%)")

    # =========================================================================
    # 06. RARETE DES DESSINATEURS VIVANTS (FRAICHEUR & AGE)
    # =========================================================================
    print("\n" + "=" * 80)
    print("06. RARETE DES DESSINATEURS VIVANTS (ORIGINAUX, EUROS CONSTANTS 2025)")
    print("=" * 80)
    viv = od[od["post_mort"] == 0].copy()
    viv["date_dt"] = pd.to_datetime(viv["vente_date_iso"], errors="coerce")
    viv = viv.sort_values(["auteur_canonique", "date_dt", "lot_uid"])
    # Delai depuis la derniere vente DIFFERENTE du meme auteur (pour ne pas compter 0 jour dans la meme vacation)
    viv["prev_date"] = viv.groupby("auteur_canonique")["date_dt"].shift(1)
    # Pour les ventes le meme jour, remonter a la date precedente distincte
    aut_dates = viv[["auteur_canonique", "date_dt"]].drop_duplicates().sort_values(["auteur_canonique", "date_dt"])
    aut_dates["prev_sale_date"] = aut_dates.groupby("auteur_canonique")["date_dt"].shift(1)
    viv = viv.merge(aut_dates, on=["auteur_canonique", "date_dt"], how="left")
    viv["delai_jours"] = (viv["date_dt"] - viv["prev_sale_date"]).dt.days
    print(f"Originaux vendus d'auteurs vivants (Bedetheque valide) : {len(viv):,}")

    # Test 1 : Fraicheur intra-auteur (log_delai_jours)
    v1 = viv[viv["delai_jours"].notna() & (viv["delai_jours"] > 0)].copy()
    vc1 = v1["auteur_canonique"].value_counts()
    v1 = v1[v1["auteur_canonique"].isin(vc1[vc1 >= 5].index)].copy()
    v1["log_p"] = np.log(v1["prix_reel_2025"])
    v1["log_delai"] = np.log(v1["delai_jours"])
    v1["log_surf"] = np.log(v1["surface_cm2"].clip(lower=10)).fillna(np.log(v1["surface_cm2"].median()))
    v1["surf_miss"] = v1["surface_cm2"].isna().astype(float)
    v1["ded_int"] = v1["dedicace"].fillna(False).astype(float)
    Xv1 = pd.concat([
        v1[["log_delai", "log_surf", "surf_miss", "ded_int"]],
        pd.get_dummies(v1["nature_lot"], prefix="nat", drop_first=True, dtype=float),
        pd.get_dummies(v1["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(v1["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1)
    mv1 = within_fe_ols(pd.concat([v1[["log_p", "auteur_canonique"]], Xv1], axis=1), "log_p", list(Xv1.columns), "auteur_canonique", "auteur_canonique")
    b_del, p_del = mv1.params["log_delai"], mv1.pvalues["log_delai"]
    eff_1an_vs_7j = (np.exp(b_del * np.log(365 / 7)) - 1) * 100
    print(f"  [Fraicheur intra-auteur] N={len(v1):,}, auteurs={v1['auteur_canonique'].nunique()} | beta(log_delai)={b_del:+.4f}, p={p_del:.4g} | 1 an vs 1 sem = {eff_1an_vs_7j:+.1f}%")

    # Test 2 : Horizon d'age de l'auteur vivant (a notoriete BDGest et albums constants, SE cluster)
    v2 = viv[viv["auteur_annee_naissance"].notna() & viv["auteur_nb_albums_collectionnes"].notna()].copy()
    v2["age"] = v2["vente_annee"] - v2["auteur_annee_naissance"]
    v2 = v2[(v2["age"] >= 20) & (v2["age"] <= 100)].copy()
    v2["log_p"] = np.log(v2["prix_reel_2025"])
    v2["log_alb"] = np.log1p(v2["auteur_nb_albums_collectionnes"].clip(lower=0))
    v2["log_abo"] = np.log1p(v2["auteur_nb_abonnes_bdgest"].fillna(0).clip(lower=0))
    v2["log_surf"] = np.log(v2["surface_cm2"].clip(lower=10)).fillna(np.log(v2["surface_cm2"].median()))
    v2["surf_miss"] = v2["surface_cm2"].isna().astype(float)
    v2["ded_int"] = v2["dedicace"].fillna(False).astype(float)
    Xv2 = sm.add_constant(pd.concat([
        v2[["age", "log_alb", "log_abo", "log_surf", "surf_miss", "ded_int"]],
        pd.get_dummies(v2["nature_lot"], prefix="nat", drop_first=True, dtype=float),
        pd.get_dummies(v2["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(v2["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1))
    mv2 = sm.OLS(v2["log_p"], Xv2).fit(cov_type="cluster", cov_kwds={"groups": v2["auteur_canonique"]})
    print(f"  [Age auteur vivant]      N={len(v2):,}, auteurs={v2['auteur_canonique'].nunique()} | beta(age)={mv2.params['age']:+.4f} ({(np.exp(mv2.params['age'])-1)*100:+.2f}%/an), p={mv2.pvalues['age']:.4g}")

    # Verification Bourgeon (retention d'atelier)
    bourg_pl = df[(df["nature_lot"] == "planche_originale") & (df["auteur_canonique"].str.contains("Bourgeon", case=False, na=False))]
    print(f"  Verification Bourgeon (planches originales en 26 ans) : {len(bourg_pl)} planches")

    # =========================================================================
    # 07. VENTES REPETEES & DECOTE SUR REVENTES RAPIDES
    # =========================================================================
    print("\n" + "=" * 80)
    print("07. VENTES REPETEES (COUVERTURES + PLANCHES, PAIRES TEXTE+DIMENSIONS)")
    print("=" * 80)
    ipc_map = df.dropna(subset=["vente_annee", "ipc_france_base2015"]).groupby("vente_annee")["ipc_france_base2015"].first().to_dict()
    ipc_2025 = ipc_map.get(2025, 118.4)
    p_list = []
    for fn, typ in [("ventes_repetees_couvertures.csv", "couverture"), ("ventes_repetees_planches.csv", "planche")]:
        fp = os.path.join(ROOT, fn)
        if os.path.exists(fp):
            tdf = pd.read_csv(fp)
            tdf["type_obj"] = typ
            p_list.append(tdf)
    if p_list:
        vr = pd.concat(p_list, ignore_index=True)
        # Identifier les colonnes prix / dates
        print("Colonnes ventes_repetees :", list(vr.columns))
        c_p1, c_p2, c_d1, c_d2 = "prix1", "prix2", "an1", "an2"
        if all(c in vr.columns for c in [c_p1, c_p2, c_d1, c_d2]):
            vr["y1"] = pd.to_numeric(vr[c_d1], errors="coerce")
            vr["y2"] = pd.to_numeric(vr[c_d2], errors="coerce")
            vr["delai_ans"] = vr["y2"] - vr["y1"]
            vr = vr[(vr[c_p1] > 0) & (vr[c_p2] > 0) & vr["delai_ans"].notna() & (vr["delai_ans"] >= 0)].copy()
            vr["p1_reel"] = vr[c_p1] * (ipc_2025 / vr["y1"].map(ipc_map))
            vr["p2_reel"] = vr[c_p2] * (ipc_2025 / vr["y2"].map(ipc_map))
            vr["ret_nom"] = (vr[c_p2] / vr[c_p1] - 1) * 100
            vr["ret_reel"] = (vr["p2_reel"] / vr["p1_reel"] - 1) * 100
            vr["tranche_delai"] = pd.cut(vr["delai_ans"], bins=[-0.1, 1.5, 3.5, 6.5, 100], labels=["0-1 an", "2-3 ans", "4-6 ans", "7+ ans"])
            tab_vr = vr.groupby("tranche_delai", observed=False).agg(
                n=("ret_nom", "size"),
                med_nom_pct=("ret_nom", "median"),
                med_reel_pct=("ret_reel", "median"),
                pct_baisse_reelle=("ret_reel", lambda s: (s < 0).mean()*100)
            ).round(1)
            print(f"Total paires exploitables : {len(vr)} (couvertures={(vr['type_obj']=='couverture').sum()}, planches={(vr['type_obj']=='planche').sum()})")
            print(tab_vr.to_string())
            rho_n, p_n = stats.spearmanr(vr["delai_ans"], vr["ret_nom"])
            rho_r, p_r = stats.spearmanr(vr["delai_ans"], vr["ret_reel"])
            print(f"Spearman delai vs rendement nominal : rho={rho_n:+.3f} (p={p_n:.4g}) | reel : rho={rho_r:+.3f} (p={p_r:.4g})")

    # =========================================================================
    # 08. BAROMETRE DE SOUFFRANCE PAR GAMME EX-ANTE (2015-2022 vs 2023-2026)
    # =========================================================================
    print("\n" + "=" * 80)
    print("08. BAROMETRE DE SOUFFRANCE PAR GAMME EX-ANTE (ESTIMATION REELLE 2025)")
    print("=" * 80)
    def run_barometer(sub_df, bins, labels, titre):
        d = sub_df[(sub_df["vente_annee"] >= 2015) & sub_df["estimation_reelle_2025"].notna() & (sub_df["estimation_reelle_2025"] > 0)].copy()
        d["per"] = np.where(d["vente_annee"] <= 2022, "2015-2022", "2023-2026")
        d["gamme"] = pd.cut(d["estimation_reelle_2025"], bins=bins, labels=labels)
        d["sous_est_basse"] = np.where(d["est_vendu"] == True, d["prix_hors_frais"] < d["estimation_basse"], np.nan)
        d["ratio_est"] = np.where(d["est_vendu"] == True, d["prix_hors_frais"] / d["estimation_moyenne"], np.nan)
        rows = []
        for g in labels:
            for p_lbl in ["2015-2022", "2023-2026"]:
                x = d[(d["gamme"] == g) & (d["per"] == p_lbl)]
                xs = x[x["eligible_hurdle_stage1"] == True]
                xv = x[(x["est_vendu"] == True) & (x["prix_reel_2025"] > 0)]
                nb_ans = 8 if p_lbl == "2015-2022" else 3.25
                rows.append({
                    "gamme": g, "periode": p_lbl,
                    "n_tot": len(x), "lots_an": round(len(x)/nb_ans, 0),
                    "invendus_%": round((1 - xs["est_vendu"].mean())*100, 1) if len(xs) else np.nan,
                    "inv_hors_vermot_%": round((1 - xs[xs["maison"]!="Vermot et Associés"]["est_vendu"].mean())*100, 1) if len(xs[xs["maison"]!="Vermot et Associés"]) else np.nan,
                    "sous_est_basse_%": round(xv["sous_est_basse"].mean()*100, 1) if len(xv) else np.nan,
                    "ratio_med": round(xv["ratio_est"].median(), 2) if len(xv) else np.nan,
                    "prix_med_2025": round(xv["prix_reel_2025"].median(), 0) if len(xv) else np.nan,
                })
        print(f"\n--- {titre} ---")
        print(pd.DataFrame(rows).to_string(index=False))

    run_barometer(df[df["nature_lot"] == "album"], [0, 100, 300, 1000, 1e9], ["< 100 EUR", "100-300 EUR", "300-1000 EUR", ">= 1000 EUR"], "ALBUMS PAR GAMME EX-ANTE")
    run_barometer(df[df["est_oeuvre_originale"] == True], [0, 300, 1500, 10000, 1e9], ["< 300 EUR", "300-1500 EUR", "1500-10000 EUR", ">= 10000 EUR"], "OEUVRES ORIGINALES PAR GAMME EX-ANTE")

if __name__ == "__main__":
    main()
