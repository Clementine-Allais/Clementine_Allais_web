"""
=============================================================================
GENERATEUR UNIFIE DES FIGURES HAUTE DEFINITION POUR LES RAPPORTS 02 A 08
(sur le Master v2 : 104 564 lots, auteurs Bédéthèque v2, IPC INSEE 2025)
=============================================================================
Produit dans rapports_analyses/ :
  - fig02_audit_categories_et_parabd.png
  - fig03_invendus_recycles_et_normes_reussite.png
  - fig05_effet_mort_et_inondation_successorale.png
  - fig06_rarete_vivants_et_biais_estimation.png
  - fig07_ventes_repetees_reventes_rapides.png
  - fig08_barometre_souffrance_par_gamme.png
(fig01 est deja generee par code_01_audit50_et_thorgal.py ; les 6 figures du
Rapport 04 sont dans graphiques_cycle_marche/)
"""
import os
import re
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
PARQUET = os.path.join(ROOT, "data", "03_processed", "bd_master_standardise.parquet")
BACKUP_REPRO = os.path.join(ROOT, "data", "04_archives_backups", "bd_master_standardise_backup_avant_audit_repro.parquet")

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Garamond", "Georgia", "DejaVu Serif", "DejaVu Sans"],
    "font.sans-serif": ["Garamond", "DejaVu Sans"],
    "mathtext.fontset": "stix",
    "axes.unicode_minus": False,
    "font.size": 11.0,
    "axes.edgecolor": "#CCCCCC",
    "axes.linewidth": 0.8,
    "axes.grid": True,
    "grid.alpha": 0.28,
    "grid.linestyle": "--",
    "axes.titlesize": 13.0,
    "axes.titleweight": "bold",
    "axes.labelsize": 11.0,
    "xtick.labelsize": 10.2,
    "ytick.labelsize": 10.2,
    "legend.fontsize": 9.6,
})

BLUE_DARK  = "#1F4E79"
BLUE_MID   = "#4A90D9"
BLUE_LIGHT = "#85C1E9"
RED_DARK   = "#C0392B"
ORANGE     = "#E67E22"
GREEN      = "#27AE60"
GREY       = "#7F8C8D"

def within_fe_ols(d, y_col, x_cols, fe_col, cluster_col=None):
    g = d[fe_col]
    y_dm = d[y_col] - d[y_col].groupby(g).transform("mean")
    X_dm = d[x_cols] - d[x_cols].groupby(g).transform("mean")
    keep = [c for c in X_dm.columns if X_dm[c].std() > 1e-10]
    X_dm = X_dm[keep]
    if cluster_col is not None:
        return sm.OLS(y_dm, X_dm).fit(cov_type="cluster", cov_kwds={"groups": d[cluster_col]})
    return sm.OLS(y_dm, X_dm).fit(cov_type="HC1")


def make_fig02(df):
    print("\n[FIG 02] Audit categories & biais Para-BD...", flush=True)
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.6), dpi=160)

    # Panneau A : Avant / Apres reclassification reproduction_ou_facsimile
    ax1 = axes[0]
    cats = ["Total corpus\n(nb lots)", "Dont Vermot\n(nb lots)", "Prix moyen HT\n(€)"]
    avant = [1974, 687, 3263]
    apres = [720, 136, 1157]
    x = np.arange(len(cats))
    w = 0.35
    b1 = ax1.bar(x - w/2, avant, w, color=RED_DARK, alpha=0.85, label="Avant audit (règle initiale)")
    b2 = ax1.bar(x + w/2, apres, w, color=BLUE_DARK, alpha=0.90, label="Après audit (reclassification)")
    for bars, col in [(b1, RED_DARK), (b2, BLUE_DARK)]:
        for bar in bars:
            h = bar.get_height()
            lbl = f"{int(h):,} €".replace(",", " ") if bar.get_x() > 1.5 else f"{int(h):,}".replace(",", " ")
            ax1.text(bar.get_x() + bar.get_width()/2, h + 75, lbl, ha="center", va="bottom",
                     fontsize=8.8, fontweight="bold", color=col)
    ax1.set_xticks(x)
    ax1.set_xticklabels(cats, fontsize=9.2)
    ax1.set_ylim(0, 3850)
    ax1.set_title("A. Impact de l'audit 'reproduction_ou_facsimile'\n(Volumes et prix moyen HT avant vs après nettoyage)", pad=10)
    ax1.legend(loc="upper left", frameon=True, facecolor="white", fontsize=8.5)

    # Panneau B : Biais Para-BD chez Vermot (Top 8 auteurs Tous lots vs Originaux seuls)
    ax2 = axes[1]
    verm = df[(df["maison"] == "Vermot et Associés") & (df["auteur_valide_bedetheque"] == True)].copy()
    top_all = verm["auteur_canonique"].value_counts().head(8)
    orig_cnts = verm[verm["est_oeuvre_originale"] == True]["auteur_canonique"].value_counts()
    aut_list = list(top_all.index)[::-1]
    v_tot = [int(top_all[a]) for a in aut_list]
    v_ori = [int(orig_cnts.get(a, 0)) for a in aut_list]
    v_oth = [t - o for t, o in zip(v_tot, v_ori)]
    y = np.arange(len(aut_list))
    ax2.barh(y, v_ori, color=BLUE_DARK, alpha=0.92, label="Œuvres originales (planches, dessins, couv.)")
    ax2.barh(y, v_oth, left=v_ori, color="#D5DBDB", edgecolor="#99A3A4", label="Albums, Para-BD (objets 3D) & estampes")
    for yi, (t, o) in enumerate(zip(v_tot, v_ori)):
        pct_o = o / t * 100 if t else 0
        ax2.text(t + 35, yi, f"{t:,} lots ({pct_o:.0f}% orig.)".replace(",", " "), va="center", fontsize=8.3, color="#222222")
    ax2.set_yticks(y)
    ax2.set_yticklabels(aut_list, fontsize=9)
    ax2.set_xlim(0, max(v_tot) * 1.38)
    ax2.set_xlabel("Nombre de lots chez Vermot & Associés (Master v2)")
    ax2.set_title("B. Effet du biais Para-BD & Albums chez Vermot\n(Top 8 auteurs : part réelle d'œuvres originales)", pad=10)
    ax2.legend(loc="lower right", frameon=True, facecolor="white", fontsize=8.2)

    fig.tight_layout(pad=2.0)
    out = os.path.join(OUT_DIR, "fig02_audit_categories_et_parabd.png")
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"  -> {out}")


