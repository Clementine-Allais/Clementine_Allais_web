> **Fiche de travail.** Les effectifs et les modèles peuvent varier selon la version. Voir les [résultats et les carnets associés](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html#fiches).

> **Note de réconciliation (26/12/2026) :** les taux d'invendus, médianes et flux annuels **sur années pleines `2015–2022` vs `2023–2025`** (`< 300 €` : `518 → 1 113 lots/an`, `×2,15` ; `≥ 10 k€` : `144 → 85 lots/an`, `-41 %`) figurent dans [`05_Effet_Tome_Deces_Rarete_Reventes_et_Souffrance_Gamme.ipynb`](../../notebooks/02_analyses/05_Effet_Tome_Deces_Rarete_Reventes_et_Souffrance_Gamme.ipynb) cellule 11.

# Rapport d'Analyse 08 — Baromètre de Souffrance du Marché par Gamme (Ex-Ante) et Problématique Générale

**Date :** 13 décembre 2026 *(analyse créée le 12/12/2026 et ré-exécutée sur le Master corrigé en euros constants 2025)*  
**Jeu de données :** `bd_master_standardise.parquet` (période de comparaison **2015–2022 vs 2023–2026**)  
**Programme associé :** [`rapports_analyses/code_05_a_08_analyses_avancees.py`](../../scripts/analysis_legacy/code_05_a_08_analyses_avancees.py) *(Section 08)*

---

## 1. L'Idée et l'Hypothèse Testée

Une baisse agrégée du chiffre d'affaires ne dit pas **où** le marché souffre. Souffre-t-il sur le bas de gamme saturé par les successions, sur le milieu de gamme pris en étau, ou sur le très haut de gamme qui se fige ?

Pour orienter la **problématique générale du mémoire**, nous avons conçu un **Baromètre multidimensionnel de souffrance par gamme** comparant la période d'expansion (**2015–2022**) à la phase de retournement récente (**2023–2026**).

---

## 2. Cheminement Méthodologique

1. **Définition *ex-ante* des gammes (anti-biais de sélection) :** classer les lots par leur *prix de vente* exclurait mécaniquement tous les invendus. Les gammes sont donc définies *ex-ante* à partir de l'**estimation réelle 2025 (`estimation_reelle_2025`)** :
   * **Albums :** `< 100 €`, `100–300 €`, `300–1 000 €`, `>= 1 000 €` ;
   * **Œuvres originales :** `< 300 €`, `300–1 500 €`, `1 500–10 000 €`, `>= 10 000 €`.
2. **Cinq indicateurs croisés de santé / souffrance :**
   * **Flux annuel présenté (`lots/an`)** : repère soit une saturation par l'offre (hausse brutale), soit un gel / retrait des vendeurs (effondrement du flux) ;
   * **Taux d'invendus (`%`, lots sains)** **+ contrôle hors Vermot** (pour neutraliser tout effet de composition lié à la montée en puissance de Vermot dans les années récentes) ;
   * **Part vendue sous l'estimation basse (`%`)** : mesure la pression baissière en salle ;
   * **Ratio médian `Prix HT / Estimation moyenne`** ;
   * **Prix marteau médian réel (euros constants 2025)**.

---

## 3. Conclusions Statistiques (Master Corrigé, Euros Constants 2025)

![Baromètre de souffrance du marché par gamme ex-ante](../../figures/analyses/fig08_barometre_souffrance_par_gamme.webp)

### 3.1 Albums : crise aiguë du courant (`< 100 €`), contraction en prestige (`>= 1 000 €`)

| Gamme *ex-ante* (Albums) | Période | Lots / an | Invendus (%) | Invendus hors Vermot (%) | Vendus < est. basse (%) | Ratio médian | Prix médian réel 2025 |
|:---|:---|---:|---:|---:|---:|---:|---:|
| **`< 100 €`** *(Courant)* | 2015–2022 | 302 | 21,8 % | 21,9 % | 47,3 % | 0,83 | 54 € |
| **`< 100 €`** *(Courant)* | **2023–2026** | **1 246 ($\times 4{,}1$)** | **35,8 % (+14 pts)** | 19,3 % | **50,6 %** | **0,79** | **45 € (-17 %)** |
| **`100–300 €`** | 2015–2022 | 519 | 22,1 % | 15,1 % | 42,8 % | 0,89 | 162 € |
| **`100–300 €`** | **2023–2026** | 721 | **30,0 % (+7,9 pts)** | 17,2 % | 26,0 % | 1,02 | 172 € |
| **`300–1 000 €`** | 2015–2022 | 221 | 26,6 % | 23,7 % | 34,2 % | 0,95 | 463 € |
| **`300–1 000 €`** | **2023–2026** | 263 | 26,4 % | 23,2 % | 16,0 % | 1,04 | 518 € |
| **`>= 1 000 €`** *(Prestige)* | 2015–2022 | 118 | 39,0 % | 39,0 % | 34,7 % | 0,91 | 2 716 € |
| **`>= 1 000 €`** *(Prestige)* | **2023–2026** | 103 | 33,6 % | 33,3 % | 20,9 % | 1,00 | **2 451 € (-10 %)** |

* **Crise aiguë sur les albums `< 100 €` (Figure 08 Panneau A) :** afflux massif ($\times 4{,}1$ lots/an), explosion hautement significative des invendus à **35,8 % ($\chi^2$ : $p = 3{,}45 \times 10^{-19}$)**, plus de la moitié (**50,6 %**, $p = 0{,}071$) des lots vendus partent sous l'estimation basse, et le prix médian réel chute significativement à **45 € (Mann-Whitney : $p = 1{,}78 \times 10^{-13}$)**. *Nuance rigoureuse :* hors Vermot, le taux d'invendus `< 100 €` reste stable ($p = 0{,}487$), montrant que la saturation de très bas de gamme se concentre sur les ventes de successions de masse chez Vermot.

**Tableau récapitulatif des $p$-values (2015–2022 vs 2023–2026) — Albums :**

| Gamme *ex-ante* (Albums) | $p$ *(Invendus $\chi^2$)* | $p$ *(Inv. hors Vermot $\chi^2$)* | $p$ *(< Est. basse $\chi^2$)* | $p$ *(Prix réel Mann-Whitney)* |
|:---|---:|---:|---:|---:|
| **`< 100 €`** | **$3{,}45 \times 10^{-19}$ (***)** | 0,4869 *(ns)* | 0,0714 *(marg.)* | **$1{,}78 \times 10^{-13}$ (***)** |
| **`100–300 €`** | **$5{,}32 \times 10^{-11}$ (***)** | 0,1089 *(ns)* | **$1{,}03 \times 10^{-28}$ (***)** | **$1{,}02 \times 10^{-8}$ (***)** |
| **`300–1 000 €`** | 0,9434 *(ns)* | 0,8424 *(ns)* | **$1{,}89 \times 10^{-16}$ (***)** | **$1{,}44 \times 10^{-8}$ (***)** |
| **`>= 1 000 €`** | 0,1908 *(ns)* | 0,1764 *(ns)* | **$7{,}94 \times 10^{-5}$ (***)** | 0,3537 *(ns)* |

### 3.2 Œuvres originales : le syndrome du « double étau »

| Gamme *ex-ante* (Originaux) | Période | Lots / an | Invendus (%) | Invendus hors Vermot (%) | Vendus < est. basse (%) | Ratio médian | Prix médian réel 2025 |
|:---|:---|---:|---:|---:|---:|---:|---:|
| **`< 300 €`** *(Entrée)* | 2015–2022 | 518 | 32,8 % | 23,1 % | 38,9 % | 0,90 | 171 € |
| **`< 300 €`** *(Entrée)* | **2023–2026** | **1 292 ($\times 2{,}5$)** | **39,7 % (+6,9 pts)** | **29,9 % (+6,8 pts)** | 35,8 % | 0,92 | **119 € (-30 %)** |
| **`300–1 500 €`** *(Milieu)* | 2015–2022 | 557 | 39,5 % | 34,1 % | 24,7 % | 1,00 | 683 € |
| **`300–1 500 €`** *(Milieu)* | **2023–2026** | 914 | 34,8 % | 31,3 % | 15,1 % | 1,10 | 716 € |
| **`1 500–10 000 €`** *(Haut)* | 2015–2022 | 416 | 27,4 % | 25,2 % | 29,5 % | 0,94 | 4 118 € |
| **`1 500–10 000 €`** *(Haut)* | **2023–2026** | 422 | 27,6 % | 26,1 % | 21,8 % | 1,07 | 4 540 € |
| **`>= 10 000 €`** *(Prestige)* | 2015–2022 | **144** | **14,7 %** | **14,3 %** | 31,8 % | 0,93 | 18 375 € |
| **`>= 10 000 €`** *(Prestige)* | **2023–2026** | **82 (-43 %)** | **20,1 % (+5,4 pts)** | **20,1 % (+5,8 pts)** | 25,9 % | 0,97 | 24 747 € |

* **Étau n°1 — Saturation de l'entrée de gamme (`< 300 €`, Figure 08 Panneau B) :** flux multiplié par **2,5** (`518 -> 1 292 lots/an`), taux d'invendus à **39,7 % ($\chi^2$ : $p = 2{,}58 \times 10^{-8}$)**, significatif **même hors Vermot (+6,8 pts, $p = 1{,}72 \times 10^{-5}$)**, et chute hautement significative du prix médian réel de **-30 % (`171 € -> 119 €`, Mann-Whitney : $p = 1{,}33 \times 10^{-30}$)**.
* **Étau n°2 — Gel et résistance en Prestige (`>= 10 000 €`) :** le flux annuel est **réduit de 43 %** (`144 -> 82 lots/an`), tandis que le taux d'invendus grimpe de **14,7 % à 20,1 %** (**$p = 0{,}0686$** global ; **$p = 0{,}0506$** hors Vermot, à la limite exacte du seuil de 5 %). Seules les pièces d'exception trouvent preneur, ce qui relève significativement la médiane conditionnelle des vendus (`24 747 €`, Mann-Whitney : **$p = 0{,}0002$**).
* **Illusion d'optique sur le milieu de gamme (`300–10 000 €`) :** les ratios apparents (`1,07–1,10`) paraissent sains uniquement parce que les experts ont **révisé les estimations à la baisse** (baisse significative des ventes sous estimation basse : $p = 2{,}61 \times 10^{-15}$ et $p = 3{,}60 \times 10^{-6}$) — ce que prouve la chute de **-28,3 % ($p = 4{,}66 \times 10^{-7}$)** de l'indice hédonique réel à auteur constant entre 2022 et 2025 (Rapport `04`).

**Tableau récapitulatif des $p$-values (2015–2022 vs 2023–2026) — Œuvres originales :**

| Gamme *ex-ante* (Originaux) | $p$ *(Invendus $\chi^2$)* | $p$ *(Inv. hors Vermot $\chi^2$)* | $p$ *(< Est. basse $\chi^2$)* | $p$ *(Prix réel Mann-Whitney)* |
|:---|---:|---:|---:|---:|
| **`< 300 €`** | **$2{,}58 \times 10^{-8}$ (***)** | **$1{,}72 \times 10^{-5}$ (***)** | **$0{,}0359$ (*)** | **$1{,}33 \times 10^{-30}$ (***)** |
| **`300–1 500 €`** | **$0{,}0004$ (***)** | 0,0506 *(marg.)* | **$2{,}61 \times 10^{-15}$ (***)** | **$0{,}0002$ (***)** |
| **`1 500–10 000 €`** | 0,9426 *(ns)* | 0,5986 *(ns)* | **$3{,}60 \times 10^{-6}$ (***)** | **$5{,}57 \times 10^{-6}$ (***)** |
| **`>= 10 000 €`** | 0,0686 *(marg.)* | **0,0506 *(marg.)*** | 0,0992 *(marg.)* | **$0{,}0002$ (***)** |

### 3.3 Formulation de la problématique générale unifiée

```mermaid
flowchart TD
    C1["2012–2022 : Artification & Dissociation<br/>Originaux (+103 % réel) vs Albums EO (-30 %)"]
    C2["2023–2026 : Crise de maturité générationnelle & sélectivité"]
    S1["ALBUMS < 100 €<br/>Afflux successoral (x4,1)<br/>Invendus 35,8 % | 50,6 % < est. basse"]
    S2["ORIGINAUX < 300 €<br/>Saturation (x2,5 flux)<br/>Invendus 39,7 % | Médiane -30 %"]
    S3["ORIGINAUX >= 10 000 €<br/>Gel de l'offre (-43 % flux)<br/>Invendus 14,7 % -> 20,1 %"]
    Q["PROBLÉMATIQUE CENTRALE<br/>Comment liquidité (Étape 1) et prix (Étape 2) s'ajustent-ils<br/>selon le support, la gamme, la rareté et les attributs de l'œuvre ?"]

    C1 --> C2
    C2 --> S1 --> Q
    C2 --> S2 --> Q
    C2 --> S3 --> Q

    style S1 fill:#FADBD8,stroke:#C0392B,color:#111
    style S2 fill:#FADBD8,stroke:#C0392B,color:#111
    style S3 fill:#FCF3CF,stroke:#D68910,color:#111
    style Q fill:#1F4E79,stroke:#154360,color:#fff
```

> *« Après une décennie d'artification qui a dissocié la planche originale de l'album imprimé (2012–2022), le marché des enchères de bande dessinée traverse depuis 2023 une crise de maturité générationnelle et de sélectivité : comment la liquidité et la valorisation s'ajustent-elles différemment selon le support, la gamme de prix, la gestion de la rareté des auteurs et les attributs intrinsèques de l'œuvre ? »*

---

## 4. Programmes et Figure Associés

* **Scripts reproductibles :** [`rapports_analyses/generer_toutes_figures_rapports.py`](../../scripts/03_figures_rapport/generer_toutes_figures_rapports.py) *(fonction `make_fig08`)* & [`rapports_analyses/code_05_a_08_analyses_avancees.py`](../../scripts/analysis_legacy/code_05_a_08_analyses_avancees.py) *(Section 08)*
* **Figure HD :** [`rapports_analyses/fig08_barometre_souffrance_par_gamme.png`](../../figures/analyses/fig08_barometre_souffrance_par_gamme.webp)
