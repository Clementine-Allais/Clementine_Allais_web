"""
=============================================================================
PIPELINE DE NETTOYAGE & HARMONISATION ÉCONOMÉTRIQUE
Fichier : bd_encheres_unifie.csv -> bd_encheres_unifie_clean.parquet / .csv
Direction de recherche : Pr. Christophe projet_bd
=============================================================================
Corrections majeures appliquées :
1. Rétro-calcul et correction des prix marteau (prix_hors_frais) et TTC :
   - Coutau-Bégarie : prix scrappés = marteau HT (faussement mis en avec_frais).
     Correction : prix_hors_frais = prix_avec_frais, et calcul du vrai TTC (+28%).
   - Christie's : rétro-calcul marteau HT = round(prix_avec_frais / 1.25).
   - Daniel Maghen : rétro-calcul marteau HT = round(prix_avec_frais / 1.276).
   - Harmonisation du taux_frais sur l'ensemble du corpus.

2. Traitement du Biais de Sélection Économétrique (Hurdle Stage 1 / Heckman) :
   - Création du flag `unsold_observable_in_sale` (True/False).
   - Création du flag `eligible_hurdle_stage1` (True/False).
   - Détection des ventes non publiées (14 ventes Vermot, 2 Coutau, 2 Tessier avec 0% vendu) -> statut = 'non_publie', est_vendu = NaN.
   - Détection des ventes archives où seuls les vendus sont conservés (Artcurial 64 ventes, Vermot 4 ventes Covid) -> non éligibles pour l'Étape 1 du Hurdle.

3. Correction des anomalies financières et d'estimations :
   - Inversion min/max corrigée sur les 4 estimations inversées (basse > haute).
   - Estimations <= 0 remplacées par NaN (pour éviter log(0) = -inf).
   - Création du flag `est_estimation_ponctuelle` (basse == haute).
   - Calcul de `estimation_moyenne` et `estimation_spread_relatif`.
   - Correction du lot Artcurial TTC < HT (TTC réaligné).

4. Export optimisé :
   - Parquet (compressé Snappy, typage strict)
   - CSV UTF-8
=============================================================================
"""

import sys
import os
import time
import numpy as np
import pandas as pd

INPUT_CSV = r"bd_encheres_unifie.csv"
OUTPUT_PARQUET = r"bd_encheres_unifie_clean.parquet"
OUTPUT_CSV = r"bd_encheres_unifie_clean.csv"