def make_fig03(df):
    print("\n[FIG 03] Sort des invendus & 4 normes de reussite...", flush=True)
    fig, axes = plt.subplots(1, 2, figsize=(14.8, 5.8), dpi=160)

    # Panneau A : Invendus recycles (effet baisse d'estimation + chute temporelle 2015-2026)
    ax1 = axes[0]
    labels_a = ["Est. maintenue\nou relevée", "Est. abaissée\n(-22% méd.)", "Recyclage\n2015–2018", "Recyclage\n2019–2022", "Recyclage\n2023–2026"]
    vals_a   = [34.0, 51.2, 63.0, 54.5, 40.9]
    cols_a   = [GREY, GREEN, BLUE_DARK, BLUE_MID, RED_DARK]
    xa = np.arange(len(labels_a))
    bars = ax1.bar(xa, vals_a, width=0.58, color=cols_a, alpha=0.90, edgecolor="#222222", lw=0.7)
    ax1.axvline(1.5, color="#555555", ls=":", lw=1.3)
    for bar, v in zip(bars, vals_a):
        ax1.text(bar.get_x() + bar.get_width()/2, v + 1.5, f"{v:.1f} %", ha="center", va="bottom",
                 fontsize=9, fontweight="bold", color="#111111")
    ax1.set_xticks(xa)
    ax1.set_xticklabels(labels_a, fontsize=8.7)
    ax1.set_ylim(0, 75)
    ax1.set_ylabel("Taux de vente au 2e passage (%)")
    ax1.set_title("A. Sort des 2 324 invendus recyclés (lots sains)\nImpact de la baisse d'estimation et érosion 2015–2026", pad=10)

    # Panneau B : Scatter Volume vs Valeur colore par Chaleur (> est. haute) sur les vacations saines
    ax2 = axes[1]
    sain = df[df["eligible_hurdle_stage1"] == True].copy()
    sain["sup_haute"] = np.where(sain["est_vendu"] == True, sain["prix_hors_frais"] > sain["estimation_haute"], np.nan)
    vac = sain.groupby(["maison", "vente_id", "vente_date_iso", "vente_titre"]).agg(
        n_lots=("lot_uid", "size"),
        taux_vol=("est_vendu", lambda s: s.mean() * 100),
        ca_ht=("prix_hors_frais", "sum"),
        est_tot=("estimation_moyenne", "sum"),
        chaleur=("sup_haute", lambda s: s.mean() * 100),
    ).reset_index()
    vac = vac[(vac["n_lots"] >= 50) & (vac["est_tot"] > 0)].copy()
    # Exclure les 4 faux 100% Christie's (2014-2020)
    vac = vac[~((vac["maison"] == "Christie's") & (vac["taux_vol"] > 99.8))].copy()
    vac["taux_val"] = (vac["ca_ht"] / vac["est_tot"] * 100).clip(upper=240)

    sc = ax2.scatter(vac["taux_vol"], vac["taux_val"], c=vac["chaleur"], cmap="RdYlGn",
                     s=np.clip(vac["n_lots"] / 5, 22, 130), alpha=0.82, edgecolors="#333333", lw=0.5, vmin=10, vmax=65)
    cbar = plt.colorbar(sc, ax=ax2, pad=0.02)
    cbar.set_label("Chaleur (% vendus > est. haute)", fontsize=8.5)
    ax2.axhline(100, color="#444444", ls="--", lw=0.9)
    ax2.axvline(vac["taux_vol"].median(), color="#666666", ls=":", lw=0.9)

    # Annotations sobres des 3 cas d'ecole (sans cadre)
    for lbl_txt, m_cond, offset in [
        ("Tintinomania 8", vac["vente_titre"].str.contains("TINTINOMANIA 8", case=False, na=False), (-95, 16)),
        ("Maghen Nov. 2021", (vac["maison"] == "Daniel Maghen Enchères") & (vac["taux_vol"] > 96), (-185, 34)),
        ("T&S Online 2021", (vac["maison"] == "Tessier & Sarrou") & (vac["taux_vol"] > 96) & (vac["taux_val"] < 65), (-68, -38)),
    ]:
        sub_c = vac[m_cond]
        if len(sub_c):
            r0 = sub_c.iloc[0]
            ax2.annotate(lbl_txt, xy=(r0["taux_vol"], r0["taux_val"]), xytext=offset,
                         textcoords="offset points", fontsize=8.3, style="italic", color="#222222",
                         arrowprops=dict(arrowstyle="->", color="#666666", lw=0.8))

    ax2.set_xlabel("Norme 1 — Taux de vente en Volume (% lots vendus)")
    ax2.set_ylabel("Norme 2 — Taux de réalisation en Valeur (CA / Est. %)")
    ax2.set_title(f"B. Divorce Volume vs Valeur sur {len(vac)} vacations saines (≥ 50 lots)\nCouleur = Chaleur (> est. haute) | Taille = nb de lots", pad=10)
    ax2.set_xlim(25, 104)
    ax2.set_ylim(20, 225)

    fig.tight_layout(pad=2.0)
    out = os.path.join(OUT_DIR, "fig03_invendus_recycles_et_normes_reussite.png")
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"  -> {out}")


