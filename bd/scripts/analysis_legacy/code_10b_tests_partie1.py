import os
import re
import numpy as np
import pandas as pd
from scipy import stats

ROOT = r""
MASTER_PQ = os.path.join(ROOT, "bd_master_standardise.parquet")
VISION_PQ = os.path.join(ROOT, "planches_vision_features.parquet")


def fmt_p(p):
    if pd.isna(p):
        return "NaN"
    return f"{p:.2e}" if p < 1e-4 else f"{p:.4f}"


def gini(arr):
    x = np.sort(np.asarray(arr, dtype=float))
    x = x[x >= 0]
    n = len(x)
    if n == 0 or x.sum() == 0:
        return np.nan
    idx = np.arange(1, n + 1)
    return float((2.0 * np.sum(idx * x) / (n * np.sum(x))) - (n + 1.0) / n)


def main():
    df = pd.read_parquet(MASTER_PQ)
    dv = pd.read_parquet(VISION_PQ)
    df["lot_uid"] = df["lot_uid"].astype(str)
    dv["lot_uid"] = dv["lot_uid"].astype(str)

    orig = df[df["est_oeuvre_originale"] == True].copy()
    orig_v = orig[orig["prix_reel_2025"] > 0].copy()
    pl = orig[orig["nature_lot"] == "planche_originale"].copy()
    pl_v = pl[pl["prix_reel_2025"] > 0].copy()

    # =========================================================================
    # 1. SEGMENTATION DES FORMATS DE PLANCHES ORIGINALES
    # =========================================================================
    print("=" * 88)
    print("1. SEGMENTATION DES FORMATS DES PLANCHES ORIGINALES")
    print("=" * 88)
    pl_dim = pl[(pl["hauteur_cm"].notna()) & (pl["largeur_cm"].notna()) & (~pl["surface_hors_norme"].fillna(False))].copy()
    pl_dim["ratio_hw"] = pl_dim["hauteur_cm"] / pl_dim["largeur_cm"]
    pl_dim["max_dim"] = np.maximum(pl_dim["hauteur_cm"], pl_dim["largeur_cm"])
    pl_dim["min_dim"] = np.minimum(pl_dim["hauteur_cm"], pl_dim["largeur_cm"])

    def classify_format(row):
        s = row["surface_cm2"]
        if s < 900:
            return "1. Petit format (≈ A4, < 900 cm²)"
        if s < 1400:
            return "2. Format moyen (≈ A3, 900–1 400 cm²)"
        if s < 2000:
            return "3. Format classique FB (≈ 48×36 cm, 1 400–2 000 cm²)"
        return "4. Grand format / Double (≥ 2 000 cm², ≈ 57×43 cm)"

    pl_dim["tranche_format"] = pl_dim.apply(classify_format, axis=1)
    fmt_order = [
        "1. Petit format (≈ A4, < 900 cm²)",
        "2. Format moyen (≈ A3, 900–1 400 cm²)",
        "3. Format classique FB (≈ 48×36 cm, 1 400–2 000 cm²)",
        "4. Grand format / Double (≥ 2 000 cm², ≈ 57×43 cm)",
    ]
    pl_dim_v = pl_dim[pl_dim["prix_reel_2025"] > 0]
    pl_dim_s = pl_dim[pl_dim["eligible_hurdle_stage1"] == True]
    print(f"Planches avec dimensions propres : N = {len(pl_dim):,} (vendues = {len(pl_dim_v):,})")
    for fk in fmt_order:
        g_all = pl_dim[pl_dim["tranche_format"] == fk]
        g_v = pl_dim_v[pl_dim_v["tranche_format"] == fk]
        g_s = pl_dim_s[pl_dim_s["tranche_format"] == fk]
        print(
            f"  {fk:52s} | n={len(g_all):5d} ({len(g_all)/len(pl_dim)*100:4.1f}%) "
            f"| HxL med={g_all['hauteur_cm'].median():4.1f}x{g_all['largeur_cm'].median():4.1f} cm "
            f"| prix med={g_v['prix_reel_2025'].median():6.0f} EUR (Q75={g_v['prix_reel_2025'].quantile(0.75):6.0f}) "
            f"| vente={g_s['est_vendu'].mean()*100:4.1f}%"
        )
    grps_f = [pl_dim_v.loc[pl_dim_v["tranche_format"] == fk, "prix_reel_2025"].values for fk in fmt_order]
    H_f, p_f = stats.kruskal(*grps_f)
    chi_f, p_cf = stats.chi2_contingency(pd.crosstab(pl_dim_s["tranche_format"], pl_dim_s["est_vendu"]))[:2]
    rs_surf, ps_surf = stats.spearmanr(pl_dim_v["surface_cm2"], pl_dim_v["prix_reel_2025"])
    print(f"  Kruskal-Wallis prix 5 formats : H={H_f:.2f}, p={fmt_p(p_f)} | Chi2 liquidite : chi2={chi_f:.2f}, p={fmt_p(p_cf)}")
    print(f"  Spearman(surface_cm2, prix_reel_2025) : rho={rs_surf:+.3f}, p={fmt_p(ps_surf)}")

    # Evolution par generation d'auteur (annee de naissance)
    pl_gen = pl_dim[pl_dim["auteur_annee_naissance"].notna()].copy()
    pl_gen["gen"] = pd.cut(pl_gen["auteur_annee_naissance"], bins=[1850, 1929, 1949, 1969, 2010],
                           labels=["Avant 1930 (Classiques)", "1930–1949 (Âge d'or)", "1950–1969 (Adultes)", "1970+ (Contemporains)"])
    print("  Surface médiane par génération d'auteur :")
    for gk, grp in pl_gen.groupby("gen", observed=False):
        print(f"    {gk:24s} : n={len(grp):5d} | HxL med={grp['hauteur_cm'].median():4.1f}x{grp['largeur_cm'].median():4.1f} cm | surf med={grp['surface_cm2'].median():5.0f} cm² | >=2000 cm²: {(grp['surface_cm2']>=2000).mean()*100:4.1f}%")
    grps_g = [pl_gen.loc[pl_gen["gen"] == gk, "surface_cm2"].values for gk in pl_gen["gen"].cat.categories]
    Hg, pg = stats.kruskal(*grps_g)
    print(f"  Kruskal-Wallis surface par génération : H={Hg:.2f}, p={fmt_p(pg)}")

    # =========================================================================
    # 2. CONCENTRATION DU MARCHE DES ORIGINAUX (ARTIFICATION SELECTIVE)
    # =========================================================================
    print("\n" + "=" * 88)
    print("2. CONCENTRATION DU MARCHE DES ORIGINAUX (GINI & PARETO)")
    print("=" * 88)
    ov_aut = orig_v[orig_v["auteur_valide_bedetheque"] == True]
    ca_aut = ov_aut.groupby("auteur_canonique").agg(
        n_vendus=("prix_reel_2025", "size"),
        ca_2025=("prix_reel_2025", "sum"),
        med_2025=("prix_reel_2025", "median"),
    ).sort_values("ca_2025", ascending=False)
    tot_ca = ca_aut["ca_2025"].sum()
    tot_n = ca_aut["n_vendus"].sum()
    print(f"Auteurs vendus en originaux : {len(ca_aut):,} | Lots vendus identifies : {tot_n:,} | CA reel 2025 : {tot_ca/1e6:.2f} M EUR")
    print(f"Indice de Gini du CA par auteur : {gini(ca_aut['ca_2025'].values):.4f} | Gini du volume de lots : {gini(ca_aut['n_vendus'].values):.4f}")
    for k in [1, 5, 10, 20, 50, 100]:
        print(f"  Top {k:3d} ({k/len(ca_aut)*100:4.1f}% aut.) : {ca_aut.head(k)['ca_2025'].sum()/tot_ca*100:5.1f}% du CA | {ca_aut.head(k)['n_vendus'].sum()/tot_n*100:5.1f}% des lots")
    print("Top 10 auteurs en CA reel 2025 (originaux) :")
    for i, (a, r) in enumerate(ca_aut.head(10).iterrows(), 1):
        print(f"  {i:2d}. {a:22s} | CA={r['ca_2025']/1e6:5.2f} M EUR ({r['ca_2025']/tot_ca*100:4.1f}%) | n={int(r['n_vendus']):4d} | med={r['med_2025']:8,.0f} EUR")

    # =========================================================================
    # 3. SERIES REPRISES : CREATEUR HISTORIQUE VS REPRENEURS (PLANCHES)
    # =========================================================================
    print("\n" + "=" * 88)
    print("3. SERIES REPRISES : CREATEUR HISTORIQUE VS REPRENEURS (PLANCHES ORIGINALES)")
    print("=" * 88)
    txt_pl = (pl_v["titre_brut"].fillna("") + " " + pl_v["description_propre"].fillna("")).str.lower()

    series_tests = [
        ("Thorgal", r"\bthorgal\b|kriss de valnor|jeunesse de thorgal|mondes de thorgal", ["Rosinski, Grzegorz"], ["De Vita, Giulio", "Surzhenko, Roman", "Vignaux, Fred", "Recht, Robin"]),
        ("Spirou et Fantasio", r"\bspirou\b", ["Franquin, André"], ["Fournier, Jean-Claude", "Janry", "Nic", "Munuera, José Luis", "Yoann", "Schwartz, Olivier", "Bravo, Émile", "Chaland, Yves"]),
        ("Blake et Mortimer", r"blake\s*(?:et|&)\s*mortimer", ["Jacobs, Edgar Pierre"], ["Juillard, André", "Benoît, Ted", "Sterne, René", "Aubin, Antoine", "Schréder, Étienne", "Berserik, Teun", "Van Dongen, Peter", "Floc'h", "Schuiten, François"]),
        ("Blueberry", r"\bblueberry\b", ["Giraud, Jean", "Moebius"], ["Vance, William", "Wilson, Colin", "Blanc-Dumont, Michel", "Rouge, Michel", "Blain, Christophe"]),
        ("Astérix", r"\bast[eé]rix\b", ["Uderzo, Albert"], ["Conrad, Didier"]),
        ("Lucky Luke", r"lucky\s*luke", ["Morris"], ["Achdé", "Bouzard, Guillaume", "Bonhomme, Matthieu"]),
    ]
    for s_name, pat, creators, successors in series_tests:
        m_s = txt_pl.str.contains(pat, regex=True)
        sub_s = pl_v[m_s]
        g_cr = sub_s[sub_s["auteur_canonique"].isin(creators)]["prix_reel_2025"]
        g_su = sub_s[sub_s["auteur_canonique"].isin(successors)]["prix_reel_2025"]
        if len(g_cr) >= 3 and len(g_su) >= 3:
            _, p_mw = stats.mannwhitneyu(g_cr, g_su)
            dec = (g_su.median() / g_cr.median() - 1) * 100
            print(f"  {s_name:20s} | Créateur (n={len(g_cr):3d}): med={g_cr.median():8,.0f} EUR | Repreneurs (n={len(g_su):3d}): med={g_su.median():7,.0f} EUR | Décote={dec:+6.1f}% | MW p={fmt_p(p_mw)}")
        else:
            print(f"  {s_name:20s} | Effectif insuffisant (créateur n={len(g_cr)}, repreneurs n={len(g_su)})")

    # =========================================================================
    # 4. TEST APPROFONDI HUGO PRATT & FRANCOIS SCHUITEN (CONFRONTATION PIETTE 2016)
    # =========================================================================
    print("\n" + "=" * 88)
    print("4. CONFRONTATION DIRECTE A PIETTE (2016, p. 390) : HUGO PRATT & FRANCOIS SCHUITEN")
    print("=" * 88)
    for nom in ["Pratt, Hugo", "Schuiten, François"]:
        sub = orig_v[orig_v["auteur_canonique"] == nom].copy()
        sub_txt = (sub["titre_brut"].fillna("") + " " + sub["description_propre"].fillna("")).str.lower()
        sub["is_aquarelle_coul"] = (
            sub["technique_principale"].isin(["aquarelle", "gouache", "couleur_directe", "pastel", "huile", "acrylique"])
            | sub_txt.str.contains(r"aquarelle|gouache|encre de couleur|pastel|acrylique|huile|en couleurs|mises? en couleurs", regex=True)
        )
        print(f"\n>>> {nom} : N = {len(sub)} originaux vendus | CA reel 2025 = {sub['prix_reel_2025'].sum()/1e6:.2f} M EUR")
        print("  A) Par nature_lot (toutes techniques) :")
        for nat in ["planche_originale", "dessin_illustration", "couverture_originale"]:
            g = sub[sub["nature_lot"] == nat]["prix_reel_2025"]
            if len(g):
                print(f"     {nat:22s} : n={len(g):3d} ({len(g)/len(sub)*100:4.1f}%) | med={g.median():8,.0f} EUR | Q25–Q75=[{g.quantile(0.25):,.0f} ; {g.quantile(0.75):,.0f}] | max={g.max():,.0f}")
        g_pl = sub[sub["nature_lot"] == "planche_originale"]["prix_reel_2025"]
        g_di = sub[sub["nature_lot"] == "dessin_illustration"]["prix_reel_2025"]
        _, p_nat = stats.mannwhitneyu(g_di, g_pl)
        print(f"     Mann-Whitney Dessin/Illus vs Planche : {(g_di.median()/g_pl.median()-1)*100:+.1f}%, p={fmt_p(p_nat)}")

        print("  B) Par nature_lot x Couleur/Aquarelle vs Noir & Blanc (le VRAI test de Piette !) :")
        sub["cat_piette"] = np.where(
            sub["nature_lot"] == "planche_originale",
            np.where(sub["is_aquarelle_coul"], "Planche couleur/aquarelle", "Planche N&B"),
            np.where(
                sub["nature_lot"] == "couverture_originale",
                "Couverture / projet",
                np.where(sub["is_aquarelle_coul"], "Illustration aquarelle/couleur", "Dessin / croquis N&B")
            )
        )
        for ck in ["Illustration aquarelle/couleur", "Couverture / projet", "Planche couleur/aquarelle", "Planche N&B", "Dessin / croquis N&B"]:
            g = sub[sub["cat_piette"] == ck]["prix_reel_2025"]
            if len(g):
                print(f"     {ck:32s} : n={len(g):3d} | med={g.median():8,.0f} EUR | Q25–Q75=[{g.quantile(0.25):,.0f} ; {g.quantile(0.75):,.0f}] | max={g.max():,.0f}")
        g_aq = sub[sub["cat_piette"] == "Illustration aquarelle/couleur"]["prix_reel_2025"]
        g_pnb = sub[sub["cat_piette"] == "Planche N&B"]["prix_reel_2025"]
        g_dnb = sub[sub["cat_piette"] == "Dessin / croquis N&B"]["prix_reel_2025"]
        if len(g_aq) >= 3 and len(g_pnb) >= 3:
            _, p_aq_pl = stats.mannwhitneyu(g_aq, g_pnb)
            print(f"     MW Illustration aquarelle/couleur vs Planche N&B : {(g_aq.median()/g_pnb.median()-1)*100:+.1f}%, p={fmt_p(p_aq_pl)}")
        if len(g_aq) >= 3 and len(g_dnb) >= 3:
            _, p_aq_dnb = stats.mannwhitneyu(g_aq, g_dnb)
            print(f"     MW Illustration aquarelle/couleur vs Dessin N&B  : {(g_aq.median()/g_dnb.median()-1)*100:+.1f}%, p={fmt_p(p_aq_dnb)}")

    # =========================================================================
    # 5. STRATIFICATION DES 7 MAISONS (TEST KRUSKAL-WALLIS POUR I.4 NOTE 140)
    # =========================================================================
    print("\n" + "=" * 88)
    print("5. STRATIFICATION DES 7 MAISONS SUR LES ORIGINAUX (POUR I.4 NOTE 140)")
    print("=" * 88)
    m_grps = [grp["prix_reel_2025"].values for _, grp in orig_v.groupby("maison")]
    Hm, pm = stats.kruskal(*m_grps)
    print(f"Kruskal-Wallis prix originaux entre les 7 maisons : H={Hm:.1f}, p={fmt_p(pm)}")
    for m, grp in df.groupby("maison"):
        o_m = grp[grp["est_oeuvre_originale"] == True]
        ov_m = o_m[o_m["prix_reel_2025"] > 0]
        print(f"  {m:24s} | ventes={grp['vente_id'].nunique():2d} | lots/vente med={grp.groupby('vente_id').size().median():4.0f} | % orig={len(o_m)/len(grp)*100:4.1f}% | prix med orig={ov_m['prix_reel_2025'].median():7,.0f} EUR (Q75={ov_m['prix_reel_2025'].quantile(0.75):7,.0f})")


if __name__ == "__main__":
    main()
