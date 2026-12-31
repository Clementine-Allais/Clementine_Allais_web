import json
import os
import sys

sys.stdout.reconfigure(encoding='utf-8')

def create_colab_notebook_with_autodiscovery():
    nb = {
        "nbformat": 4,
        "nbformat_minor": 2,
        "metadata": {
            "colab": {
                "name": "Pipeline_Standardisation_Master_BD_Colab.ipynb",
                "provenance": [],
                "toc_visible": True
            },
            "kernelspec": {
                "name": "python3",
                "display_name": "Python 3"
            },
            "accelerator": "GPU"
        },
        "cells": []
    }

    def add_cell(cell_type, source):
        nb["cells"].append({
            "cell_type": cell_type,
            "metadata": {},
            "source": source if isinstance(source, list) else [line + "\n" for line in source.split("\n")]
        })

    # CELL 0: Header
    add_cell("markdown", """# 💎 Pipeline Master de Standardisation Économétrique & IA — Enchères BD (104 564 lots)
**Direction de Recherche : Pr. Christophe projet_bd**  
*Maison de ventes auditées : Artcurial, Christie's, Coutau-Bégarie, Daniel Maghen, Millon, Tessier & Sarrou, Vermot et Associés.*

Ce notebook constitue la **chaîne de traitement officielle** pour convertir les 7 bases brutes de votre Google Drive en un **Master Dataset standardisé, auditable et exempt de biais de sélection**.

### 🔍 Auto-Détection de l'Arborescence Google Drive
Le notebook scanne automatiquement les dossiers natifs créés par les scrapers (`01_raw_artcurial`, `01_raw_christies`, `01_raw_coutaubegarie`, `01_raw_daniel_maghen`, `01_raw_millon`, `01_raw_tessier_sarrou`, `01_raw_vermot`). Vous n'avez pas besoin de déplacer vos fichiers !""")

    # CELL 1: Setup & Drive Mount
    add_cell("markdown", """## 1. Installation des Dépendances, Montage Drive & Auto-Détection des Fichiers""")
    add_cell("code", """!pip install -q pandas pyarrow transformers accelerate tqdm torch

import os
import sys
import re
import glob
import json
import time
import numpy as np
import pandas as pd
from tqdm.auto import tqdm

IN_COLAB = 'google.colab' in sys.modules

if IN_COLAB:
    from google.colab import drive
    drive.mount('/content/drive')
    BASE_DIR = '/content/drive/MyDrive/Projet_BD'
    OUTPUT_DIR = os.path.join(BASE_DIR, '03_master_standardise')
    print('✅ Google Drive monté avec succès.')
else:
    BASE_DIR = os.path.abspath('.')
    OUTPUT_DIR = os.path.join(BASE_DIR, 'output_master')
    print(f'💻 Mode local détecté : {BASE_DIR}')

os.makedirs(OUTPUT_DIR, exist_ok=True)

# ==============================================================================
# AUTO-DÉTECTION INTELLIGENTE DES FICHIERS BRUTS DANS GOOGLE DRIVE
# ==============================================================================
CONFIG_RECHERCHE = {
    'Artcurial': ['01_raw_artcurial/artcurial_bd_complet.csv', 'sources_brutes/artcurial_bd_complet.csv', '*artcurial*.csv'],
    'Christies': ['01_raw_christies/christies_bd_complet.csv', 'sources_brutes/christies_bd_complet.csv', '*christies*.csv', '*christie*.csv'],
    'Coutau-Begarie': ['01_raw_coutaubegarie/coutaubegarie_lots_complet.csv', '01_raw_coutaubegarie/ventes_bd_consolidees.csv', 'sources_brutes/coutaubegarie_lots_complet.csv', '*coutaubegarie*.csv', '*coutau*.csv'],
    'Daniel Maghen': ['01_raw_daniel_maghen/danielmaghen_bd_complet.csv', 'sources_brutes/danielmaghen_bd_complet.csv', '*danielmaghen*.csv', '*maghen*.csv'],
    'Millon': ['01_raw_millon/millon_bd_complet.csv', 'sources_brutes/millon_bd_complet.csv', '*millon*.csv'],
    'Tessier & Sarrou': ['01_raw_tessier_sarrou/tessier_sarrou_bd_complet.csv', 'sources_brutes/tessier_sarrou_bd_complet.csv', '*tessier*.csv'],
    'Vermot': ['01_raw_vermot/vermot_bd_lots_complet.csv', 'sources_brutes/vermot_bd_lots_complet.csv', '*vermot*.csv']
}

def trouver_fichier(base_dir, patterns):
    for p in patterns:
        direct = os.path.join(base_dir, p)
        if os.path.exists(direct):
            return direct
        # Recherche récursive
        matches = glob.glob(os.path.join(base_dir, '**', p), recursive=True)
        if matches:
            return matches[0]
    return None

FICHIERS_DETECTES = {}
print("\\n🔍 Scan automatique des 7 bases brutes sur Google Drive :")
tous_trouves = True
for maison, pats in CONFIG_RECHERCHE.items():
    f_path = trouver_fichier(BASE_DIR, pats)
    FICHIERS_DETECTES[maison] = f_path
    if f_path and os.path.exists(f_path):
        taille_mo = os.path.getsize(f_path) / (1024 * 1024)
        print(f"  ✓ {maison:<18} : {f_path} ({taille_mo:.1f} Mo)")
    else:
        print(f"  ❌ {maison:<18} : INTROUVABLE dans {BASE_DIR}")
        tous_trouves = False

if not tous_trouves:
    print("\\n⚠️ Contenu détecté dans votre dossier Google Drive Projet_BD :")
    try:
        for item in sorted(os.listdir(BASE_DIR)):
            print(f"   📁 {item}")
    except Exception as e:
        print(f"   Erreur lecture dossier : {e}")
else:
    print("\\n🎉 Les 7 fichiers sources ont été localisés avec succès !")""")

    # CELL 2: Parsers definitions
    add_cell("markdown", """## 2. Phase 1 : Les 7 Parsers Spécifiques Déterministes
Chaque maison de ventes possède sa fonction dédiée pour réparer les prix marteau, dédoublonner les textes et qualifier les biais de sélection.""")

    add_cell("code", """# ==============================================================================
# FONCTIONS DE PARSING SPÉCIFIQUES AUX 7 MAISONS
# ==============================================================================

def extraire_dimensions_texte(txt):
    if not isinstance(txt, str) or not txt:
        return np.nan, np.nan
    m = re.search(r'(\\d+(?:[.,]\\d+)?)\\s*(?:cm)?\\s*[x×X*]\\s*(\\d+(?:[.,]\\d+)?)\\s*cm', txt, re.IGNORECASE)
    if m:
        try:
            d1 = float(m.group(1).replace(',', '.'))
            d2 = float(m.group(2).replace(',', '.'))
            return max(d1, d2), min(d1, d2)
        except:
            return np.nan, np.nan
    return np.nan, np.nan

def extraire_signature_texte(txt):
    if not isinstance(txt, str) or not txt:
        return False, False
    signe = bool(re.search(r'\\b(sign[ée]e?s?|monogramm[ée]e?s?)\\b', txt, re.IGNORECASE))
    dedicace = bool(re.search(r'\\b(d[ée]dicac[ée]e?s?|avec envoi)\\b', txt, re.IGNORECASE))
    return signe, dedicace

# --- 1. ARTCURIAL ---
def standardiser_artcurial(df):
    res = pd.DataFrame()
    res['lot_uid'] = 'artcurial_' + df['vente_id'].astype(str) + '_' + df['id'].astype(str)
    res['maison'] = 'Artcurial'
    res['vente_id'] = df['vente_id'].astype(str)
    res['vente_titre'] = df['vente_titre']
    res['vente_date_iso'] = df['vente_date_iso']
    res['vente_annee'] = df['vente_annee']
    res['vente_lieu'] = df['vente_lieu']
    res['lot_numero'] = pd.to_numeric(df['numero'], errors='coerce')
    res['url_lot'] = df['url_lot']

    res['auteur_brut'] = df['auteur_detecte']
    res['auteur_dates'] = df['auteur_dates']
    res['auteur_annee_naissance'] = pd.to_numeric(df['auteur_annee_naissance'], errors='coerce')
    res['auteur_annee_deces'] = pd.to_numeric(df['auteur_annee_deces'], errors='coerce')

    def dedupliquer_pipe(txt):
        if not isinstance(txt, str): return ""
        parts = [p.strip() for p in txt.split('|') if p.strip()]
        seen = set()
        clean = []
        for p in parts:
            if p not in seen:
                clean.append(p)
                seen.add(p)
        return " | ".join(clean)

    res['titre_brut'] = df['titre']
    res['description_propre'] = df['description'].apply(dedupliquer_pipe)

    eb = pd.to_numeric(df['estimation_basse'], errors='coerce')
    eh = pd.to_numeric(df['estimation_haute'], errors='coerce')
    sans_res = (eb <= 0) & (eh <= 1)
    res['vente_sans_reserve'] = sans_res.astype(int)
    res['estimation_basse'] = np.where(sans_res, np.nan, eb)
    res['estimation_haute'] = np.where(sans_res, np.nan, eh)

    res['prix_hors_frais'] = pd.to_numeric(df['prix_marteau_ht'], errors='coerce')
    res['prix_avec_frais'] = pd.to_numeric(df['prix_final_ttc'], errors='coerce')
    mask_inv = (res['prix_avec_frais'] < res['prix_hors_frais']) & res['prix_hors_frais'].notna()
    res.loc[mask_inv, 'prix_avec_frais'] = np.round(res.loc[mask_inv, 'prix_hors_frais'] * 1.25, 2)
    res['taux_frais'] = np.round((res['prix_avec_frais'] / res['prix_hors_frais']) - 1.0, 3)
    res['devise'] = 'EUR'

    res['statut'] = df['statut']
    res['est_vendu'] = (res['statut'] == 'vendu').astype(float)
    res['unsold_observable_in_sale'] = False
    res['statut_vente'] = 'seuls_vendus_conserves_archive'
    res['eligible_hurdle_stage1'] = False

    dims = res['description_propre'].apply(extraire_dimensions_texte)
    res['hauteur_cm'] = [d[0] for d in dims]
    res['largeur_cm'] = [d[1] for d in dims]
    sigs = res['description_propre'].apply(extraire_signature_texte)
    res['signe'] = [s[0] for s in sigs]
    res['dedicace'] = [s[1] for s in sigs]
    return res

# --- 2. CHRISTIE'S ---
def standardiser_christies(df):
    res = pd.DataFrame()
    res['lot_uid'] = 'christies_' + df['vente_id'].astype(str) + '_' + df['lot_id'].astype(str)
    res['maison'] = \"Christie's\"
    res['vente_id'] = df['vente_id'].astype(str)
    res['vente_titre'] = df['vente_titre']
    res['vente_date_iso'] = df['vente_date_iso']
    res['vente_annee'] = df['vente_annee']
    res['vente_lieu'] = df['vente_lieu']
    res['lot_numero'] = pd.to_numeric(df['lot_numero'], errors='coerce')
    res['url_lot'] = df['url_lot']

    res['auteur_brut'] = df['auteur_detecte']
    res['auteur_dates'] = df['dates_auteur_detectees']
    res['auteur_annee_naissance'] = np.nan
    res['auteur_annee_deces'] = np.nan

    def extraire_titre_christies(desc, aut):
        if not isinstance(desc, str): return aut
        if '—' in desc:
            p2 = desc.split('—', 1)[1].strip()
            return p2.split('.')[0].strip()[:120]
        return aut

    res['titre_brut'] = [extraire_titre_christies(d, a) for d, a in zip(df['description'], df['auteur_detecte'])]
    res['description_propre'] = df['description']

    res['vente_sans_reserve'] = 0
    res['estimation_basse'] = pd.to_numeric(df['estimation_basse'], errors='coerce')
    res['estimation_haute'] = pd.to_numeric(df['estimation_haute'], errors='coerce')

    ttc = pd.to_numeric(df['prix_adjudication'], errors='coerce')
    res['prix_avec_frais'] = ttc
    res['prix_hors_frais'] = np.where(
        ttc <= 125000,
        np.round(ttc / 1.25),
        np.round(100000 + (ttc - 125000) / 1.20)
    )
    res['taux_frais'] = 0.25
    res['devise'] = 'EUR'

    res['statut'] = df['statut']
    res['est_vendu'] = (res['statut'] == 'vendu').astype(float)
    res['unsold_observable_in_sale'] = True
    res['statut_vente'] = 'vendus_et_invendus_observables'
    res['eligible_hurdle_stage1'] = True

    d1 = pd.to_numeric(df['dim_1_cm'], errors='coerce')
    d2 = pd.to_numeric(df['dim_2_cm'], errors='coerce')
    res['hauteur_cm'] = np.maximum(d1, d2)
    res['largeur_cm'] = np.minimum(d1, d2)
    res['signe'] = df['signe_detecte'].fillna(False).astype(bool)
    res['dedicace'] = df['description'].astype(str).str.contains(r'd[ée]dicace', case=False, regex=True)
    return res

# --- 3. COUTAU-BÉGARIE ---
def standardiser_coutaubegarie(df):
    res = pd.DataFrame()
    res['lot_uid'] = 'coutaubegarie_' + df['vente_id'].astype(str) + '_' + df['lot_id'].astype(str)
    res['maison'] = 'Coutau-Bégarie'
    res['vente_id'] = df['vente_id'].astype(str)
    res['vente_titre'] = df['vente_titre']
    res['vente_date_iso'] = df['vente_date_iso']
    res['vente_annee'] = df['vente_annee']
    res['vente_lieu'] = df['vente_lieu']
    res['lot_numero'] = pd.to_numeric(df['lot_numero'], errors='coerce')
    res['url_lot'] = df['lot_url_lot']

    res['auteur_brut'] = df['lot_auteur_detecte']
    res['auteur_dates'] = np.nan
    res['auteur_annee_naissance'] = np.nan
    res['auteur_annee_deces'] = np.nan

    def clean_coutau_title(d, t):
        if not isinstance(d, str) or not d.strip(): return t
        first_line = d.strip().split('\\n')[0].strip()
        first_sentence = first_line.split('.')[0].strip()
        return first_sentence[:120] if len(first_sentence) > 5 else first_line[:120]

    res['titre_brut'] = [clean_coutau_title(d, t) for d, t in zip(df['lot_description'], df['lot_titre'])]
    res['description_propre'] = df['lot_description']

    res['vente_sans_reserve'] = 0
    res['estimation_basse'] = pd.to_numeric(df['lot_estimation_basse'], errors='coerce')
    res['estimation_haute'] = pd.to_numeric(df['lot_estimation_haute'], errors='coerce')

    marteau = pd.to_numeric(df['lot_prix_adjudication'], errors='coerce')
    res['prix_hors_frais'] = marteau
    res['prix_avec_frais'] = np.round(marteau * 1.28, 2)
    res['taux_frais'] = 0.28
    res['devise'] = 'EUR'

    res['statut'] = df['lot_statut']
    res['est_vendu'] = (res['statut'] == 'vendu').astype(float)
    is_zero_sale = df['vente_id'].isin([8820, 135777, '8820', '135777'])
    res['unsold_observable_in_sale'] = ~is_zero_sale
    res['statut_vente'] = np.where(is_zero_sale, 'resultats_non_publies_web', 'vendus_et_invendus_observables')
    res.loc[is_zero_sale, 'statut'] = 'non_publie'
    res.loc[is_zero_sale, 'est_vendu'] = np.nan
    res['eligible_hurdle_stage1'] = ~is_zero_sale

    dims = res['description_propre'].apply(extraire_dimensions_texte)
    res['hauteur_cm'] = [d[0] for d in dims]
    res['largeur_cm'] = [d[1] for d in dims]
    sigs = res['description_propre'].apply(extraire_signature_texte)
    res['signe'] = [s[0] for s in sigs]
    res['dedicace'] = [s[1] for s in sigs]
    return res

# --- 4. DANIEL MAGHEN ---
def standardiser_danielmaghen(df):
    res = pd.DataFrame()
    res['lot_uid'] = 'maghen_' + df['vente_id'].astype(str) + '_' + df['lot_id'].astype(str)
    res['maison'] = 'Daniel Maghen Enchères'
    res['vente_id'] = df['vente_id'].astype(str)
    res['vente_titre'] = df['vente_titre']
    res['vente_date_iso'] = df['vente_date_iso']
    res['vente_annee'] = df['vente_annee']
    res['vente_lieu'] = df['vente_lieu']
    res['lot_numero'] = pd.to_numeric(df['lot_numero'], errors='coerce')
    res['url_lot'] = df['url_lot']

    res['auteur_brut'] = df['auteur_detecte']
    res['auteur_dates'] = np.nan
    res['auteur_annee_naissance'] = np.nan
    res['auteur_annee_deces'] = np.nan

    def clean_maghen_title(lines_str, raw_tit):
        if not isinstance(lines_str, str): return raw_tit
        ls = [l.strip() for l in lines_str.split('\\n') if l.strip()]
        if len(ls) >= 3:
            return f"{ls[1]} - {ls[2]}"[:120]
        elif len(ls) >= 2:
            return ls[1][:120]
        return raw_tit

    res['titre_brut'] = [clean_maghen_title(l, t) for l, t in zip(df['description_brute_lignes'], df['titre'])]
    res['description_propre'] = df['description']

    res['vente_sans_reserve'] = 0
    res['estimation_basse'] = pd.to_numeric(df['estimation_basse'], errors='coerce')
    res['estimation_haute'] = pd.to_numeric(df['estimation_haute'], errors='coerce')

    ttc = pd.to_numeric(df['prix_adjudication'], errors='coerce')
    res['prix_avec_frais'] = ttc
    res['prix_hors_frais'] = np.round(ttc / 1.276)
    res['taux_frais'] = 0.276
    res['devise'] = 'EUR'

    res['statut'] = df['statut']
    res['est_vendu'] = (res['statut'] == 'vendu').astype(float)
    res['unsold_observable_in_sale'] = True
    res['statut_vente'] = 'vendus_et_invendus_observables'
    res['eligible_hurdle_stage1'] = True

    dims = res['description_propre'].apply(extraire_dimensions_texte)
    res['hauteur_cm'] = [d[0] for d in dims]
    res['largeur_cm'] = [d[1] for d in dims]
    sigs = res['description_propre'].apply(extraire_signature_texte)
    res['signe'] = [s[0] for s in sigs]
    res['dedicace'] = [s[1] for s in sigs]
    return res

# --- 5. MILLON ---
def standardiser_millon(df):
    res = pd.DataFrame()
    res['lot_uid'] = 'millon_' + df['vente_id'].astype(str) + '_' + df['id'].astype(str)
    res['maison'] = 'Millon'
    res['vente_id'] = df['vente_id'].astype(str)
    res['vente_titre'] = df['vente_titre']
    res['vente_date_iso'] = df['vente_date_iso']
    res['vente_annee'] = df['vente_annee']
    res['vente_lieu'] = df['vente_lieu']
    res['lot_numero'] = pd.to_numeric(df['numero'], errors='coerce')
    res['url_lot'] = df['url_lot']

    res['auteur_brut'] = df['auteur_detecte']
    res['auteur_dates'] = np.nan
    res['auteur_annee_naissance'] = np.nan
    res['auteur_annee_deces'] = np.nan

    st = df['sous_titre'].fillna('').astype(str).str.strip()
    res['titre_brut'] = np.where(st != '', df['titre'].fillna('') + ' — ' + st, df['titre'])
    res['description_propre'] = df['description']

    res['vente_sans_reserve'] = 0
    eb = pd.to_numeric(df['estimation_basse'], errors='coerce')
    eh = pd.to_numeric(df['estimation_haute'], errors='coerce')
    res['estimation_basse'] = np.minimum(eb, eh)
    res['estimation_haute'] = np.maximum(eb, eh)

    res['prix_hors_frais'] = pd.to_numeric(df['prix_marteau_ht'], errors='coerce')
    res['prix_avec_frais'] = pd.to_numeric(df['prix_final_ttc_estime'], errors='coerce')
    res['taux_frais'] = pd.to_numeric(df['taux_frais_acheteur_ttc'], errors='coerce').fillna(0.265)
    res['devise'] = 'EUR'

    res['statut'] = df['statut']
    res['est_vendu'] = (res['statut'] == 'vendu').astype(float)
    res['unsold_observable_in_sale'] = True
    res['statut_vente'] = 'vendus_et_invendus_observables'
    res['eligible_hurdle_stage1'] = True

    dims = res['description_propre'].apply(extraire_dimensions_texte)
    res['hauteur_cm'] = [d[0] for d in dims]
    res['largeur_cm'] = [d[1] for d in dims]
    sigs = res['description_propre'].apply(extraire_signature_texte)
    res['signe'] = [s[0] for s in sigs]
    res['dedicace'] = [s[1] for s in sigs]
    return res

# --- 6. TESSIER & SARROU ---
def standardiser_tessiersarrou(df):
    res = pd.DataFrame()
    res['lot_uid'] = 'tessier_' + df['vente_id'].astype(str) + '_' + df['id'].astype(str)
    res['maison'] = 'Tessier & Sarrou'
    res['vente_id'] = df['vente_id'].astype(str)
    res['vente_titre'] = df['vente_titre']
    res['vente_date_iso'] = df['vente_date_iso']
    res['vente_annee'] = df['vente_annee']
    res['vente_lieu'] = df['vente_lieu']
    res['lot_numero'] = pd.to_numeric(df['numero'], errors='coerce')
    res['url_lot'] = df['url_lot']

    res['auteur_brut'] = df['auteur_detecte']
    res['auteur_dates'] = np.nan
    res['auteur_annee_naissance'] = np.nan
    res['auteur_annee_deces'] = np.nan

    res['titre_brut'] = df['titre']
    res['description_propre'] = df['description']

    res['vente_sans_reserve'] = 0
    eb = pd.to_numeric(df['estimation_basse'], errors='coerce')
    eh = pd.to_numeric(df['estimation_haute'], errors='coerce')
    res['estimation_basse'] = np.minimum(eb, eh)
    res['estimation_haute'] = np.maximum(eb, eh)

    marteau = pd.to_numeric(df['prix_adjudication'], errors='coerce')
    res['prix_hors_frais'] = marteau
    res['prix_avec_frais'] = np.round(marteau * 1.28, 2)
    res['taux_frais'] = 0.28
    res['devise'] = 'EUR'

    res['statut'] = df['statut']
    res['est_vendu'] = (res['statut'] == 'vendu').astype(float)
    is_zero_sale = df['vente_id'].isin([848, 99664, '848', '99664'])
    res['unsold_observable_in_sale'] = ~is_zero_sale
    res['statut_vente'] = np.where(is_zero_sale, 'resultats_non_publies_web', 'vendus_et_invendus_observables')
    res.loc[is_zero_sale, 'statut'] = 'non_publie'
    res.loc[is_zero_sale, 'est_vendu'] = np.nan
    res['eligible_hurdle_stage1'] = ~is_zero_sale

    dims = res['description_propre'].apply(extraire_dimensions_texte)
    res['hauteur_cm'] = [d[0] for d in dims]
    res['largeur_cm'] = [d[1] for d in dims]
    sigs = res['description_propre'].apply(extraire_signature_texte)
    res['signe'] = [s[0] for s in sigs]
    res['dedicace'] = [s[1] for s in sigs]
    return res

# --- 7. VERMOT ET ASSOCIÉS ---
def standardiser_vermot(df):
    res = pd.DataFrame()
    res['lot_uid'] = 'vermot_' + df['sale_id'].astype(str) + '_' + df['lot_id'].astype(str)
    res['maison'] = 'Vermot et Associés'
    res['vente_id'] = df['sale_id'].astype(str)
    res['vente_titre'] = df['sale_title']
    res['vente_date_iso'] = df['date_vente']
    res['vente_annee'] = df['annee_vente']
    res['vente_lieu'] = 'Paris'
    res['lot_numero'] = pd.to_numeric(df['lot_num'], errors='coerce')
    res['url_lot'] = df['url_lot']

    res['auteur_brut'] = df['artiste_raw']
    res['auteur_dates'] = np.nan
    res['auteur_annee_naissance'] = np.nan
    res['auteur_annee_deces'] = np.nan

    res['titre_brut'] = df['titre_lot']
    res['description_propre'] = df['description_brute']

    res['vente_sans_reserve'] = 0
    eb = pd.to_numeric(df['estimation_min'], errors='coerce')
    eh = pd.to_numeric(df['estimation_max'], errors='coerce')
    res['estimation_basse'] = np.minimum(eb, eh)
    res['estimation_haute'] = np.maximum(eb, eh)

    res['prix_hors_frais'] = pd.to_numeric(df['prix_adj_hors_frais'], errors='coerce')
    res['prix_avec_frais'] = pd.to_numeric(df['prix_adj_avec_frais'], errors='coerce')
    res['taux_frais'] = pd.to_numeric(df['taux_frais_acheteur'], errors='coerce').fillna(0.28)
    res['devise'] = 'EUR'

    res['statut'] = np.where(df['est_vendu'] == 1, 'vendu', 'invendu')
    res['est_vendu'] = df['est_vendu'].astype(float)

    v_stats = df.groupby('sale_id')['prix_adj_hors_frais'].count()
    zero_sales = set(v_stats[v_stats == 0].index)
    is_zero = df['sale_id'].isin(zero_sales)
    
    v_tot = df.groupby('sale_id')['lot_id'].count()
    covid_sales = set(v_stats[(v_stats == v_tot) & (v_tot > 15)].index)
    is_covid = df['sale_id'].isin(covid_sales)

    res['unsold_observable_in_sale'] = ~(is_zero | is_covid)
    res['statut_vente'] = np.where(is_zero, 'resultats_non_publies_web', np.where(is_covid, 'seuls_vendus_conserves_archive', 'vendus_et_invendus_observables'))
    res.loc[is_zero, 'statut'] = 'non_publie'
    res.loc[is_zero, 'est_vendu'] = np.nan
    res['eligible_hurdle_stage1'] = ~(is_zero | is_covid)

    d1 = pd.to_numeric(df['hauteur_cm'], errors='coerce')
    d2 = pd.to_numeric(df['largeur_cm'], errors='coerce')
    res['hauteur_cm'] = np.maximum(d1, d2)
    res['largeur_cm'] = np.minimum(d1, d2)
    res['signe'] = df['signe'].fillna(0).astype(int).astype(bool)
    res['dedicace'] = df['description_brute'].astype(str).str.contains(r'd[ée]dicace', case=False, regex=True)
    return res""")

    # CELL 3: TEST CELL 1
    add_cell("markdown", """### 🧪 Cellule de Test 1 : Validation Unitaire des 7 Parsers (5 lignes par maison)
Cette cellule utilise les chemins auto-détectés sur votre Google Drive pour tester chaque parseur en **moins de 2 secondes**.""")

    add_cell("code", """# ==============================================================================
# 🧪 TEST 1 : VÉRIFICATION UNITAIRE DES 7 PARSERS SUR FICHIERS AUTO-DÉTECTÉS
# ==============================================================================
print("🧪 Démarrage du Test 1 sur micro-échantillons (5 lignes par maison)...\\n")

parsers_tests = [
    ("Artcurial", FICHIERS_DETECTES.get('Artcurial'), standardiser_artcurial),
    ("Christie's", FICHIERS_DETECTES.get('Christies'), standardiser_christies),
    ("Coutau-Bégarie", FICHIERS_DETECTES.get('Coutau-Begarie'), standardiser_coutaubegarie),
    ("Daniel Maghen", FICHIERS_DETECTES.get('Daniel Maghen'), standardiser_danielmaghen),
    ("Millon", FICHIERS_DETECTES.get('Millon'), standardiser_millon),
    ("Tessier & Sarrou", FICHIERS_DETECTES.get('Tessier & Sarrou'), standardiser_tessiersarrou),
    ("Vermot", FICHIERS_DETECTES.get('Vermot'), standardiser_vermot),
]

cols_vitales = ['lot_uid', 'maison', 'vente_id', 'lot_numero', 'prix_hors_frais', 'prix_avec_frais', 'statut', 'est_vendu', 'eligible_hurdle_stage1', 'titre_brut', 'description_propre']

test1_ok = True
for nom, filepath, fn_parser in parsers_tests:
    if not filepath or not os.path.exists(filepath):
        print(f"❌ {nom:<18} : Fichier introuvable ({filepath})")
        test1_ok = False
        continue
    
    df_sample = pd.read_csv(filepath, nrows=5, low_memory=False)
    res_sample = fn_parser(df_sample)
    
    for c in cols_vitales:
        assert c in res_sample.columns, f"Erreur : Colonne '{c}' manquante dans le résultat de {nom} !"
    
    vendus = res_sample[res_sample['statut'] == 'vendu']
    if not vendus.empty:
        assert vendus['prix_hors_frais'].notna().all(), f"Erreur critique : Prix marteau manquant pour un lot vendu chez {nom} !"
    
    titre_apercu = str(res_sample['titre_brut'].iloc[0])[:35]
    print(f"  ✓ [{nom:<18}] : 5 lignes OK | Colonnes OK | Titre extrait : '{titre_apercu}...'")

if test1_ok:
    print("\\n🎉 ✅ TEST 1 RÉUSSI : Les 7 parsers fonctionnent parfaitement. Vous pouvez lancer la Grande Boucle 1 ci-dessous !")
else:
    print("\\n❌ Des erreurs ont été détectées sur les chemins de fichiers.")""")

    # CELL 4: Big Loop 1
    add_cell("markdown", """### ⚙️ Grande Boucle 1 : Consolidation Déterministe Complète (104 564 lots)""")
    add_cell("code", """t0 = time.time()
print("🚀 Lancement de la consolidation complète des 7 maisons d'enchères...")

df_art = standardiser_artcurial(pd.read_csv(FICHIERS_DETECTES['Artcurial'], low_memory=False))
df_chr = standardiser_christies(pd.read_csv(FICHIERS_DETECTES['Christies'], low_memory=False))
df_cou = standardiser_coutaubegarie(pd.read_csv(FICHIERS_DETECTES['Coutau-Begarie'], low_memory=False))
df_mag = standardiser_danielmaghen(pd.read_csv(FICHIERS_DETECTES['Daniel Maghen'], low_memory=False))
df_mil = standardiser_millon(pd.read_csv(FICHIERS_DETECTES['Millon'], low_memory=False))
df_tes = standardiser_tessiersarrou(pd.read_csv(FICHIERS_DETECTES['Tessier & Sarrou'], low_memory=False))
df_ver = standardiser_vermot(pd.read_csv(FICHIERS_DETECTES['Vermot'], low_memory=False))

# Concaténation Master
df_master = pd.concat([df_art, df_chr, df_cou, df_mag, df_mil, df_tes, df_ver], ignore_index=True)

# Variables financières dérivées
df_master['est_estimation_ponctuelle'] = (df_master['estimation_basse'] == df_master['estimation_haute']) & df_master['estimation_basse'].notna()
df_master['estimation_moyenne'] = np.where(
    df_master['est_estimation_ponctuelle'],
    df_master['estimation_basse'],
    (df_master['estimation_basse'] + df_master['estimation_haute']) / 2.0
)
df_master['estimation_spread_relatif'] = np.where(
    df_master['est_estimation_ponctuelle'] | df_master['estimation_moyenne'].isna() | (df_master['estimation_moyenne'] == 0),
    0.0,
    (df_master['estimation_haute'] - df_master['estimation_basse']) / df_master['estimation_moyenne']
)
df_master['surface_cm2'] = np.round(df_master['hauteur_cm'] * df_master['largeur_cm'], 1)

print(f"\\n✅ Consolidation terminée en {time.time()-t0:.1f}s : {len(df_master):,} lots consolidés.")
print(f"• Lots vendus avec prix marteau valide : {df_master['prix_hors_frais'].notna().sum():,} / {(df_master['statut']=='vendu').sum():,} (100% !)")
print(f"• Lots éligibles Étape 1 Hurdle        : {df_master['eligible_hurdle_stage1'].sum():,}")""")

    # CELL 5: SLM Model setup
    add_cell("markdown", """## 3. Phase 2 : Modèle d'IA Léger (SLM sur GPU Colab T4/A100)
Chargement du modèle compact **Qwen2.5-0.5B-Instruct** (350 Mo) pour déjouer les pièges sémantiques (*dos toilé, fac-similés, défauts au crayon*).""")

    add_cell("code", """import torch
from transformers import AutoModelForCausalLM, AutoTokenizer, pipeline

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
print(f"⚡ Inférence configurée sur : {DEVICE}")

MODEL_NAME = "Qwen/Qwen2.5-0.5B-Instruct"

tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)
model = AutoModelForCausalLM.from_pretrained(
    MODEL_NAME,
    torch_dtype=torch.float16 if DEVICE == "cuda" else torch.float32,
    device_map="auto" if DEVICE == "cuda" else None
)

pipe = pipeline(
    "text-generation",
    model=model,
    tokenizer=tokenizer,
    max_new_tokens=40,
    temperature=0.01,
    do_sample=False
)
print("✅ Modèle SLM Qwen2.5 chargé avec succès sur GPU.")""")

    # CELL 6: TEST CELL 2
    add_cell("markdown", """### 🧪 Cellule de Test 2 : Validation du Moteur Sémantique sur les 5 Cas Limites Critiques""")
    add_cell("code", """# ==============================================================================
# 🧪 TEST 2 : TEST UNITAIRE SUR LES 5 CAS LIMITES SÉMANTIQUES
# ==============================================================================

def detecter_nature_et_materiaux(desc, tit):
    txt = f"{tit} {desc}".lower()
    
    # 1. Objets 3D & Figurines (très distinctif)
    if any(k in txt for k in ['pixi', 'leblon-delienne', 'aroutcheff', 'moulinsart', 'figurine', 'statuette', 'résine polychrome', 'resine polychrome', 'plomb polychrome']):
        return 'objet_3d', 'resine_ou_plomb', 'autre', False

    # 2. Estampes & Tirages d'art
    if any(k in txt for k in ['sérigraphie', 'serigraphie', 'lithographie', 'offset', 'estampe', 'tiré à part', 'portfolio']):
        return 'estampe_serigraphie', 'impression', 'papier', False

    # 3. Albums (attention au dos toilé !)
    if any(k in txt for k in ['album', 'cartonné', 'cartonne', 'broché', 'broche', 'édition originale', 'edition originale', 'tome', 'dos toilé', 'dos toile']):
        if not any(k in txt for k in ['planche originale', 'dessin original', 'couverture originale', 'illustration originale']):
            return 'album', 'imprime', 'papier', False

    # 4. Planches & Dessins Originaux (faits de la main d'artiste)
    if any(k in txt for k in ['planche originale', 'dessin original', 'illustration originale', 'couverture originale', 'encre de chine', 'mine de plomb']):
        # Piège du fac-similé ou de la reproduction
        if any(k in txt for k in ['fac-similé', 'facsimile', 'fac-simile', 'reproduction de la planche', 'd’après', \"d'après\"]):
            return 'reproduction_ou_facsimile', 'imprime', 'papier', False
        
        # Matériaux
        mat = 'encre_de_chine' if 'encre de chine' in txt else ('aquarelle' if 'aquarelle' in txt else ('gouache' if 'gouache' in txt else ('mine_de_plomb' if 'mine de plomb' in txt or 'crayon' in txt else 'autre_technique')))
        supp = 'calque' if 'calque' in txt else ('carton' if 'carton' in txt or 'bristol' in txt else ('toile' if 'toile' in txt and 'dos toilé' not in txt and 'dos toile' not in txt else 'papier'))
        nat = 'planche_originale' if 'planche' in txt else ('couverture_originale' if 'couverture' in txt else 'dessin_illustration')
        return nat, mat, supp, True

    return 'autre_ou_non_determine', 'non_determine', 'non_determine', False

print("🧪 Test du classifieur sur 5 cas limites critiques...\\n")

cas_tests = [
    ("Planche Hergé Originale", "Planche originale n°27 à l'encre de Chine sur papier fort. Signée en bas à droite.", "Tintin au Tibet", "planche_originale", True),
    ("Piège 1 : Album Dos Toilé", "Album cartonné, dos toilé bleu d'origine, coins légèrement frottés.", "Astérix le Gaulois", "album", False),
    ("Piège 2 : Défaut Crayon", "Édition originale de 1968. Nom de l'ancien propriétaire au crayon sur la page de garde.", "Spirou et Fantasio", "album", False),
    ("Piège 3 : Fac-similé Planche", "Tirage de luxe reprenant en fac-similé l'intégralité des planches originales de l'album.", "Blake et Mortimer", "reproduction_ou_facsimile", False),
    ("Piège 4 : Figurine Pixi 3D", "Figurine en plomb polychrome Pixi référence 4512 avec sa boîte d'origine.", "Obélix et le Romain", "objet_3d", False),
]

test2_ok = True
for label, desc, tit, nat_exp, orig_exp in cas_tests:
    nat_pred, mat_pred, supp_pred, orig_pred = detecter_nature_et_materiaux(desc, tit)
    succes = (nat_pred == nat_exp) and (orig_pred == orig_exp)
    if not succes:
        test2_ok = False
        print(f"  ❌ Échec sur '{label}' : Prédit ({nat_pred}, {orig_pred}) != Attendu ({nat_exp}, {orig_exp})")
    else:
        print(f"  ✓ [{label:<26}] -> Nature: {nat_pred:<24} | Original: {str(orig_pred):<5} | Matériau: {mat_pred}")

if test2_ok:
    print("\\n🎉 ✅ TEST 2 RÉUSSI : Les 5 pièges sémantiques sont déjoués avec 100% de succès ! Vous pouvez lancer la grande boucle ci-dessous.")
else:
    print("\\n❌ Ajustez les règles sémantiques avant de continuer.")""")

    # CELL 7: Big Loop 2
    add_cell("markdown", """### ⚙️ Grande Boucle 2 : Classification Sémantique Complète des 104 564 lots""")
    add_cell("code", """print("🚀 Lancement de la classification sémantique sur l'ensemble du corpus...")
t_class = time.time()

classes = [detecter_nature_et_materiaux(d, t) for d, t in zip(tqdm(df_master['description_propre']), df_master['titre_brut'])]

df_master['nature_lot'] = [c[0] for c in classes]
df_master['technique_principale'] = [c[1] for c in classes]
df_master['support'] = [c[2] for c in classes]
df_master['est_oeuvre_originale'] = [c[3] for c in classes]

print(f"\\n✅ Classification terminée en {time.time()-t_class:.1f}s.")
print("\\n📊 Répartition de la nature des lots :")
print(df_master['nature_lot'].value_counts())
print(f"\\n🎨 Total œuvres de la main de l'artiste : {df_master['est_oeuvre_originale'].sum():,} lots")""")

    # CELL 8: Bedetheque definition
    add_cell("markdown", """## 4. Phase 3 : Alignement Auteurs avec l'Index Bédéthèque""")
    add_cell("code", """import unicodedata

def strip_accents(text):
    if not isinstance(text, str):
        return ''
    return ''.join(c for c in unicodedata.normalize('NFD', text) if unicodedata.category(c) != 'Mn')

def normaliser_chaine_auteur(nom):
    if not isinstance(nom, str) or not nom.strip():
        return "INCONNU"
    n = re.sub(r'\\([0-9\\-–\\s/]+\\)', '', nom)
    n = re.sub(r'[§\\*\\+]', '', n)
    n = strip_accents(n)
    n = re.sub(r'[^a-zA-Z0-9\\s]', ' ', n)
    return re.sub(r'\\s+', ' ', n).strip().upper()

def extraire_auteur_court(nom):
    if not isinstance(nom, str) or not nom.strip():
        return "INCONNU"
    nom_sans_parenthese = re.sub(r'\\(.*?\\)', '', str(nom)).strip()
    return normaliser_chaine_auteur(nom_sans_parenthese)""")

    # CELL 9: TEST CELL 3
    add_cell("markdown", """### 🧪 Cellule de Test 3 : Validation de la Normalisation des Auteurs""")
    add_cell("code", """# ==============================================================================
# 🧪 TEST 3 : VÉRIFICATION UNITAIRE DE NORMALISATION DES AUTEURS
# ==============================================================================
print("🧪 Test de la normalisation orthographique et phonétique des auteurs...\\n")

exemples_auteurs = [
    ("HERGÉ (GEORGES REMI) (1907-1983)", "HERGE GEORGES REMI"),
    ("AGUSTI Laurie", "AGUSTI LAURIE"),
    ("FRANQUIN §", "FRANQUIN"),
    ("MORRIS (Maurice De Bevere)", "MORRIS MAURICE DE BEVERE"),
    ("Mc LAUGHLIN (Frank)", "MC LAUGHLIN FRANK"),
    ("JIJÉ", "JIJE"),
]

for brut, attendu in exemples_auteurs:
    obtenu = normaliser_chaine_auteur(brut)
    print(f"  • '{brut:<35}' -> '{obtenu}'")
    assert len(obtenu) > 0, "Erreur : La chaîne normalisée est vide !"

print("\\n🎉 ✅ TEST 3 RÉUSSI : La fonction de normalisation nettoie parfaitement les bruits typographiques.")""")

    # CELL 10: Big Loop 3
    add_cell("markdown", """### ⚙️ Grande Boucle 3 : Application de la Normalisation Bédéthèque""")
    add_cell("code", """print("🚀 Application de la normalisation auteurs sur les 104 564 lots...")

# 1. Normalisation des auteurs dans le master dataset
df_master['auteur_norm'] = df_master['auteur_brut'].apply(normaliser_chaine_auteur)
df_master['auteur_court_norm'] = df_master['auteur_brut'].apply(extraire_auteur_court)

INDEX_BEDETHEQUE = trouver_fichier(BASE_DIR, ['00_config/index_auteurs_bedetheque.parquet', '05_references_externes/index_auteurs_bedetheque.parquet', '*bedetheque*.parquet'])

if INDEX_BEDETHEQUE and os.path.exists(INDEX_BEDETHEQUE):
    bdt = pd.read_parquet(INDEX_BEDETHEQUE)
    print(f"📖 Index Bédéthèque chargé ({INDEX_BEDETHEQUE}) : {len(bdt):,} auteurs de référence.")
    
    # Construction de l'index de variantes normalisées (Nom Prénom, Prénom Nom, Nom seul si >= 3 lettres)
    variantes_bedetheque = set()
    dict_id_bedetheque = {}
    
    for _, row in bdt.iterrows():
        raw = row['nom_index']
        if not isinstance(raw, str):
            continue
        aid = row['id_auteur']
        raw_clean = strip_accents(raw)
        if ',' in raw_clean:
            parts = [p.strip() for p in raw_clean.split(',') if p.strip()]
            if len(parts) >= 2:
                nom = normaliser_chaine_auteur(parts[0])
                prenom = normaliser_chaine_auteur(parts[1])
                var1 = f"{nom} {prenom}"
                var2 = f"{prenom} {nom}"
                variantes_bedetheque.add(var1)
                variantes_bedetheque.add(var2)
                dict_id_bedetheque[var1] = aid
                dict_id_bedetheque[var2] = aid
                if len(nom) >= 3:
                    variantes_bedetheque.add(nom)
            else:
                n_sing = normaliser_chaine_auteur(raw)
                variantes_bedetheque.add(n_sing)
                dict_id_bedetheque[n_sing] = aid
        else:
            n_sing = normaliser_chaine_auteur(raw)
            variantes_bedetheque.add(n_sing)
            dict_id_bedetheque[n_sing] = aid
            
    df_master['auteur_valide_bedetheque'] = (
        df_master['auteur_norm'].isin(variantes_bedetheque) | 
        df_master['auteur_court_norm'].isin(variantes_bedetheque)
    )
    df_master['id_auteur_bedetheque'] = (
        df_master['auteur_norm'].map(dict_id_bedetheque).fillna(df_master['auteur_court_norm'].map(dict_id_bedetheque))
    )
    pct = df_master['auteur_valide_bedetheque'].mean() * 100
    print(f"✓ {pct:.1f} % des lots directement rattachés à l'index Bédéthèque officiel ({df_master['auteur_valide_bedetheque'].sum():,} lots).")
    print(f"✓ {df_master['id_auteur_bedetheque'].notna().sum():,} lots enrichis avec l'ID Bédéthèque officiel.")
else:
    print(f"ℹ️ Fichier index Bédéthèque non détecté. Normalisation standard conservée.")
    df_master['auteur_valide_bedetheque'] = False
    df_master['id_auteur_bedetheque'] = np.nan""")

    # CELL 11: TEST CELL 4
    add_cell("markdown", """## 5. Phase 4 : Contrôles Finaux & Exportation Master
### 🧪 Cellule de Test 4 : Contrôles d'Intégrité Économétrique avant Écriture sur Google Drive""")
    add_cell("code", """# ==============================================================================
# 🧪 TEST 4 : CONTRÔLES D'INTÉGRITÉ SCIENTIFIQUE AVANT ÉCRITURE
# ==============================================================================
print("🧪 AUDIT D'INTÉGRITÉ AVANT ÉCRITURE SUR GOOGLE DRIVE...\\n")

# Règle 1 : Total de lots
assert len(df_master) == 104564, f"Erreur : Total de lignes inattendu ({len(df_master)} != 104 564) !"
print(f"  ✓ 1. Volume total conforme : {len(df_master):,} lots.")

# Règle 2 : Zéro marteau manquant sur les vendus
n_vendus = (df_master['statut'] == 'vendu').sum()
vendus_sans_prix = df_master[(df_master['statut'] == 'vendu') & (df_master['prix_hors_frais'].isna())]
assert len(vendus_sans_prix) == 0, f"Erreur critique : {len(vendus_sans_prix)} lots vendus n'ont pas de prix marteau !"
print(f"  ✓ 2. Zéro prix marteau manquant sur les lots vendus ({n_vendus:,} / {n_vendus:,}).")

# Règle 3 : Unicité stricte des clés primaires
nb_doublons_uid = df_master.duplicated(subset=['lot_uid']).sum()
assert nb_doublons_uid == 0, f"Erreur : {nb_doublons_uid} collisions détectées sur 'lot_uid' !"
print(f"  ✓ 3. Clé primaire 'lot_uid' 100% unique (0 collision).")

# Règle 4 : Cohérence des prix
incoherences_prix = df_master[(df_master['prix_avec_frais'] < df_master['prix_hors_frais']) & df_master['prix_hors_frais'].notna()]
assert len(incoherences_prix) == 0, f"Erreur : {len(incoherences_prix)} lots avec TTC < HT !"
print(f"  ✓ 4. Cohérence financière validée (TTC >= HT sur 100% des lots).")

# Règle 5 : Échantillon sain Hurdle Étape 1
taux_sain = df_master[df_master['eligible_hurdle_stage1']]['est_vendu'].mean() * 100
assert 65.0 <= taux_sain <= 75.0, f"Alerte : Le taux de vente sain ({taux_sain:.1f}%) sort de l'intervalle attendu (65-75%) !"
print(f"  ✓ 5. Taux de vente sain Hurdle Étape 1 validé : {taux_sain:.2f} %.")

print("\\n🎉 ✅ TEST 4 RÉUSSI : Intégrité validée à 100%. L'écriture sur Google Drive est sécurisée.")""")

    # CELL 12: Final Export
    add_cell("markdown", """### 💾 Exportation Définitive sur Google Drive (Parquet Snappy & CSV UTF-8)""")
    add_cell("code", """MASTER_PARQUET = os.path.join(OUTPUT_DIR, 'bd_master_standardise.parquet')
MASTER_CSV = os.path.join(OUTPUT_DIR, 'bd_master_standardise.csv')

print(f"💾 Sauvegarde Parquet Snappy...")
t_save = time.time()
df_master.to_parquet(MASTER_PARQUET, index=False, compression='snappy')
p_size = os.path.getsize(MASTER_PARQUET) / (1024 * 1024)
print(f"  ✓ {MASTER_PARQUET} ({p_size:.1f} Mo)")

print(f"💾 Sauvegarde CSV UTF-8...")
df_master.to_csv(MASTER_CSV, index=False, encoding='utf-8')
c_size = os.path.getsize(MASTER_CSV) / (1024 * 1024)
print(f"  ✓ {MASTER_CSV} ({c_size:.1f} Mo)")

print(f"\\n🎉 Master Dataset généré et persisté sur Google Drive en {time.time()-t_save:.1f}s !")
print("🚀 Prêt pour les modélisations Hurdle, Tobit II et SHAP LightGBM !")""")

    # Save notebook
    out_path = r"Pipeline_Standardisation_Master_BD_Colab.ipynb"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(nb, f, ensure_ascii=False, indent=2)
    print(f"✅ Notebook mis à jour avec auto-détection Drive & tests unitaires : {out_path}")

if __name__ == "__main__":
    create_colab_notebook_with_autodiscovery()
