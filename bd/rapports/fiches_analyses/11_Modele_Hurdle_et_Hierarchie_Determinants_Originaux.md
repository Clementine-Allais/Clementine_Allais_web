> **Fiche de travail.** Les effectifs et les modèles peuvent varier selon la version. Voir les [résultats et les carnets associés](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html#fiches).

# Rapport d'Analyse 11 — Modèle Hurdle en Deux Étapes, Décomposition Shapley-Owen, Prédiction Hors-Échantillon et Audit des Résidus (Œuvres Originales)

**Date :** 26 décembre 2026 *(resynchronisé sur Master v2 IPC INSEE officiel base 100 = 2015, spécification principale SANS `maison` anti-bad-control, sans `has_rich_decor` ni `has_main_hero_closeup`)*  
**Jeu de données :** `bd_master_standardise.parquet` & `planches_vision_features.parquet` (**11 027 planches propres** certifiées)  
**Notebook GitHub reproductible :** [`08_Modele_Hurdle_SHAP_et_Residus_Originaux.ipynb`](../../notebooks/02_analyses/08_Modele_Hurdle_SHAP_et_Residus_Originaux.ipynb)

---

## 1. Architecture Méthodologique (Modèle Intrinsèque SANS `maison` + Contrôles de Robustesse)

* **Spécification principale SANS `maison` :** la maison de ventes (*Christie's*, *Maghen* vs *Drouot*) est choisie *a posteriori* en fonction de la qualité intrinsèque de la pièce (*bad control*). L'exclure du modèle principal permet de mesurer l'effet pur des qualités propres de l'œuvre et la part réelle de l'expertise humaine.
* **Tests de robustesse :** chaque régression est répliquée **AVEC `maison`** (à salle égale) et **HORS *Artcurial*** ($N = 12\,656$, périmètre exact à 6 maisons de l'Étape 1).
* **Échantillon A :** $N = 30\,817$ originaux rattachés à un auteur valide (`20 239` sains Étape 1, taux `66,5 %` ; `21 628` vendus inter-auteurs ; `20 578` sur `827` auteurs en FE auteur).
* **Échantillon B Vision :** $N = 10\,320$ planches propres (`6 695` sains Étape 1, taux `65,7 %` ; `7 381` vendues sur `438` auteurs en FE auteur), incluant **strictement les 6 critères visuels validés à l'audit humain**.

---

## 2. Résultats Exactement Reproduits par `Notebook 08`

### 2.1 Modèle Hurdle — Échantillon A (`fig11a`)

![Modèle Hurdle intrinsèque sur les œuvres originales : Liquidité (Étape 1) vs Prix FE auteur sans maison (Étape 2)](../../figures/analyses/fig11a_hurdle_liquidite_vs_prix_originaux.webp)

| Déterminant *(Réf. : Planche originale, encre noire)* | **Étape 1 : Vente sans maison** *(N=20 239)* | **$p$ S1** | **Étape 2 : Prix FE sans maison** *(N=20 578, $R^2$=0,68)* | **$p$ S2** | **Contrôle AVEC maison** *($R^2$=0,74)* | **Hors Artcurial** *(N=12 656)* |
|:---|---:|---:|---:|---:|---:|---:|
| **Surestimation relative (`SurEst`, +1 ÉT)** *(N=19 150)* | **-1,39 pts** | **0,0145** | — | — | *(S1 : **-6,08 pts**, $4{,}9\times 10^{-29}$)* | — |
| **Couverture originale** *(vs Planche)* | +1,35 pts | 0,4133 | **+70,3 %** | **$2{,}92\times 10^{-19}$** | +50,3 % ($2{,}1\times 10^{-15}$) | +67,0 % |
| **Dessin / illustration** *(vs Planche)* | **-2,82 pts** | **0,0431** | **-39,1 %** | **$2{,}30\times 10^{-11}$** | -34,6 % ($1{,}6\times 10^{-11}$) | -37,3 % |
| **Surface (+1 log, $\approx \times 2{,}7$)** | +0,13 pt | 0,8605 | **+69,3 %** | **$1{,}78\times 10^{-32}$** | +51,8 % ($6{,}7\times 10^{-35}$) | +77,7 % |
| **Technique couleur** *(aquarelle/gouache)* | **+9,04 pts** | **0,0006** | **+61,5 %** | **$1{,}59\times 10^{-13}$** | +29,2 % ($6{,}4\times 10^{-7}$) | +59,6 % |
| **Œuvre signée** | **+6,18 pts** | **$1{,}02\times 10^{-9}$** | **+32,1 %** | **$1{,}49\times 10^{-6}$** | +19,1 % (0,0015) | +29,1 % |
| **Dédicace sur l'œuvre** | +4,17 pts | 0,0571 | **-36,4 %** | **$2{,}17\times 10^{-7}$** | -27,2 % (0,0002) | -42,9 % |
| **Fraîcheur d'apparition (`log_delai`)** | +0,34 pt | 0,3265 | **+3,6 %** | **$2{,}77\times 10^{-5}$** | +3,3 % ($5{,}2\times 10^{-7}$) | +2,1 % |
| **Notoriété BDGest (`log abonnés`)** | **+2,44 pts** | **$1{,}48\times 10^{-9}$** | *(inter : +21,2 %, $7{,}7\times 10^{-10}$)* | — | — | — |
| **Auteur Hall of Fame BDGest** | -2,71 pts | 0,3187 | *(inter : +169,0 %, $1{,}8\times 10^{-5}$)* | — | — | — |
| **Auteur décédé à la vente** | **+7,15 pts** | **$6{,}02\times 10^{-7}$** | *(inter : +35,1 %, 0,0081)* | — | — | — |

* **Diagnostic descriptif du tri des maisons (non causal, vs Vermot à auteur égal) :** *Christie's* $\times 8{,}4$ ($p=1{,}0\times 10^{-113}$), *Daniel Maghen* $\times 6{,}9$ ($p=6{,}2\times 10^{-161}$), *Artcurial* $\times 3{,}7$ ($p=1{,}2\times 10^{-83}$), *Millon* $\times 2{,}4$, *Tessier & Sarrou* $\times 2{,}0$, *Coutau-Bégarie* $\times 1{,}9$. L'ajout des maisons capte **+6,1 pts** de $R^2$ sur l'Échantillon A (`67,8 % → 73,8 %`) et **+3,0 pts** sur l'Échantillon B (`76,7 % → 79,8 %`).

### 2.2 Décomposition Shapley-Owen & Prédiction Hors-Échantillon `2023–2026` (`fig11b`)

![Décomposition exacte Shapley-Owen sans maison et importance prédictive 2023–2026](../../figures/analyses/fig11b_decomposition_variance_et_shap_originaux.webp)

| Bloc de déterminants *(Shapley-Owen SANS maison)* | **Échantillon A : Tous originaux** *(N=20 578, $R^2$=67,8 %)* | *Part du $R^2$* | **Échantillon B : Planches + Vision** *(N=7 381, $R^2$=76,7 %)* | *Part du $R^2$* |
|:---|---:|---:|---:|---:|
| **1. Identité de l'auteur (FE)** | **52,89 %** | 78,0 % | **67,12 %** | 87,5 % |
| **2. Matérialité, Support & Format** | **9,63 %** | 14,2 % | **4,24 %** | 5,5 % |
| **3. Année (conjoncture)** | **4,44 %** | 6,5 % | **3,42 %** | 4,5 % |
| **4. Contenu visuel interne (6 critères validés)** | *(non observé)* | — | **1,37 %** | 1,8 % |
| **5. Rareté dynamique & Décès** | **0,81 %** | 1,2 % | **0,59 %** | 0,8 % |
| **6. Part inexpliquée (`1 − R²`, expertise)** | **32,22 %** | — | **23,27 %** | — |

* **Prédiction hors-échantillon `2023–2026` (`GradientBoosting`, entraîné sur `2000–2022`) :**
  * **SANS maison (honnête, sans lire le verdict préalable de la salle) :** Prix ($N_{\text{test}}=5\,191$) : **$R^2 = 0{,}439$**, $\text{MAE}(\ln P) = 0{,}993$, **erreur médiane = `75,1 %`** ; Liquidité ($N_{\text{test}}=7\,318$) : **ROC-AUC = `0,591`**, Brier = `0,234`.
  * **AVEC maison (comparaison) :** Prix : $R^2 = 0{,}554$, erreur médiane = `66,8 %` ; Liquidité : ROC-AUC = `0,640`.

### 2.3 Audit Concret du Résidu Inexpliqué (Modèle complet SANS `maison`, $\sigma_B = 0{,}767$ log)

| Type | Auteur & Œuvre *(Maison, Année)* | Prix réel 2025 | Prix prédit | Ratio | Cause qualitative (notice) |
|:---|:---|---:|---:|---:|:---|
| **Positif (+)** | **A. Uderzo** — *Astérix et les Normands*, pl. 2 (*Vermot, 2016*) | **289 758 €** | 11 238 € | **$\times 25{,}8$** | Planche autographe âge d'or (1966) |
| **Positif (+)** | **Hergé** — *On a marché sur la Lune*, pl. 26 (*Artcurial, 2016*) | **1 509 159 €** | 59 308 € | **$\times 25{,}5$** | Scène mythique (marche lunaire, 1954) |
| **Positif (+)** | **Derib** — *Buddy Longway : Chinook* (*Millon, 2025*) | **36 000 €** | 1 770 € | **$\times 20{,}3$** | Couverture du Tome 1 fondateur (1974) |
| **Positif (+)** | **Hergé** — *Le Sceptre d'Ottokar*, double pl. (*Artcurial, 2016*) | **990 008 €** | 60 568 € | **$\times 16{,}4$** | Double planche finale d'avant-guerre |
| **Positif (+)** | **A. Uderzo** — *Les Lauriers de César*, pl. 43 (*Tessier, 2025*) | **332 800 €** | 21 889 € | **$\times 15{,}2$** | Grande planche autographe (1972) |
| **Négatif (-)** | **Peyo (Studios)** — *Benoît Brisefer*, signé « Eric » (*Millon, 2026*) | **139 €** | 16 450 € | **$\times 0{,}01$** | Planche de studio (Éric Closter) |
| **Négatif (-)** | **J. Graton** — *Trois enfants contre les peaux-rouges* (*Artcurial, 2024*) | **303 €** | 9 198 € | **$\times 0{,}03$** | Récit de jeunesse hors *Michel Vaillant* |
| **Négatif (-)** | **A. Uderzo** — *Sa Majesté mon mari* (*Tessier, 2005*) | **275 €** | 7 061 € | **$\times 0{,}04$** | Strip de presse féminine hors *Astérix* |
| **Négatif (-)** | **A. Uderzo (Studios Idéfix)** — planche promo (*Vermot, 2014*) | **605 €** | 13 882 € | **$\times 0{,}04$** | Travail de studio non autographe |
