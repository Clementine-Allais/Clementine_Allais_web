> **Archive de travail.** Ce document décrit une étape de l’enquête. Pour les résultats mis à jour, voir les [carnets d’analyse](https://clementine-allais.github.io/Clementine_Allais_web/bd/#notebooks).

# Audit Forensique Complet — Vérification de Chaque Statistique contre les Notebooks et la Base Master v2

**Date de l'audit :** 26 décembre 2026  
**Périmètre audité :**
* Tous les livrables de partage (`rapports/livrables_partage/`) : `Partie_II_Formation_Valeur_Originaux.tex`, `Annexe_Methodologique_Corpus_et_Variables.tex`, `NOTE_AJOUTS_ET_REFLEXIONS_PARTIE_1_CLEMENTINE.md`, `RAPPORT_METHODOLOGIQUE_CONSTRUCTION_DATASET_BD.md`, `SYNTHESE_POUR_CLEMENTINE_POINT_DETAPE.md`.
* Les 12 fiches d'analyses (`rapports/fiches_analyses/01` à `11` + `10b`).
* Confrontation directe avec les **9 notebooks exécutés** (`notebooks/02_analyses/01a` à `08`), les **scripts legacy** (`scripts/analysis_legacy/`) et un **recalcul indépendant** sur `bd_master_standardise.parquet`, `planches_vision_features.parquet` et `validation_humaine_gold_standard.csv`.

---

## 1. Verdict Général (Sans Concession)

1. **Aucun chiffre n'a été inventé.** 100 % des statistiques figurant dans les rapports proviennent d'un calcul réel exécuté sur vos données (reproduit et tracé ci-dessous).
2. **En revanche, l'audit révèle 8 vrais défauts de traçabilité, d'harmonisation ou de rigueur entre les rapports et les notebooks** :
   * Lors de la création des notebooks GitHub propres (`04`, `05`, `06`, `07`), plusieurs seuils d'échantillonnage ou formules ont légèrement divergé des scripts legacy (`scripts/analysis_legacy/`) dont venaient les chiffres cités dans `Partie II` et les fiches.
   * Une variable Vision **non auditée à la main** (`has_main_hero_closeup`) a été rangée à tort parmi les « critères validés » dans `Partie II` (Tableau 3) et `Annexe A.4`.
   * Deux petites anomalies méthodologiques ont été détectées dans les données/formules : un mélange `right=False`/`right=True` dans la légende du Tableau 2, un diviseur `3,25 ans` approximatif pour annualiser `2023–2026`, et le décalage `2015 = 99,0` dans `ipc_france_base2015`.

---

## 2. Matrice de Traçabilité Complète : Partie II & Annexe vs Notebooks et Données Brutes

Légende :
* **✅ EXACT & NOTEBOOK** : identique au chiffre près dans le rapport, le notebook exécuté et le recalcul direct sur le Parquet.
* **🟡 VRAI CALCUL MAIS ÉCART SCRIPT LEGACY / NOTEBOOK** : chiffre réel calculé sur le Parquet par un script `scripts/analysis_legacy/`, mais différent du notebook actuel (cause exacte identifiée).
* **❌ ERREUR / INEXACTITUDE À CORRIGER** : erreur de légende, variable non auditée présentée comme validée, ou formule approximative.

### Bloc A — Corpus global, maisons, typologie & 62 variables (`Partie II` II.1 + `Annexe` A.1–A.3 & A.6)

| Statistique citée dans les rapports | Recalcul direct Parquet | Notebook correspondant | Statut & diagnostic exact |
| :--- | :--- | :--- | :--- |
| `104 564` lots, `289` vacations, `2000–2026`, `62` colonnes | `104 564`, `289`, `2000–2026`, `62` | `NB 01a` (C2), `NB 04` (C1) | **✅ EXACT & NOTEBOOK** |
| `73 858` vendus, `21 354` invendus, `9 352` non publiés | `73 858`, `21 354`, `9 352` | `NB 01a`, `NB 02` (C1) | **✅ EXACT & NOTEBOOK** |
| `73 666` lots `eligible_hurdle_stage1` (`70,4 %`) | `73 666` (`70,45 %`) | `NB 02` (C1) | **✅ EXACT & NOTEBOOK** |
| Table A.1 : effectifs, périodes, vendus, invendus et `% élig.` des 7 maisons | 7/7 maisons exactes au lot près | `NB 01a`, `NB 01b`, `NB 04` (C11) | **✅ EXACT & NOTEBOOK** |
| Table A.2 : 10 catégories `nature_lot` (`34 791` originaux = `33,3 %`, `720` repros, `33 643` albums…) | 10/10 catégories exactes au lot près | `NB 01a` (C23), `NB 02` (C3), `NB 04` (C1) | **✅ EXACT & NOTEBOOK** |
| Table A.4 : types & `%` remplissage des **62 variables** | **62/62 exacts** au dixième près | Vérification directe Parquet | **✅ EXACT** |
| `77 743` auteurs validés (`74,3 %`), `30 817` originaux (`88,6 %`), `92,2 %` planches | `77 743` (`74,35 %`), `30 817` (`88,58 %`), `92,2 %` | `NB 08` (C1) | **✅ EXACT & NOTEBOOK** |
| Originaux Table 2 (Partie A & C) : `24 068` vendus, `109,5 M€`, méd. `652 €` (`240–2 459`), moy. `4 548 €`, taux `66,2 %`, planches `732 €`, dessins `492 €`, couv. `1 585 €`, signé `54,8 %`, dédicacé `4,3 %`, encre `85,4 %`, aquarelle/gouache `3,5 %`, tome `5 977` (`17,2 %`, méd. 4), décédé `45,7 %`, HoF `19,3 %` | **100 % exact** sur chaque chiffre | `NB 04` (C3), `NB 08` (C1) + Parquet | **✅ EXACT** |
| **Table 2 (Partie B) — 4 formats de planches** (`2 483 / 347 €`, `5 204 / 607 €`, `6 354 / 971 €`, `2 398 / 1 211 €`) **vs légende `H = 650,35, p = 1,22e-140`** | `[a, b)` (`right=False`) donne `2 483 / 347 €` mais **`H = 628,89, p = 5,50e-136`** ; `(a, b]` (`right=True`) donne `2 544 / 344 €` et **`H = 650,35, p = 1,22e-140`** | `NB 04` (C3) utilise `right=True` (`2 544 / 344 €`, `H = 650,35`) | **❌ MÉLANGE DE BORNES** : Table 2 a pris les lignes de `right=False` (`code_10b`) mais le test KW de `right=True` (`NB 04`). À harmoniser sur `NB 04`. |
| **Annexe A.3 — `% numero_tome`** (`16 458` lots ; `41,2 %` albums, `25,1 %` planches, `29,1 %` couv.) | Exact **hors `multi_tomes`** (`41,23 %`, `25,14 %`, `29,06 %`) ; sur total brut : `31,2 %`, `24,1 %`, `28,3 %` | Script `enrichir_numero_tome.py` | **🟡 PRÉCISION MANQUANTE** : ajouter explicitement « hors lots multi-tomes » dans l'Annexe A.3. |
| **IPC 2025 (`ipc_france_base2015`)** | `2015 = 99,0`, `2025 = 120,0` (officiel INSEE : `100,00` et `120,95`) | `NB 03` + Parquet | **❌ DÉCALAGE D'ÉCHELLE (−1 %)** : impact ratio réel `~0,2 %`, impact régressions FE `0,0 %`, mais à recaler sur l'INSEE exact. |

---

### Bloc B — Cycle macroéconomique, Albums EO, Double étau & Invendus (`Partie II` II.1)

| Statistique citée dans `Partie II` | Recalcul direct / Source exacte | Notebook correspondant | Statut & diagnostic exact |
| :--- | :--- | :--- | :--- |
| CA réel `2014 = 15,8 M€`, `2016 = 15,5 M€` | `15,77 M€` (2014), `15,45 M€` (2016) | `NB 03` (graphique 01) | **✅ EXACT** |
| Indice hédonique Originaux (`138` en 2014, `~170` en 2015–18, `196` en 2022, `133` en 2025 ; `N = 18 051, R² = 0,70`) & Albums EO (`75` en 2014, `53` en 2019, `81` en 2025 ; `N = 8 988, R² = 0,37`) | Identique au dixième près | **`NB 03` (C5)** | **✅ EXACT & NOTEBOOK** |
| Albums : part CA `30 % → 9 %`, taux vente `91 % → 67 %`, invendus globaux `24,5 %` vs `33,8 %` originaux | `29,9 % → 9,3 %`, `90,6 % → 67,1 %`, `24,48 %` vs `33,82 %` | Parquet + `NB 03` | **✅ EXACT** |
| *Blueberry* EO hors neufs (`238 € → 115 €`, `−52 %`, `p < 0,001`) & *Espadon* (`650 € → 313 €`, `−52 %`, `p = 0,007`) | Exact sur `[EO + hors_neuf]` : `238 → 115` (`−51,7 %`, `p = 5,05e-5`) et `650 → 313` (`−51,8 %`, `p = 6,99e-3`) | **Absent de `NB 03`** (calculé dans `calcul_pvalues_tous_rapports.py` / `Fiche 04`) | **🟡 VRAI CALCUL, MANQUE DANS `NB 03`** (et sensible au filtre `not_lot` sur *Espadon* : `n=26 vs 11, p=0,25` si on retire aussi les lots multiples). |
| Double étau taux d'invendus & médianes (`< 300 €` : `32,8 % → 39,7 %`, hors Vermot `p = 1,72e-5`, méd. `171 € → 118 €` ; `≥ 10 k€` : `14,7 % → 20,1 %`, `p = 0,07 / 0,05`, méd. `17 442 € → 25 556 €`) | 100 % exact | **`NB 05` (C11)** | **✅ EXACT & NOTEBOOK** |
| **Double étau volumes annuels** (`518 → 1 292 / an` ; `144 → 82 / an`) | `2015–2022` : `4 146 / 8 = 518,2` et `1 153 / 8 = 144,1` (EXACT). Pour `2023–2026` (`4 154` et `272`), `code_05_a_08` (L257) a divisé par **`3,25` ans** alors que la date max réelle du corpus est `2026-09-28` (`3,74 ans`) ! En années pleines `2023–2025` (3 ans) : `1 113 / an` et `85 / an`. | **Absent de `NB 05`** (issu de `code_05_a_08` L257) | **❌ DIVISEUR 2023–2026 APPROXIMATIF** : remplacer par la comparaison propre en **années pleines `2023–2025`** (`518 → 1 113 / an`, ×2,1 ; `144 → 85 / an`, −41 %). |
| **Invendus recyclés & vacations** (`2 324` lots, `99,7 %`, `175` vacations) | `NB 02` (C8 & C11) donne **`2 344` lots**, **`99,4 %`** même maison, **`230 j` (7,6 mois)** et **`173` vacations** (`méd. 72,6 %`) | **`NB 02` (C8, C11)** diverge légèrement de `generer_toutes_figures_rapports.py` (`2 324`, `175`) | **🟡 ÉCART SCRIPT LEGACY / `NB 02`** : aligner `Partie II` & `Fiche 03` sur `NB 02` (`2 344`, `99,4 %`, `173` vacations). |

---

### Bloc C — Rareté vivants, Effet Mort, Numéro de tome & Monographie *Thorgal* (`Partie II` II.2)

| Statistique citée dans `Partie II` | Recalcul / Source exacte | Notebook correspondant | Statut & diagnostic exact |
| :--- | :--- | :--- | :--- |
| **Fraîcheur auteurs vivants** (`+31 %` sur `7 096` lots / `275` aut., `p < 0,001`) | Vrai calcul de `generer_toutes_figures_rapports.py` (L330–333 : délai entre **dates de vente distinctes**) | **`NB 05` (C7)** donne **`+15,0 %`** (`N = 5 077`, `301` aut., `p = 0,0007`) à cause d'un bug de raccourci `groupby.diff()` qui supprime les lots multiples d'une même vacation ! | **🟡 DÉSACCORD `NB 05` vs `Partie II` / `Fiche 06`** : corriger la formule de `NB 05` C7 (dates de vente distinctes, comme `NB 08`) pour réconcilier à 100 %. |
| **Horizon d'âge auteurs vivants** (`+1,3 %/an`, `11 370` lots, `1 125` aut., `+71 %` chez `≥ 75 ans`) | `generer_toutes_figures_rapports.py` (`+1,30 %/an`, `p = 0,00048`) | **`NB 05` (C7)** donne **`+1,28 %/an`** (`N = 11 415`, `1 131` aut., `p = 0,0007`), mais n'affiche pas la tranche `≥ 75 ans` | **🟡 ÉCART MINEUR DE FILTRE** (`11 370` vs `11 415`) : aligner `Partie II` et `NB 05`. |
| **Effet Mort** (`91` auteurs / `4 777` lots : `−3,3 %`, Grands `+22 %` `p=0,002` ; note `129` aut. : `−2,8 %`, Grands `+13,6 %` `p=0,05`) | `91` aut. ($\ge 2$ av. & $\ge 2$ ap.) vient de `generer_toutes_figures_rapports.py` (`fig05`) ; `129` aut. ($\ge 1$ av. & $\ge 1$ ap.) vient de `NB 05` (C5) | **`NB 05` (C5)** n'affiche QUE `129` auteurs (pas les `91` de `fig05` ni les cas `Cance/Serres/Cassini`!) | **🟡 DOUBLE SEUIL NON REPRODUIT DANS `NB 05`** : afficher les deux seuils (`91` stricts + `129` élargis + les cas *Cance/Serres/Cassini*) dans `NB 05`. |
| **Numéro de tome global** : Albums EO (`4 512`, `T.1 +63,5 %`, `T.21+ −67,5 %`) & Planches (`3 341`, `301` aut., `T.2–3 −15,0 % p=0,008`, `T.21+ −21,8 % p=0,035`) | Identique au dixième près | **`NB 05` (C3)** | **✅ EXACT & NOTEBOOK** |
| **Monographie *Thorgal*** (`311` lots, `1,24 M€`, `97 %` CA Rosinski, spin-offs `−93,9 %`, `58` planches, coupure T.12 `−55,6 %`, `p_perm = 0,0020`, contre-test T.9–16 `p = 0,786`, stabilisation 2022–26 `p = 0,650`) | 100 % exact | **`NB 07` (C1, C3, C5, C7)** | **✅ EXACT & NOTEBOOK** *(seuls les médians bruts `13 030 / 16 252 / 21 786 / 19 162 / 12 089 €` et part `64 % → 33 %` sont dans `code_10` et à ajouter dans `NB 07` pour traçabilité 100 %).* |

---

### Bloc D — Vision par ordinateur & Audit humain (`Partie II` II.3 + `Annexe` A.4)

| Statistique citée dans `Partie II` & `Annexe` | Recalcul / Source exacte | Notebook correspondant | Statut & diagnostic exact |
| :--- | :--- | :--- | :--- |
| `15 044` traitées, **`11 027` planches propres** (5 maisons exactes), `36` auditées propres (`14` Coutau-Bégarie exclues), `ρ = +0,834`, `κ Femme = 0,774`, `κ Couleur = 0,722`, `κ Bulles = 0,591`, `κ Glamour = 0,453`, `κ Décor = 0,106` | 100 % exact (`κ tableau = 0,015` dans `NB 06` vs `0,010` dans `Annexe` : micro-arrondi) | **`NB 06` (C1, C3)** | **✅ EXACT & NOTEBOOK** |
| **Tableau 3 (`Partie II` II.3) & Synergie `Couleur × Glamour`** (`N = 6 910` / `306` aut. : Glamour `+15,1 %`, Femme `+11,3 %`, Bulles `−8,7 %`, Synergie `+27 % p=0,015`, `62` lots / `30` aut.) | Provient de `scripts/analysis_legacy/code_09_analyse_vision_planches.py` (seuil $\ge 5$ planches/auteur, **incluant encore `has_rich_decor` et `has_main_hero_closeup` dans la régression !**) | **`NB 06` (C5, C7)** utilise $\ge 3$ lots/auteur (`N = 7 653`, `477` aut., synergie `+21,5 % p=0,0504`) ; **`NB 08` (C5)** utilise `N = 7 381`, `438` aut. SANS `has_rich_decor` ni `hero` (synergie `+28,3 % p=0,0129`) | **🟡 TROIS ÉCHANTILLONS DIFFÉRENTS (`6 910` vs `7 653` vs `7 381`)** + `NB 06` inclut encore `has_rich_decor` ! Il faut unifier `NB 06` et `Partie II` Tableau 3 sur **un seul modèle propre sans `has_rich_decor` et sans `hero`**. |
| **`Gros plan du héros principal` (`+0,3 %`, `p = 0,935`)** dans Tableau 3 et Annexe A.4 (« variables validées ») | Jamais annoté dans `validation_humaine_gold_standard.csv` (9 colonnes seulement) | `code_09` & `NB 06` (C5) | **❌ INEXACTITUDE MÉTHODOLOGIQUE** : à retirer des variables « validées » dans `Partie II` Tableau 3 et à séparer proprement dans `Annexe A.4`. |

---

### Bloc E — Modèle Hurdle, Shapley-Owen, Prédiction 2023–2026 & Résidus (`Partie II` II.4 & `Fiche 11`)

| Statistique citée dans `Partie II` II.4 & `Fiche 11` | Recalcul / Source exacte | Notebook correspondant | Statut & diagnostic exact |
| :--- | :--- | :--- | :--- |
| **100 % de Table 4, Table 5, `fig11a`, `fig11b`, Shapley-Owen (`40,7 % / 25,2 % / 7,3 % / 0,7 % / 26,2 %` et Vision `1,04 %`), GBR OOS (`R² = 0,551`, erreur méd. `67,6 %`, AUC `0,632`)** | **100,0 % IDENTIQUE AU CHIFFRE PRÈS** (re-exécuté après correctif `imprime` et sans `has_rich_decor`) | **`NB 08` (C1, C3, C5, C7, C9)** | **✅ 100 % EXACT & SYNCHRONISÉ AVEC `NB 08`** *(sous réserve de votre arbitrage sur le retrait éventuel de la variable `maison`, Session 70).* |

---

## 3. État de Cohérence des 12 Fiches d'Analyses et Autres Livrables

| Fichier | Statut | Points précis à noter / nettoyer |
| :--- | :---: | :--- |
| [`11_Modele_Hurdle_et_Hierarchie_Determinants_Originaux.md`](../fiches_analyses/11_Modele_Hurdle_et_Hierarchie_Determinants_Originaux.md) | **✅ PROPRE** | 100 % synchronisé avec `NB 08`. |
| [`10_Monographie_Thorgal_Supports_Cycle_et_Maturite_Rosinski.md`](../fiches_analyses/10_Monographie_Thorgal_Supports_Cycle_et_Maturite_Rosinski.md) | **✅ PROPRE** | Cohérent avec `NB 07` et `code_10`. |
| [`10b_Tests_Descriptifs_Partie1_Formats_Reprises_Concentration_Piette.md`](../fiches_analyses/10b_Tests_Descriptifs_Partie1_Formats_Reprises_Concentration_Piette.md) | **🟡 MINEUR** | Utilise `right=False` sur les 4 formats alors que `NB 04` utilise `right=True` (écart `347 €` vs `344 €`). |
| [`01_Effet_Numero_Tome_et_Courbe_Cloche_Thorgal.md`](../fiches_analyses/01_Effet_Numero_Tome_et_Courbe_Cloche_Thorgal.md) | **🟡 ANCIEN** | Rédigée avant `auteurs v2` (`N=2 869` planches vs `3 341` dans `NB 05` ; `16 643` lots avant audit 50 vs `16 458` final). |
| [`02_Audit_Categories_ParaBD_et_Doublons_Christies_Maghen.md`](../fiches_analyses/02_Audit_Categories_ParaBD_et_Doublons_Christies_Maghen.md) | **✅ PROPRE** | L'occurrence `1 974` est normale (c'est le chiffre *avant* audit, comparé à `720` *après*). |
| [`03_Sort_des_Invendus_et_Normes_de_Reussite_Vacations.md`](../fiches_analyses/03_Sort_des_Invendus_et_Normes_de_Reussite_Vacations.md) | **🟡 MINEUR** | Cite `2 324` invendus et `175` vacations (`generer_toutes_figures`) vs `2 344` et `173` dans `NB 02`. |
| [`04_Cycle_Marche_Pic_2012_2014_et_Declin_Albums_EO.md`](../fiches_analyses/04_Cycle_Marche_Pic_2012_2014_et_Declin_Albums_EO.md) | **🟡 MINEUR** | Chiffres vrais (`Blueberry 238 → 115 €`, `Espadon 650 → 313 €`), mais calculés par script legacy absent de `NB 03`. |
| [`05_Effet_Mort_Auteur_et_Inondation_Successorale.md`](../fiches_analyses/05_Effet_Mort_Auteur_et_Inondation_Successorale.md) | **🟡 SEUIL** | Utilise `91` switchers (`≥2` av./ap.) alors que `NB 05` affiche `129` (`≥1` av./ap.). |
| [`06_Rarete_Dessinateurs_Vivants_et_Strategie_Estimation.md`](../fiches_analyses/06_Rarete_Dessinateurs_Vivants_et_Strategie_Estimation.md) | **🟡 FORMULE** | Cite `+31,2 %` (`7 096` lots, dates distinctes) alors que `NB 05` C7 donne `+15,0 %` (`5 077`, bug `diff()`). |
| [`07_Ventes_Repetees_et_Decote_Reventes_Rapides.md`](../fiches_analyses/07_Ventes_Repetees_et_Decote_Reventes_Rapides.md) | **🟡 ARCHIVE** | Contient le test exploratoire texte+dimensions (`64,3 %`), déjà écarté de `Partie II`. Cohérent avec `NB 05` C9. |
| [`08_Barometre_Souffrance_Marche_par_Gamme_et_Problematique.md`](../fiches_analyses/08_Barometre_Souffrance_Marche_par_Gamme_et_Problematique.md) | **❌ DIVISEUR** | Taux d'invendus 100 % exacts (`NB 05` C11), mais flux annualisés `2023–2026` divisés par `3,25` au lieu des 3 années pleines `2023–2025`. |
| [`09_Analyse_Vision_Planches_Originales.md`](../fiches_analyses/09_Analyse_Vision_Planches_Originales.md) | **❌ OBSOLÈTE** | Contient encore `has_rich_decor` et `has_main_hero_closeup` dans les conclusions et utilise `N=6 910` (`code_09`) au lieu de `NB 06`. |
| `SYNTHESE_POUR_CLEMENTINE_POINT_DETAPE.md` (document antérieur) | **❌ ARCHIVE OBSOLÈTE** | Synthèse intermédiaire du 13/12 contenant encore `has_rich_decor` et `64,3 %` reventes rapides — **ne plus envoyer à Clémentine** (remplacée par `Partie II` + `Annexe` + `Note Partie I`). |
| [`NOTE_AJOUTS_ET_REFLEXIONS_PARTIE_1_CLEMENTINE.md`](NOTE_AJOUTS_ET_REFLEXIONS_PARTIE_1_CLEMENTINE.md) | **✅ QUASI PROPRE** | Seul micro-décalage : `right=False` (`347 €`) vs `NB 04` (`344 €`). Tous les autres chiffres (Gini `0,956`, Top 5/10/20, reprises `-87% à -94%`, Schuiten/Pratt, 7 maisons) sont 100 % identiques à `NB 04`. |
| `RAPPORT_METHODOLOGIQUE_CONSTRUCTION_DATASET_BD.md` (document antérieur) | **🟡 ANCIEN** | Document historique remplacé par `Annexe_Methodologique_Corpus_et_Variables.pdf`. |