def make_fig05(df):
    print("\n[FIG 05] Effet mort de l'auteur & inondation successorale (Master v2)...", flush=True)
    orig_v = df[(df["est_oeuvre_originale"] == True) & df["prix_reel_2025"].notna() & (df["prix_reel_2025"] > 0)].copy()
    od = orig_v[(orig_v["auteur_valide_bedetheque"] == True) & orig_v["auteur_decede_au_moment_vente"].notna()].copy()
    od["post_mort"] = od["auteur_decede_au_moment_vente"].astype(float)

    sw_cnt = od.groupby(["auteur_canonique", "post_mort"]).size().unstack(fill_value=0)
    switchers = sw_cnt[(sw_cnt.get(0.0, 0) >= 2) & (sw_cnt.get(1.0, 0) >= 2)].index
    sw = od[od["auteur_canonique"].isin(switchers) & od["auteur_annee_deces"].between(2001, 2025)].copy()
    pre_med = sw[sw["post_mort"] == 0].groupby("auteur_canonique")["prix_reel_2025"].median()
    sw["pre_med"] = sw["auteur_canonique"].map(pre_med)
    sw["log_p"] = np.log(sw["prix_reel_2025"])
    sw["log_surf"] = np.log(sw["surface_cm2"].clip(lower=10)).fillna(np.log(sw["surface_cm2"].median()))
    sw["surf_miss"] = sw["surface_cm2"].isna().astype(float)
    sw["ded_int"] = sw["dedicace"].fillna(False).astype(float)
    sw["ans_pm"] = np.where(sw["post_mort"] == 1, (sw["vente_annee"] - sw["auteur_annee_deces"]).clip(lower=0), np.nan)

    print(f"  [Master v2] Originaux vendus valides avec statut deces : {len(od):,} | Switchers stricts : {sw['auteur_canonique'].nunique()} auteurs, N={len(sw):,}")
    top5_sw = sw.groupby("auteur_canonique")["prix_reel_2025"].sum().nlargest(5).index

    specs = [
        ("Ensemble des\nauteurs", sw),
        ("Hors Top 5 CA", sw[~sw["auteur_canonique"].isin(top5_sw)]),
        ("Grands\n(≥ 2 000 €)", sw[sw["pre_med"] >= 2000]),
        ("Interméd.\n(500–2 000 €)", sw[(sw["pre_med"] >= 500) & (sw["pre_med"] < 2000)]),
        ("Petits/Moy.\n(< 500 €)", sw[sw["pre_med"] < 500]),
    ]
    res_p1 = []
    for lbl, sub in specs:
        X_df = pd.concat([
            sub[["post_mort", "log_surf", "surf_miss", "ded_int"]],
            pd.get_dummies(sub["nature_lot"], prefix="nat", drop_first=True, dtype=float),
            pd.get_dummies(sub["vente_annee"], prefix="yr", drop_first=True, dtype=float),
            pd.get_dummies(sub["maison"], prefix="m", drop_first=True, dtype=float),
        ], axis=1)
        mod = within_fe_ols(pd.concat([sub[["log_p", "auteur_canonique"]], X_df], axis=1), "log_p", list(X_df.columns), "auteur_canonique", "auteur_canonique")
        b, se, p = mod.params["post_mort"], mod.bse["post_mort"], mod.pvalues["post_mort"]
        pct = (np.exp(b) - 1) * 100
        lo  = (np.exp(b - 1.96 * se) - 1) * 100
        hi  = (np.exp(b + 1.96 * se) - 1) * 100
        res_p1.append((lbl, len(sub), sub["auteur_canonique"].nunique(), b, pct, lo, hi, p))
        print(f"    {lbl.replace(chr(10),' '):22s} | N={len(sub):4,d} | aut={sub['auteur_canonique'].nunique():2d} | beta={b:+.3f} ({pct:+5.1f}%), p={p:.4g}")

    # Test interaction choc de volume annuel par auteur switcher
    case_rows = []
    for aut, grp in sw.groupby("auteur_canonique"):
        an_dec = grp["auteur_annee_deces"].dropna().median()
        pre = grp[grp["post_mort"] == 0]
        post = grp[grp["post_mort"] == 1]
        if len(pre) >= 3 and len(post) >= 3:
            yr_pre = max(1.0, an_dec - max(2000.0, pre["vente_annee"].min()))
            yr_post = max(1.0, 2026.0 - an_dec)
            vol_ratio = (len(post) / yr_post) / (len(pre) / yr_pre)
            med_pre, med_post = pre["prix_reel_2025"].median(), post["prix_reel_2025"].median()
            var_pct = (med_post / med_pre - 1) * 100
            case_rows.append({"auteur": aut, "an_dec": int(an_dec), "n_pre": len(pre), "n_post": len(post),
                              "vol_ratio": vol_ratio, "med_pre": med_pre, "med_post": med_post, "var_pct": var_pct})
    cdf = pd.DataFrame(case_rows)
    rho_v, p_v = stats.spearmanr(cdf["vol_ratio"], cdf["var_pct"])
    print(f"  [Choc d'offre successoral sur {len(cdf)} switchers >=3 avant/apres] Spearman(vol_ratio, var_prix) : rho={rho_v:+.3f}, p={p_v:.4g}")
    for nm in ["Serres, Patrice", "Cance, Louis", "Cassini, Jean-Claude", "Macherot, Raymond", "Sempé", "Giraud, Jean", "Uderzo, Albert", "Gotlib", "Morris"]:
        hit = cdf[cdf["auteur"].str.contains(nm.split(",")[0], case=False)]
        if len(hit):
            r = hit.iloc[0]
            print(f"    Cas {r['auteur']:22s} ({r['an_dec']}) : n={r['n_pre']}->{r['n_post']} | flux x{r['vol_ratio']:4.1f} | med {r['med_pre']:7,.0f} -> {r['med_post']:7,.0f} ({r['var_pct']:+6.1f}%)")

    # Figure 05
    fig, axes = plt.subplots(1, 2, figsize=(14.8, 5.8), dpi=160)

    # Panneau A : Forest plot / barres IC95 des effets FE par gamme
    ax1 = axes[0]
    y1 = np.arange(len(res_p1))[::-1]
    ax1.axvline(0, color="#333333", ls="--", lw=1.1)
    for yi, (lbl, n_s, n_a, b, pct, lo, hi, p) in zip(y1, res_p1):
        col = GREEN if pct > 5 else (RED_DARK if pct < -15 else BLUE_DARK)
        ax1.errorbar(pct, yi, xerr=[[pct - lo], [hi - pct]], fmt="o", color=col, markersize=8, elinewidth=2.0, capsize=5)
        p_str = f"{p:.3f}" if p < 0.01 else f"{p:.2f}"
        ax1.text(pct, yi + 0.22, f"{pct:+.1f}% (n={n_s:,}, {n_a} aut., p={p_str})".replace(",", " "),
                 ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=col)
    ax1.set_yticks(y1)
    ax1.set_yticklabels([r[0] for r in res_p1], fontsize=9)
    ax1.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax1.set_xlabel("Effet du décès sur le prix réel 2025 à auteur égal (IC 95 %)")
    ax1.set_title(f"A. Effet du décès sur le prix par gamme\n({sw['auteur_canonique'].nunique()} auteurs observés avant et après leur mort, N = {len(sw):,})", pad=10)
    ax1.set_xlim(-65, 65)
    ax1.set_ylim(-0.6, len(res_p1) - 0.2)

    # Panneau B : Choc d'offre post-deces (log vol_ratio) vs Variation de prix median (%)
    ax2 = axes[1]
    cdf_plot = cdf.copy()
    cdf_plot["var_clip"] = cdf_plot["var_pct"].clip(-85, 160)
    ax2.axhline(0, color="#444444", ls="--", lw=1.0)
    ax2.axvline(1.0, color="#444444", ls="--", lw=1.0)
    # Zones colorees douces
    ax2.axvspan(1.0, 45, ymin=0, ymax=85/245, color="#FADBD8", alpha=0.25)
    ax2.axvspan(0.15, 1.0, ymin=85/245, ymax=1.0, color="#D5F5E3", alpha=0.25)
    cols_sc = [RED_DARK if (r["vol_ratio"] > 2 and r["var_pct"] < -15) else (GREEN if (r["vol_ratio"] <= 1.5 and r["var_pct"] > 10) else BLUE_MID) for _, r in cdf_plot.iterrows()]
    ax2.scatter(cdf_plot["vol_ratio"], cdf_plot["var_clip"], c=cols_sc,
                s=np.clip((cdf_plot["n_pre"] + cdf_plot["n_post"]) * 1.4, 30, 180),
                alpha=0.82, edgecolors="#222222", lw=0.6, zorder=4)
    ax2.set_xscale("log")
    # Annotations sobres des cas emblematiques (sans cadre ni boites de commentaires)
    ann_targets = [
        ("Serres", (-82, -10)), ("Cance", (-22, 32)), ("Cassini", (-72, -14)),
        ("Giraud, Jean", (-65, 16)), ("Uderzo", (28, -20)), ("Sempé", (-72, 16)), ("Gotlib", (10, -12)), ("Macherot", (14, -14))
    ]
    for kw, offs in ann_targets:
        hit = cdf_plot[cdf_plot["auteur"].str.contains(kw, case=False)]
        if len(hit):
            r0 = hit.iloc[0]
            lbl_s = f"{r0['auteur'].split(',')[0]} ({r0['var_pct']:+.0f}%)"
            ax2.annotate(lbl_s, xy=(r0["vol_ratio"], r0["var_clip"]), xytext=offs, textcoords="offset points",
                         fontsize=8.2, style="italic", color="#222222",
                         arrowprops=dict(arrowstyle="->", color="#777777", lw=0.7))
    ax2.set_xlabel("Multiplicateur du flux annuel après décès (vol/an après ÷ avant, échelle log)")
    ax2.set_ylabel("Évolution du prix médian réel 2025 (%) [plafonné à +160%]")
    ax2.set_title(f"B. Choc d'offre successoral vs évolution des prix ({len(cdf)} auteurs)\nCorrélation Spearman : ρ = {rho_v:+.2f} (p = {p_v:.3f})", pad=10)
    ax2.set_xlim(0.15, 45)
    ax2.set_ylim(-88, 168)

    fig.tight_layout(pad=2.0)
    out = os.path.join(OUT_DIR, "fig05_effet_mort_et_inondation_successorale.png")
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"  -> {out}")


