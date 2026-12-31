> **Fiche de travail.** Les effectifs et les modèles peuvent varier selon la version. Voir les [résultats et les carnets associés](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html#fiches).

> **Note de réconciliation (26/12/2026) :** les chiffres définitifs de référence (dates de vente distinctes sur l'IPC officiel INSEE) figurent dans [`05_Effet_Tome_Deces_Rarete_Reventes_et_Souffrance_Gamme.ipynb`](../../notebooks/02_analyses/05_Effet_Tome_Deces_Rarete_Reventes_et_Souffrance_Gamme.ipynb) cellule 7 (Fraîcheur `N = 9 401`, `+19,2 %`, $p=2{,}14\times 10^{-6}$ ; Âge `N = 11 415`, `+1,28 %/an`, `75+` `+66,4 %`).

# Rapport d'Analyse 06 — Rareté des Dessinateurs Vivants et Stratégie Économétrique face au Biais d'Estimation

**Date :** 13 décembre 2026 *(ré-exécuté sur le **Master v2** après refonte auteurs Bédéthèque et correction de `auteur_decede_au_moment_vente`)*  
**Jeu de données :** `bd_master_standardise.parquet` (**œuvres originales vendues d'auteurs vivants**, Master v2 : **7 096 lots / 275 auteurs** pour la fraîcheur ; **11 370 lots / 1 125 auteurs** pour l'horizon d'âge)  
**Programmes associés :** [`rapports_analyses/generer_toutes_figures_rapports.py`](../../scripts/03_figures_rapport/generer_toutes_figures_rapports.py) *(fonction `make_fig06`)* & [`rapports_analyses/code_05_a_08_analyses_avancees.py`](../../scripts/analysis_legacy/code_05_a_08_analyses_avancees.py) *(Section 06)*

---

## 1. L'Idée et les Deux Problèmes Économétriques Résolus

1. **Mesurer la rareté des dessinateurs vivants sans piège d'endogénéité :** compter naïvement le volume total de lots vendus par auteur confond abondance et célébrité (les stars comme *Bilal* ou *Gibrat* passent souvent en vente ET atteignent des prix élevés).
2. **Neutraliser le biais d'estimation souligné par Florian Bourguet (« l'estimation ne veut pas dire grand-chose ») :** l'estimation de catalogue mélange la valeur intrinsèque de l'œuvre et la stratégie commerciale du vendeur/expert (prix d'appel bas vs réserve gourmande).

---

## 2. Cheminement Méthodologique

### 2.1 Les quatre approches complémentaires de la rareté des vivants
1. **Fraîcheur de réapparition intra-auteur (`log_delai_jours`) :** délai écoulé depuis la dernière date de vente distincte du **même auteur vivant**, estimé en effets fixes auteur + année + maison + nature + surface (SE clusterisées).
2. **Horizon de carrière (`age`) :** effet de l'âge du dessinateur vivant à notoriété BDGest (`log_abo`) et volume d'albums publiés (`log_alb`) constants.
3. **Rareté sélective intra-œuvre :** captée par `nature_lot` (couvertures), `tranche_tome` (âge d'or) et technique.
4. **Rareté invisible hors-enchères (limite structurelle) :** rétention totale d'atelier (ex. *François Bourgeon* = **0 planche** en 26 ans), dessin numérique, ou canal galerie exclusif.

### 2.2 Architecture économétrique de la parade au biais d'estimation (Modèle Hurdle)

```mermaid
flowchart TD
    E["Problème : l'estimation brute mélange<br/>Valeur intrinsèque + Stratégie du vendeur"]
    S1["ÉTAPE 1 : Probabilité de vente (Probit)<br/>sur eligible_hurdle_stage1 == True"]
    S2["ÉTAPE 2 : Niveau de prix (MCO FE Auteur)<br/>sur ln(prix_reel_2025)"]
    P1["Probit 1 (sans estimation)<br/>Déterminants intrinsèques purs de liquidité"]
    P2["Probit 2 (avec résidu SurEst + spread)<br/>SurEst = ln(Est. Basse) - ln(Est. normale prédite)<br/>Isole l'agressivité pure du prix d'appel"]
    M1["Spec A (principale, sans estimation)<br/>Effets ceteris paribus des attributs intrinsèques"]
    M2["Spec B (complémentaire, avec estimation)<br/>Mesure la 'surprise d'enchère' en salle"]

    E --> S1
    E --> S2
    S1 --> P1
    S1 --> P2
    S2 --> M1
    S2 --> M2

    style P2 fill:#1F4E79,stroke:#154360,color:#fff
    style M1 fill:#27AE60,stroke:#1E8449,color:#fff
```

---

## 3. Conclusions Statistiques (Master v2, Euros Constants 2025)

![Rareté des dessinateurs vivants : fraîcheur et horizon d'âge](../../figures/analyses/fig06_rarete_vivants_et_biais_estimation.webp)

| Dimension testée *(Originaux vendus d'auteurs vivants, Master v2, euros constants 2025)* | Effectif ($N$) | Auteurs | Coefficient ($\hat{\beta}$) | Effet économique | $p$-valeur *(SE clusterisées)* |
|:---|---:|---:|---:|---:|---:|
| **1. Fraîcheur intra-auteur (`log_delai_jours`)** *(FE Auteur + Année + Maison + Nature + Surface)* | **7 096** | **275** | **`+0,0688`** | **+31,2 %** après 1 an d'absence vs 1 semaine | **$3{,}0 \times 10^{-6}$ (***)** |
| **2. Horizon d'âge (`age`)** *(à notoriété BDGest, albums, maison, année, surface constants)* | **11 370** | **1 125** | **`+0,0130`** | **+1,30 % / an** *(+13,8 % par décennie)* | **$0{,}00048$ (***)** |
| **3. Rétention totale d'atelier *(cas témoin)*** | *F. Bourgeon* | 1 | — | **0 planche originale** vendue en 26 ans | — |

* **Détail des $p$-values par tranche de la Figure 06 (SE clusterisées par auteur) :**
  * **Panneau A — Prime de fraîcheur (vs `< 1 mois`, FE auteur) :** `1–3 mois` : **+23,9 % ($p = 0{,}0011$)** ; `3–6 mois` : **+30,0 % ($p = 6{,}76 \times 10^{-5}$)** ; `6–12 mois` : **+37,6 % ($p = 7{,}04 \times 10^{-5}$)** ; `1–2 ans` : **+41,0 % ($p = 6{,}52 \times 10^{-6}$)** ; `> 2 ans` : **+41,9 % ($p = 4{,}02 \times 10^{-6}$)**.
  * **Panneau B — Horizon d'âge (vs `< 45 ans`, à notoriété & albums constants) :** `45–54 ans` : +9,7 % ($p = 0{,}2751$, ns) ; `55–64 ans` : **+29,5 % ($p = 0{,}0419$)** ; `65–74 ans` : **+41,7 % ($p = 0{,}0013$)** ; `75+ ans` : **+70,7 % ($p = 0{,}0006$)**.

---

## 4. Programmes et Figure Associés

* **Script de génération de la figure et des estimations v2 :** [`rapports_analyses/generer_toutes_figures_rapports.py`](../../scripts/03_figures_rapport/generer_toutes_figures_rapports.py) *(fonction `make_fig06`)*
* **Figure HD :** [`rapports_analyses/fig06_rarete_vivants_et_biais_estimation.png`](../../figures/analyses/fig06_rarete_vivants_et_biais_estimation.webp)
