> **Fiche de travail.** Les effectifs et les modèles peuvent varier selon la version. Voir les [résultats et les carnets associés](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html#fiches).

> **Note de réconciliation (26/12/2026) :** analyse exploratoire (reproduite dans [`05_Effet_Tome_Deces_Rarete_Reventes_et_Souffrance_Gamme.ipynb`](../../notebooks/02_analyses/05_Effet_Tome_Deces_Rarete_Reventes_et_Souffrance_Gamme.ipynb) cellule 9) volontairement **écartée de la Partie II** tant que les paires ne sont pas certifiées par comparaison visuelle directe des images.

# Rapport d'Analyse 07 — Ventes Répétées d'Œuvres Uniques et Test de la Décote sur Reventes Rapides

**Date :** 13 décembre 2026 *(première détection le 07/12/2026 ; test en euros constants 2025 consolidé le 12–13/12/2026)*  
**Jeu de données :** `ventes_repetees_couvertures.csv` (97 paires) & `ventes_repetees_planches.csv` (186 paires), déflatés via l'IPC INSEE de `bd_master_standardise.parquet`  
**Programme associé :** [`rapports_analyses/code_05_a_08_analyses_avancees.py`](../../scripts/analysis_legacy/code_05_a_08_analyses_avancees.py) *(Section 07)*

---

## 1. L'Idée et l'Hypothèse Testée

Sur le marché de l'art, l'indice des **ventes répétées** (méthode Case-Shiller / Mei & Moses : comparer deux adjudications successives d'une *même œuvre unique*) est l'étalon-or pour mesurer la variation de valeur à qualité strictement identique.

Parallèlement, les experts de salle — dont Florian Bourguet — soulignent le risque de **« brûler » une œuvre** (*burning*) lorsqu'elle repasse trop rapidement aux enchères : les collectionneurs reconnaissent la pièce, suspectent une spéculation à court terme ou un défaut caché, et sanctionnent le prix.

**Hypothèse testée :** une œuvre originale revendue rapidement (`0–1 an`) subit-elle une **décote réelle** plus forte qu'une pièce conservée plusieurs années avant de revenir sur le marché ?

---

## 2. Cheminement Méthodologique et Limites Identifiées

1. **Extraction initiale par appariement texte + dimensions :** croisement intra-auteur des couvertures originales et des planches originales partageant la même référence de tome/album et des dimensions concordantes $\rightarrow$ **283 paires exploitables** (**97 couvertures** + **186 planches**).
2. **Passage en euros constants 2025 :** déflation des deux prix marteau ($P_1$ et $P_2$) par l'IPC annuel INSEE afin de distinguer le rendement nominal du **rendement réel** (en pouvoir d'achat 2025).
3. **Limites critiques de l'appariement textuel seul (et trajectoire de fiabilisation) :**

```mermaid
flowchart LR
    T1["Étape actuelle (Exploratoire)<br/>Matching Texte + Dimensions<br/>283 paires (97 couv. + 186 planches)"]
    L1["Limites :<br/>- Faux positifs (formats identiques)<br/>- Faux négatifs inter-maisons (titre réécrit)"]
    T2["Étape cible (Colab GPU — Rapport 11)<br/>Empreinte Visuelle DINOv2 / CLIP intra-auteur<br/>+ Validation sur planche-contact"]
    O1["Indice de Ventes Répétées certifié 100 %<br/>(Case-Shiller / Mei & Moses)<br/>+ Vrai flux d'invendus inter-maisons"]

    T1 --> L1 --> T2 --> O1

    style T1 fill:#E67E22,stroke:#BA4A00,color:#fff
    style T2 fill:#1F4E79,stroke:#154360,color:#fff
    style O1 fill:#27AE60,stroke:#1E8449,color:#fff
```

---

## 3. Conclusions Statistiques (Premier Test sur les 283 Paires Texte + Dimensions)

![Ventes répétées et décote sur reventes rapides](../../figures/analyses/fig07_ventes_repetees_reventes_rapides.webp)

| Délai entre les deux ventes | Effectif ($n$) | Rendement médian **nominal** *(Wilcoxon $p$)* | Rendement médian **réel 2025** *(Wilcoxon $p$)* | Part en **baisse réelle** *(Binomial vs 50 %)* |
|:---|---:|---:|---:|---:|
| **0 à 1 an *(revente rapide)*** | 70 | **-9,3 %** *(p = 0,688)* | **-11,4 %** *(p = 0,414)* | **64,3 % *(45/70, p = 0,0225 * )*** |
| **2 à 3 ans** | 82 | -2,8 % *(p = 0,442)* | -7,1 % *(p = 0,859)* | 53,7 % *(p = 0,581)* |
| **4 à 6 ans** | 63 | -20,0 % *(p = 0,711)* | -25,0 % *(p = 0,589)* | 60,3 % *(p = 0,130)* |
| **7 ans et plus** | 68 | **+11,6 % *(p = 0,0127 * )*** | **-5,1 %** *(p = 0,765)* | 55,9 % *(p = 0,396)* |

* **Lecture rigoureuse des $p$-values (Figure 07) :**
  * Sur les **reventes rapides (`0–1 an`)**, la probabilité de subir une perte réelle (**64,3 %**, soit 45 paires sur 70) est **significativement supérieure au hasard (test binomial : $p = 0{,}0225$)** ; en revanche, le test de Wilcoxon sur les amplitudes reste non significatif ($p = 0{,}414$) à cause de quelques rares reventes très fortement haussières qui tirent la moyenne.
  * Sur le **long terme (`7+ ans`)**, le gain **nominal** est statistiquement significatif (**+11,6 %, Wilcoxon $p = 0{,}0127$**), mais **s'annule totalement en euros constants 2025 (-5,1 %, Wilcoxon $p = 0{,}765$)** — démonstration chiffrée de l'érosion par l'inflation !
  * **Corrélation globale délai / rendement (Figure 07 Panneau B) :** $\rho_{\text{Spearman}} = +0{,}104$ (**$p = 0{,}0808$**) en nominal et $\rho = +0{,}012$ (**$p = 0{,}8422$**) en réel.
* **Cas d'école certifiés parmi les couvertures originales :**

| Auteur & Œuvre | Type | Évolution entre les 2 ventes | Interprétation |
|:---|:---|---:|:---|
| **Will Eisner** — *The Spirit* | Couverture originale | **-57,1 %** | Fort repli sur revente |
| **Joann Sfar** | Couverture originale | **-52,5 %** | Correction marquée |
| **Derib** — *Yakari T.26* | Couverture originale | **-40,4 %** | Baisse sur série patrimoniale intermédiaire |
| **Serge Pellé** — *Orbital T.5* | Couverture originale | **-23,6 %** | Ajustement à la baisse |
| **Yoann** — *Spirou* | Couverture originale | **+34,6 %** | Résilience d'une icône recherchée |
| **Frank Le Gall** — *Spirou* | Couverture originale | **+80,0 %** | Prime forte sur pièce emblématique |

* **Statut de rigueur :** résultats **exploratoires solides**, mais à **certifier par empreinte visuelle (`DINOv2`)** avant d'en faire un indice définitif dans le mémoire.

---

## 4. Programme, Figure et Fichiers Associés

* **Scripts reproductibles :** [`rapports_analyses/generer_toutes_figures_rapports.py`](../../scripts/03_figures_rapport/generer_toutes_figures_rapports.py) *(fonction `make_fig07`)* & [`rapports_analyses/code_05_a_08_analyses_avancees.py`](../../scripts/analysis_legacy/code_05_a_08_analyses_avancees.py) *(Section 07)*
* **Figure HD :** [`rapports_analyses/fig07_ventes_repetees_reventes_rapides.png`](../../figures/analyses/fig07_ventes_repetees_reventes_rapides.webp)
* **Tables de paires exportées :** `ventes_repetees_couvertures.csv` & `ventes_repetees_planches.csv`