def make_fig06(df):
    print("\n[FIG 06] Rarete des dessinateurs vivants (Master v2)...", flush=True)
    orig_v = df[(df["est_oeuvre_originale"] == True) & df["prix_reel_2025"].notna() & (df["prix_reel_2025"] > 0)].copy()
    viv = orig_v[(orig_v["auteur_valide_bedetheque"] == True) & (orig_v["auteur_decede_au_moment_vente"] == 0.0)].copy()
    viv["date_dt"] = pd.to_datetime(viv["vente_date_iso"], errors="coerce")
    aut_dates = viv[["auteur_canonique", "date_dt"]].dropna().drop_duplicates().sort_values(["auteur_canonique", "date_dt"])
    aut_dates["prev_sale_date"] = aut_dates.groupby("auteur_canonique")["date_dt"].shift(1)
    viv = viv.merge(aut_dates, on=["auteur_canonique", "date_dt"], how="left")
    viv["delai_jours"] = (viv["date_dt"] - viv["prev_sale_date"]).dt.days

    # Regressions continues v2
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
    b_d, p_d = mv1.params["log_delai"], mv1.pvalues["log_delai"]
    eff_1y = (np.exp(b_d * np.log(365/7)) - 1) * 100
    print(f"  [Master v2 Fraicheur] N={len(v1):,}, aut={v1['auteur_canonique'].nunique()} | beta={b_d:+.4f}, p={p_d:.4g} | 1 an vs 1 sem = {eff_1y:+.1f}%")

    # Tranches de delai (FE auteur, ref = < 30 jours)
    bins_d = [0, 30, 90, 180, 365, 730, 10000]
    lbls_d = ["< 1 mois\n(Réf.)", "1–3\nmois", "3–6\nmois", "6–12\nmois", "1–2\nans", "> 2\nans"]
    v1["tr_d"] = pd.cut(v1["delai_jours"], bins=bins_d, labels=lbls_d)
    d_cols = []
    for i_tr, l_tr in enumerate(lbls_d[1:], 1):
        c = f"d_{i_tr}"
        v1[c] = (v1["tr_d"] == l_tr).astype(float)
        d_cols.append(c)
    Xv1_tr = pd.concat([
        v1[d_cols + ["log_surf", "surf_miss", "ded_int"]],
        pd.get_dummies(v1["nature_lot"], prefix="nat", drop_first=True, dtype=float),
        pd.get_dummies(v1["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(v1["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1)
    mv1_tr = within_fe_ols(pd.concat([v1[["log_p", "auteur_canonique"]], Xv1_tr], axis=1), "log_p", list(Xv1_tr.columns), "auteur_canonique", "auteur_canonique")
    d_vals = [0.0] + [(np.exp(mv1_tr.params[c]) - 1) * 100 for c in d_cols]
    d_errs = [0.0] + [1.96 * mv1_tr.bse[c] * np.exp(mv1_tr.params[c]) * 100 for c in d_cols]

    # Age auteur vivant (v2)
    v2 = viv[viv["auteur_annee_naissance"].notna() & viv["auteur_nb_albums_collectionnes"].notna()].copy()
    v2["age"] = v2["vente_annee"] - v2["auteur_annee_naissance"]
    v2 = v2[(v2["age"] >= 25) & (v2["age"] <= 95)].copy()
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
    print(f"  [Master v2 Age]       N={len(v2):,}, aut={v2['auteur_canonique'].nunique()} | beta={mv2.params['age']:+.4f} ({(np.exp(mv2.params['age'])-1)*100:+.2f}%/an), p={mv2.pvalues['age']:.4g}")

    # Tranches d'age (ref = < 45 ans)
    bins_a = [20, 45, 55, 65, 75, 100]
    lbls_a = ["< 45 ans\n(Réf.)", "45–54\nans", "55–64\nans", "65–74\nans", "75+ ans"]
    v2["tr_a"] = pd.cut(v2["age"], bins=bins_a, labels=lbls_a)
    a_cols = []
    for i_tr, l_tr in enumerate(lbls_a[1:], 1):
        c = f"a_{i_tr}"
        v2[c] = (v2["tr_a"] == l_tr).astype(float)
        a_cols.append(c)
    Xv2_tr = sm.add_constant(pd.concat([
        v2[a_cols + ["log_alb", "log_abo", "log_surf", "surf_miss", "ded_int"]],
        pd.get_dummies(v2["nature_lot"], prefix="nat", drop_first=True, dtype=float),
        pd.get_dummies(v2["vente_annee"], prefix="yr", drop_first=True, dtype=float),
        pd.get_dummies(v2["maison"], prefix="m", drop_first=True, dtype=float),
    ], axis=1))
    mv2_tr = sm.OLS(v2["log_p"], Xv2_tr).fit(cov_type="cluster", cov_kwds={"groups": v2["auteur_canonique"]})
    a_vals = [0.0] + [(np.exp(mv2_tr.params[c]) - 1) * 100 for c in a_cols]
    a_errs = [0.0] + [1.96 * mv2_tr.bse[c] * np.exp(mv2_tr.params[c]) * 100 for c in a_cols]

    # Figure 06
    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.5), dpi=160)

    ax1 = axes[0]
    x1 = np.arange(len(lbls_d))
    ax1.axhline(0, color="#444444", ls="--", lw=1.0)
    ax1.errorbar(x1, d_vals, yerr=d_errs, fmt="-o", color=BLUE_DARK, lw=2.3, markersize=7.5, capsize=4.5)
    for xi, (v, e) in enumerate(zip(d_vals, d_errs)):
        if xi > 0:
            ax1.text(xi, v + e + 1.8, f"{v:+.1f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=BLUE_DARK)
    ax1.set_xticks(x1)
    ax1.set_xticklabels(lbls_d, fontsize=9)
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax1.set_ylabel("Prime de prix réel 2025 vs < 1 mois (FE auteur)")
    ax1.set_title(f"A. Prime de fraîcheur intra-auteur (N={len(v1):,}, {v1['auteur_canonique'].nunique()} auteurs)\nPente continue : 1 an vs 1 sem. = {eff_1y:+.1f}% (p = {p_d:.1e})", pad=10)
    ax1.set_ylim(-10, max([v + e for v, e in zip(d_vals, d_errs)]) + 12)

    ax2 = axes[1]
    x2 = np.arange(len(lbls_a))
    ax2.axhline(0, color="#444444", ls="--", lw=1.0)
    ax2.errorbar(x2, a_vals, yerr=a_errs, fmt="-s", color=ORANGE, lw=2.3, markersize=7.5, capsize=4.5)
    for xi, (v, e) in enumerate(zip(a_vals, a_errs)):
        if xi > 0:
            ax2.text(xi, v + e + 3.0, f"{v:+.0f}%", ha="center", va="bottom", fontsize=8.8, fontweight="bold", color="#B95C00")
    ax2.set_xticks(x2)
    ax2.set_xticklabels(lbls_a, fontsize=9)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax2.set_ylabel("Écart de prix réel vs < 45 ans (à notoriété & albums constants)")
    ax2.set_title(f"B. Prime d'horizon d'âge des auteurs vivants (N={len(v2):,}, {v2['auteur_canonique'].nunique()} aut.)\nPente continue : {(np.exp(mv2.params['age'])-1)*100:+.2f}% / an (p = {mv2.pvalues['age']:.1e})", pad=10)
    ax2.set_ylim(-15, max([v + e for v, e in zip(a_vals, a_errs)]) + 18)

    fig.tight_layout(pad=2.0)
    out = os.path.join(OUT_DIR, "fig06_rarete_vivants_et_biais_estimation.png")
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"  -> {out}")


def make_fig07(df):
    print("\n[FIG 07] Ventes repetees & reventes rapides...", flush=True)
    ipc_map = df.dropna(subset=["vente_annee", "ipc_france_base2015"]).groupby("vente_annee")["ipc_france_base2015"].first().to_dict()
    ipc_2025 = ipc_map.get(2025, 118.4)
    p_list = []
    for fn, typ in [("ventes_repetees_couvertures.csv", "Couverture"), ("ventes_repetees_planches.csv", "Planche")]:
        tdf = pd.read_csv(os.path.join(ROOT, "data", "03_processed", fn))
        tdf["type_obj"] = typ
        p_list.append(tdf)
    vr = pd.concat(p_list, ignore_index=True)
    vr["y1"] = pd.to_numeric(vr["an1"], errors="coerce")
    vr["y2"] = pd.to_numeric(vr["an2"], errors="coerce")
    vr["delai"] = vr["y2"] - vr["y1"]
    vr = vr[(vr["prix1"] > 0) & (vr["prix2"] > 0) & vr["delai"].notna() & (vr["delai"] >= 0)].copy()
    vr["p1_r"] = vr["prix1"] * (ipc_2025 / vr["y1"].map(ipc_map))
    vr["p2_r"] = vr["prix2"] * (ipc_2025 / vr["y2"].map(ipc_map))
    vr["ret_nom"] = (vr["prix2"] / vr["prix1"] - 1) * 100
    vr["ret_reel"] = (vr["p2_r"] / vr["p1_r"] - 1) * 100
    vr["tr_d"] = pd.cut(vr["delai"], bins=[-0.1, 1.5, 3.5, 6.5, 100], labels=["0–1 an\n(Rapide)", "2–3 ans", "4–6 ans", "7+ ans\n(Long)"])

    tab = vr.groupby("tr_d", observed=False).agg(
        n=("ret_nom", "size"),
        med_nom=("ret_nom", "median"),
        med_reel=("ret_reel", "median"),
        pct_perte=("ret_reel", lambda s: (s < 0).mean() * 100)
    )

    fig, axes = plt.subplots(1, 2, figsize=(14.5, 5.5), dpi=160)

    # Panneau A : Rendement nominal vs reel par delai
    ax1 = axes[0]
    x = np.arange(len(tab))
    w = 0.35
    ax1.axhline(0, color="#333333", lw=1.0)
    b1 = ax1.bar(x - w/2, tab["med_nom"], w, color=BLUE_MID, alpha=0.88, label="Rendement médian nominal (%)")
    b2 = ax1.bar(x + w/2, tab["med_reel"], w, color=RED_DARK, alpha=0.88, label="Rendement médian réel 2025 (%)")
    for bars, col in [(b1, BLUE_DARK), (b2, RED_DARK)]:
        for bar in bars:
            h = bar.get_height()
            va = "bottom" if h >= 0 else "top"
            off = 1.2 if h >= 0 else -1.4
            ax1.text(bar.get_x() + bar.get_width()/2, h + off, f"{h:+.1f}%", ha="center", va=va, fontsize=8.5, fontweight="bold", color=col)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"{lbl}\n(n={n_i})" for lbl, n_i in zip(tab.index, tab["n"])], fontsize=8.8)
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax1.set_ylim(-32, 22)
    ax1.set_ylabel("Rendement médian entre 1re et 2e vente (%)")
    ax1.set_title(f"A. Décote sur reventes rapides & effet inflation\n({len(vr)} paires exploratoires : 97 couv. + 186 planches)", pad=10)
    ax1.legend(loc="lower left", frameon=True, facecolor="white", fontsize=8.3)

    # Panneau B : Nuage delai vs rendement reel (planches vs couvertures)
    ax2 = axes[1]
    ax2.axhline(0, color="#333333", ls="--", lw=1.0)
    ax2.axvspan(-0.3, 1.5, color="#FADBD8", alpha=0.28, label="Zone de revente rapide (0–1 an)")
    for typ, col, mk in [("Planche", BLUE_DARK, "o"), ("Couverture", ORANGE, "D")]:
        sub = vr[vr["type_obj"] == typ]
        ax2.scatter(sub["delai"] + np.random.default_rng(42).uniform(-0.18, 0.18, len(sub)),
                    sub["ret_reel"].clip(-85, 160), c=col, marker=mk, s=28, alpha=0.65, label=f"{typ}s (n={len(sub)})")
    ax2.set_xlabel("Délai entre les deux adjudications (années)")
    ax2.set_ylabel("Rendement réel 2025 (%) [plafonné à +160%]")
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax2.set_title("B. Dispersion des rendements réels selon le délai\n(À certifier par matching visuel DINOv2)", pad=10)
    ax2.set_xlim(-0.5, 18)
    ax2.set_ylim(-92, 170)
    ax2.legend(loc="upper right", frameon=True, facecolor="white", fontsize=8.3)

    fig.tight_layout(pad=2.0)
    out = os.path.join(OUT_DIR, "fig07_ventes_repetees_reventes_rapides.png")
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"  -> {out}")


