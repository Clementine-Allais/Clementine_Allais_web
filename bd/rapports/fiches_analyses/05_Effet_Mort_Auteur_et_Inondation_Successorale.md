> **Fiche de travail.** Les effectifs et les modèles peuvent varier selon la version. Voir les [résultats et les carnets associés](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html#fiches).

> **Note de réconciliation (26/12/2026) :** les deux seuils (`91` auteurs stricts `+22,3 %`, $p=0{,}0020$ et `129` auteurs élargis `+20,5 %`, $p=0{,}0036$) ainsi que les cas *Cance / Serres / Cassini / Sempé / Uderzo* sont désormais 100 % reproduits dans [`05_Effet_Tome_Deces_Rarete_Reventes_et_Souffrance_Gamme.ipynb`](../../notebooks/02_analyses/05_Effet_Tome_Deces_Rarete_Reventes_et_Souffrance_Gamme.ipynb) (cellule 5).

# Rapport d'Analyse 05 — L'Effet Mort de l'Auteur : Effet Moyen Nul, Polarisation par Gamme et Inondation Successorale

**Date :** 13 décembre 2026 *(ré-exécuté sur le **Master v2** après refonte auteurs Bédéthèque et correction en dur de `auteur_decede_au_moment_vente`)*  
**Jeu de données :** `bd_master_standardise.parquet` (**21 628 œuvres originales vendues** avec auteur Bédéthèque valide et statut décès renseigné, dont **91 auteurs « switchers » stricts** décédés entre 2001 et 2025 totalisant **4 777 originaux vendus**)  
**Programmes associés :** [`rapports_analyses/generer_toutes_figures_rapports.py`](../../scripts/03_figures_rapport/generer_toutes_figures_rapports.py) & [`rapports_analyses/code_05_a_08_analyses_avancees.py`](../../scripts/analysis_legacy/code_05_a_08_analyses_avancees.py) *(Section 05)*

---

## 1. L'Idée et les Hypothèses Testées

La croyance commune sur le marché de l'art veut que le décès d'un artiste provoque une hausse automatique de sa cote (fin définitive de l'offre future). Lors de l'entretien (`0:51–0:54`), Florian Bourguet oppose à ce lieu commun une **bifurcation selon la gamme et la gestion successorale** :

```mermaid
flowchart TD
    D["Décès d'un dessinateur BD<br/>(2001–2025 : 91 auteurs suivis avant & après)"]
    R1["Grands auteurs patrimoniaux (≥ 2 000 €)<br/>Succession maîtrisée / rareté gérée"]
    R2["Petits & moyens auteurs (< 500 €)<br/>Liquidation brutale d'atelier par la famille"]
    O1["Surcote intra-auteur significative :<br/>+22,3 % (p = 0,002)<br/>Ex. Uderzo, Giraud, Sempé"]
    O2["Chute des prix unitaires :<br/>-11 % en moyenne, jusqu'à -53 % à -71 %<br/>Ex. Serres (x21), Cance (x16), Cassini (x24)"]

    D --> R1 --> O1
    D --> R2 --> O2

    style R1 fill:#D5F5E3,stroke:#27AE60,color:#111
    style O1 fill:#27AE60,stroke:#1E8449,color:#fff
    style R2 fill:#FADBD8,stroke:#C0392B,color:#111
    style O2 fill:#C0392B,stroke:#922B21,color:#fff
```

---

## 2. Cheminement Méthodologique

1. **Identification causale intra-auteur sur les « switchers » stricts (Master v2) :** restriction aux **91 auteurs décédés entre 2001 et 2025** disposant d'au moins **2 ventes d'originaux avant leur décès et 2 ventes après** ($N = 4\,777$, échantillon doublé grâce à l'appariement Bédéthèque v2 et la correction de `auteur_decede_au_moment_vente`).
2. **Modèle à effets fixes :** régression de $\ln(\text{prix\_reel\_2025})$ sur `post_mort` avec **effets fixes auteur**, année de vente, maison de ventes, nature d'œuvre, dédicace et $\ln(\text{surface\_cm2})$, écarts-types clusterisés par auteur.
3. **Stratification par gamme pré-décès** (`>= 2 000 €`, `500–2 000 €`, `< 500 €`) et **mise en regard du choc d'offre successoral** (ratio $\text{flux annuel après} \div \text{flux annuel avant}$) sur les **77 switchers** ayant $\ge 3$ ventes avant et $\ge 3$ ventes après décès.

---

## 3. Conclusions Statistiques (Master v2, Euros Constants 2025)

![Effet mort de l'auteur et inondation successorale](../../figures/analyses/fig05_effet_mort_et_inondation_successorale.webp)

### 3.1 Un effet moyen nul qui masque une forte polarisation par gamme

| Sous-échantillon *(Switchers stricts 2001–2025, FE Auteur + Année + Maison + Nature + Surface)* | Lots ($N$) | Auteurs | Effet `post_mort` ($\hat{\beta}$) | Impact (%) | $p$-valeur *(cluster)* |
|:---|---:|---:|---:|---:|---:|
| **Tous switchers** | 4 777 | 91 | `-0,034` | **-3,3 %** | 0,611 *(ns)* |
| **Hors Top 5 CA switchers** | 3 811 | 86 | `-0,046` | **-4,5 %** | 0,509 *(ns)* |
| **Grands auteurs *(pré-décès $\ge 2\,000\,€$)*** | **1 544** | **15** | **`+0,201`** | **+22,3 %** | **0,0020 (***)** |
| **Intermédiaires *(500–2 000 €)*** | 1 540 | 25 | `-0,065` | **-6,3 %** | 0,561 *(ns)* |
| **Petits / Moyens *(pré-décès $< 500\,€$)*** | 1 693 | 51 | `-0,118` | **-11,2 %** | 0,236 *(ns)* |

* **Confirmation majeure sur le Master v2 :** il n'existe **aucune surcote moyenne universelle** au décès (**-3,3 %**, $p = 0{,}61$). En revanche, la **prime post-mortem est hautement significative (+22,3 %, $p = 0{,}002$) exclusivement chez les grands auteurs patrimoniaux ($\ge 2\,000\,€$)**, tandis que les auteurs intermédiaires et petits/moyens subissent une tendance baissière (`-6,3 %` à `-11,2 %`).

### 3.2 Typologie des sous-cas emblématiques : rareté gérée vs inondation familiale

*(Tests de Mann-Whitney Avant vs Après décès sur les prix réels 2025 ; corrélation globale Choc d'offre vs Variation sur les 77 switchers de la Figure 05 Panneau B : $\rho_{\text{Spearman}} = +0{,}068$, **$p = 0{,}554$** — la relation n'est pas linéaire sur tous les auteurs mais polarisée sur les régimes extrêmes ci-dessous).*

| Régime successoral | Auteur *(année décès)* | Lots vendus *(Avant $\rightarrow$ Après)* | Choc de flux annuel | Médiane réelle 2025 *(Avant $\rightarrow$ Après)* | Variation | **$p$-value *(Mann-Whitney)*** |
|:---|:---|---:|---:|---:|---:|---:|
| **Inondation familiale** | **Jean-Claude Cassini** *(2023)* | $4 \rightarrow 16$ | **$\times 24{,}0$** | 178 € $\rightarrow$ 52 € | **-71,0 %** | **$0{,}0202$ (*)** |
| **Inondation familiale** | **Patrice Serres** *(2023)* | $6 \rightarrow 38$ | **$\times 21{,}1$** | 499 € $\rightarrow$ 199 € | **-60,1 %** | **$0{,}0752$ *(marg.)*** |
| **Inondation familiale** | **Louis Cance** *(2023)* | $11 \rightarrow 41$ | **$\times 16{,}2$** | 194 € $\rightarrow$ 90 € | **-53,5 %** | **$0{,}0173$ (*)** |
| **Érosion / afflux prolongé** | **Raymond Macherot** *(2008)* | $11 \rightarrow 136$ | $\times 2{,}1$ | 3 344 € $\rightarrow$ 1 213 € | -63,7 % | 0,4638 *(ns)* |
| **Afflux post-décès** | **Gotlib** *(2016)* | $31 \rightarrow 91$ | $\times 3{,}2$ | 2 343 € $\rightarrow$ 1 796 € | -23,3 % | 0,7777 *(ns)* |
| **Rareté gérée / prestige** | **Sempé** *(2022)* | $165 \rightarrow 35$ | **$\times 1{,}0$** | 5 581 € $\rightarrow$ 7 223 € | +29,4 % | 0,4032 *(ns)* |
| **Rareté gérée / prestige** | **Jean Giraud** *(2012)* | $23 \rightarrow 98$ | $\times 3{,}7$ | 9 404 € $\rightarrow$ 13 137 € | **+39,7 %** | **$0{,}0126$ (*)** |
| **Rareté gérée / prestige** | **Albert Uderzo** *(2020)* | $93 \rightarrow 46$ | **$\times 1{,}6$** | 5 850 € $\rightarrow$ 33 674 € | **+475,6 %** | **$0{,}0008$ (***)** |

---

## 4. Programmes et Figure Associés

* **Script de génération de la figure et des estimations v2 :** [`rapports_analyses/generer_toutes_figures_rapports.py`](../../scripts/03_figures_rapport/generer_toutes_figures_rapports.py) *(fonction `make_fig05`)*
* **Figure HD :** [`rapports_analyses/fig05_effet_mort_et_inondation_successorale.png`](../../figures/analyses/fig05_effet_mort_et_inondation_successorale.webp)