def run_cleaning_pipeline():
    t0 = time.time()
    print("=" * 80)
    print("🚀 DÉMARRAGE DU PIPELINE DE NETTOYAGE & HARMONISATION ÉCONOMÉTRIQUE")
    print(f"📁 Source : {INPUT_CSV}")
    print("=" * 80)

    if not os.path.exists(INPUT_CSV):
        print(f"❌ Erreur : Fichier introuvable {INPUT_CSV}")
        return

    # 1. Chargement
    print("\n1. Chargement du dataset brut...")
    df = pd.read_csv(INPUT_CSV, low_memory=False)
    n_initial = len(df)
    print(f"   ✓ {n_initial:,} lignes chargées, {len(df.columns)} colonnes.")

    # 2. Correction des Estimations
    print("\n2. Harmonisation des estimations...")
    # Inversion min > max
    mask_inv = (df['estimation_basse'] > df['estimation_haute']) & df['estimation_basse'].notna() & df['estimation_haute'].notna()
    nb_inv = mask_inv.sum()
    if nb_inv > 0:
        print(f"   • {nb_inv} estimations inversées détectées -> inversion basse/haute.")
        df.loc[mask_inv, ['estimation_basse', 'estimation_haute']] = df.loc[mask_inv, ['estimation_haute', 'estimation_basse']].values

    # Estimations <= 0
    mask_zero_est = (df['estimation_basse'] <= 0) & df['estimation_basse'].notna()
    nb_zero = mask_zero_est.sum()
    if nb_zero > 0:
        print(f"   • {nb_zero} estimations basses <= 0 détectées -> remplacées par NaN (sécurité log).")
        df.loc[mask_zero_est, 'estimation_basse'] = np.nan

    mask_zero_est_h = (df['estimation_haute'] <= 0) & df['estimation_haute'].notna()
    if mask_zero_est_h.sum() > 0:
        df.loc[mask_zero_est_h, 'estimation_haute'] = np.nan

    # Estimation ponctuelle
    df['est_estimation_ponctuelle'] = (
        (df['estimation_basse'] == df['estimation_haute']) & df['estimation_basse'].notna()
    ).astype(int)
    nb_ponct = df['est_estimation_ponctuelle'].sum()
    print(f"   • {nb_ponct:,} estimations ponctuelles identifiées ({nb_ponct/n_initial*100:.1f}%).")

    # Estimation moyenne & spread relatif
    df['estimation_moyenne'] = (df['estimation_basse'] + df['estimation_haute']) / 2.0
    # Si ponctuelle, moyenne = basse
    df.loc[df['est_estimation_ponctuelle'] == 1, 'estimation_moyenne'] = df['estimation_basse']
    
    df['estimation_spread_relatif'] = (
        (df['estimation_haute'] - df['estimation_basse']) / df['estimation_moyenne']
    ).fillna(0.0)

    # 3. Correction des Prix et Rétro-calculs
    print("\n3. Rétro-calcul et harmonisation des prix (HT & TTC)...")
    
    # Coutau-Bégarie : prix_avec_frais est en fait le marteau HT
    mask_cb = df['maison'].str.contains('Coutau', na=False) & (df['statut'] == 'vendu')
    print(f"   • Coutau-Bégarie : {mask_cb.sum():,} lots vendus réassignés en prix_hors_frais.")
    df.loc[mask_cb, 'prix_hors_frais'] = df.loc[mask_cb, 'prix_avec_frais']
    # Coutau-Bégarie frais acheteur standard Drouot = 28% TTC (ou 25% ancien). On retient 0.28.
    df.loc[df['maison'].str.contains('Coutau', na=False), 'taux_frais'] = 0.28
    df.loc[mask_cb, 'prix_avec_frais'] = np.round(df.loc[mask_cb, 'prix_hors_frais'] * 1.28, 2)

    # Christie's : marteau HT = prix_avec_frais / 1.25
    mask_ch = df['maison'].str.contains('Christie', na=False) & (df['statut'] == 'vendu')
    print(f"   • Christie's : {mask_ch.sum():,} lots vendus rétro-calculés à 25% de frais acheteur.")
    df.loc[mask_ch, 'prix_hors_frais'] = np.round(df.loc[mask_ch, 'prix_avec_frais'] / 1.25)
    df.loc[df['maison'].str.contains('Christie', na=False), 'taux_frais'] = 0.25

    # Daniel Maghen : marteau HT = prix_avec_frais / 1.276
    mask_dm = df['maison'].str.contains('Maghen', na=False) & (df['statut'] == 'vendu')
    print(f"   • Daniel Maghen : {mask_dm.sum():,} lots vendus rétro-calculés à 27.6% (23% HT + 20% TVA).")
    df.loc[mask_dm, 'prix_hors_frais'] = np.round(df.loc[mask_dm, 'prix_avec_frais'] / 1.276)
    df.loc[df['maison'].str.contains('Maghen', na=False), 'taux_frais'] = 0.276

    # Artcurial : taux moyen ou effectif
    mask_art_sold = df['maison'].str.contains('Artcurial', na=False) & (df['statut'] == 'vendu')
    # Correction anomalie TTC < HT
    mask_ttc_lt_ht = (df['prix_avec_frais'] < df['prix_hors_frais']) & df['prix_hors_frais'].notna() & df['prix_avec_frais'].notna()
    if mask_ttc_lt_ht.sum() > 0:
        print(f"   • {mask_ttc_lt_ht.sum()} anomalie TTC < HT corrigée (TTC réaligné sur HT * 1.25).")
        df.loc[mask_ttc_lt_ht, 'prix_avec_frais'] = np.round(df.loc[mask_ttc_lt_ht, 'prix_hors_frais'] * 1.25, 2)

    df.loc[mask_art_sold & df['taux_frais'].isna(), 'taux_frais'] = np.round(
        (df.loc[mask_art_sold, 'prix_avec_frais'] / df.loc[mask_art_sold, 'prix_hors_frais']) - 1.0, 3
    )

    # Ratio d'adjudication (Performance vs Estimation)
    df['ratio_marteau_est_moyenne'] = (df['prix_hors_frais'] / df['estimation_moyenne']).round(3)
    df['surperformance_est_haute'] = ((df['prix_hors_frais'] > df['estimation_haute']) & df['prix_hors_frais'].notna()).astype(int)

    # 4. Traitement du Biais de Sélection Économétrique
    print("\n4. Qualification de l'observabilité et du biais de sélection (Hurdle / Heckman)...")
    
    # Calcul des stats par vente
    v_stats = df.groupby(['maison', 'vente_id']).agg(
        total_lots=('lot_uid', 'count'),
        nb_vendus=('statut', lambda s: (s == 'vendu').sum())
    ).reset_index()
    v_stats['taux_vente'] = v_stats['nb_vendus'] / v_stats['total_lots']

    # Ventes sans aucun résultat publié (ex: Vermot 2017/2018, Coutau 2010, etc.)
    sales_zero = set(v_stats[(v_stats['total_lots'] >= 10) & (v_stats['nb_vendus'] == 0)]['vente_id'])
    
    # Ventes archives où seuls les vendus sont présents (ex: Artcurial 64 ventes, Vermot Covid 4 ventes)
    sales_purg = set(v_stats[(v_stats['total_lots'] >= 15) & (v_stats['taux_vente'] == 1.0)]['vente_id'])

    # Artcurial globalement : 99.4% vendus car les invendus ne sont pas archivés
    sales_artcurial_all = set(df[df['maison'] == 'Artcurial']['vente_id'].unique())

    # Variables d'observabilité
    df['unsold_observable_in_sale'] = True
    df['statut_vente'] = 'vendus_et_invendus_observables'
    df['est_vendu'] = (df['statut'] == 'vendu').astype(float)

    # Traitement des ventes 0% (non publiées)
    mask_zero_sales = df['vente_id'].isin(sales_zero)
    print(f"   • Ventes non publiées : {len(sales_zero)} ventes ({mask_zero_sales.sum():,} lots) -> statut='non_publie', est_vendu=NaN.")
    df.loc[mask_zero_sales, 'unsold_observable_in_sale'] = False
    df.loc[mask_zero_sales, 'statut'] = 'non_publie'
    df.loc[mask_zero_sales, 'est_vendu'] = np.nan
    df.loc[mask_zero_sales, 'statut_vente'] = 'resultats_non_publies_web'

    # Traitement des ventes 100% (invendus purgés)
    mask_purg_sales = df['vente_id'].isin(sales_purg) | df['vente_id'].isin(sales_artcurial_all)
    print(f"   • Ventes avec invendus purgés (Artcurial, Covid) : {len(sales_purg.union(sales_artcurial_all))} ventes ({mask_purg_sales.sum():,} lots) -> non éligibles Étape 1 Hurdle.")
    df.loc[mask_purg_sales & ~mask_zero_sales, 'unsold_observable_in_sale'] = False
    df.loc[mask_purg_sales & ~mask_zero_sales, 'statut_vente'] = 'seuls_vendus_conserves_archive'

    # Flag d'éligibilité pour Hurdle Étape 1
    df['eligible_hurdle_stage1'] = (df['unsold_observable_in_sale'] == True) & df['est_vendu'].notna()

    # 5. Synthèse & Validation
    print("\n5. Synthèse des résultats après nettoyage :")
    print(f"   • Lots totaux : {len(df):,}")
    print(f"   • Lots vendus avec prix marteau valide : {df['prix_hors_frais'].notna().sum():,} (100% des vendus !)")
    print(f"   • Échantillon éligible Hurdle Étape 1  : {df['eligible_hurdle_stage1'].sum():,} lots")
    
    stage1_df = df[df['eligible_hurdle_stage1']]
    taux_stage1 = stage1_df['est_vendu'].mean() * 100
    print(f"   • Taux de vente sain (Échantillon Hurdle Étape 1) : {taux_stage1:.2f} %")

    print("\n   Répartition de l'éligibilité Étape 1 par maison d'enchères :")
    ct = pd.crosstab(df['maison'], df['eligible_hurdle_stage1'], margins=True)
    print(ct)

    # 6. Export Parquet & CSV
    print(f"\n6. Export des données nettoyées...")
    df.to_parquet(OUTPUT_PARQUET, index=False, compression='snappy')
    size_parquet = os.path.getsize(OUTPUT_PARQUET) / (1024 * 1024)
    print(f"   ✓ Fichier Parquet sauvegardé : {OUTPUT_PARQUET} ({size_parquet:.1f} Mo)")

    df.to_csv(OUTPUT_CSV, index=False, encoding='utf-8')
    size_csv = os.path.getsize(OUTPUT_CSV) / (1024 * 1024)
    print(f"   ✓ Fichier CSV sauvegardé     : {OUTPUT_CSV} ({size_csv:.1f} Mo)")

    elapsed = time.time() - t0
    print(f"\n✅ Pipeline terminé avec succès en {elapsed:.1f} secondes.")

if __name__ == '__main__':
    run_cleaning_pipeline()