def make_fig08(df):
    print("\n[FIG 08] Barometre de souffrance par gamme ex-ante...", flush=True)
    def calc_baro(sub_df, bins, labels):
        d = sub_df[(sub_df["vente_annee"] >= 2015) & sub_df["estimation_reelle_2025"].notna() & (sub_df["estimation_reelle_2025"] > 0)].copy()
        d["per"] = np.where(d["vente_annee"] <= 2022, "2015–2022", "2023–2026")
        d["gamme"] = pd.cut(d["estimation_reelle_2025"], bins=bins, labels=labels)
        rows = []
        for g in labels:
            for p_l in ["2015–2022", "2023–2026"]:
                x = d[(d["gamme"] == g) & (d["per"] == p_l)]
                xs = x[x["eligible_hurdle_stage1"] == True]
                xhv = xs[xs["maison"] != "Vermot et Associés"]
                nb_ans = 8.0 if p_l == "2015–2022" else 3.25
                rows.append({
                    "gamme": g, "per": p_l,
                    "inv": (1 - xs["est_vendu"].mean()) * 100,
                    "inv_hv": (1 - xhv["est_vendu"].mean()) * 100,
                    "lots_an": len(x) / nb_ans,
                })
        return pd.DataFrame(rows)

    b_alb = calc_baro(df[df["nature_lot"] == "album"], [0, 100, 300, 1000, 1e9], ["< 100 €\n(Courant)", "100–300 €", "300–1 000 €", "≥ 1 000 €\n(Prestige)"])
    b_ori = calc_baro(df[df["est_oeuvre_originale"] == True], [0, 300, 1500, 10000, 1e9], ["< 300 €\n(Entrée)", "300–1 500 €\n(Milieu)", "1,5–10 k€\n(Haut)", "≥ 10 k€\n(Prestige)"])

    fig, axes = plt.subplots(1, 2, figsize=(14.8, 5.8), dpi=160)

    for ax, bdf_g, titre in [
        (axes[0], b_alb, "A. Albums par gamme ex-ante (estimation réelle 2025)"),
        (axes[1], b_ori, "B. Œuvres originales par gamme ex-ante (estimation réelle 2025)"),
    ]:
        gs = list(bdf_g["gamme"].unique())
        p1 = bdf_g[bdf_g["per"] == "2015–2022"].set_index("gamme").reindex(gs)
        p2 = bdf_g[bdf_g["per"] == "2023–2026"].set_index("gamme").reindex(gs)
        x = np.arange(len(gs))
        w = 0.36
        bar1 = ax.bar(x - w/2, p1["inv"], w, color=BLUE_MID, alpha=0.85, label="Invendus 2015–2022 (%)")
        bar2 = ax.bar(x + w/2, p2["inv"], w, color=RED_DARK, alpha=0.88, label="Invendus 2023–2026 (%)")
        ax.scatter(x - w/2, p1["inv_hv"], marker="D", color="#111111", s=28, zorder=5, label="Contrôle hors Vermot")
        ax.scatter(x + w/2, p2["inv_hv"], marker="D", color="#111111", s=28, zorder=5)
        for xi in range(len(gs)):
            v1, v2 = p1["inv"].iloc[xi], p2["inv"].iloc[xi]
            ax.text(xi - w/2, v1 + 1.0, f"{v1:.1f}%", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=BLUE_DARK)
            ax.text(xi + w/2, v2 + 1.0, f"{v2:.1f}%", ha="center", va="bottom", fontsize=8.3, fontweight="bold", color=RED_DARK)
        ax.set_xticks(x)
        ax.set_xticklabels(gs, fontsize=8.8)
        ax.set_ylim(0, 48)
        ax.set_ylabel("Taux d'invendus sur lots sains (%)")
        ax.set_title(titre, pad=10)
        ax.legend(loc="upper right", frameon=True, facecolor="white", fontsize=8.2)

    fig.tight_layout(pad=2.0)
    out = os.path.join(OUT_DIR, "fig08_barometre_souffrance_par_gamme.png")
    fig.savefig(out, dpi=160, bbox_inches="tight")
    plt.close(fig)
    print(f"  -> {out}")


def main():
    df = pd.read_parquet(PARQUET)
    print(f"Master v2 charge : {len(df):,} lots, {len(df.columns)} colonnes.", flush=True)
    make_fig02(df)
    make_fig03(df)
    make_fig05(df)
    make_fig06(df)
    make_fig07(df)
    make_fig08(df)
    print("\nToutes les figures (02, 03, 05, 06, 07, 08) generees avec succes !")


if __name__ == "__main__":
    main()
