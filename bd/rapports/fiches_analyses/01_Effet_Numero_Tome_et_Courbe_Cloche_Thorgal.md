> **Fiche de travail.** Les effectifs et les modèles peuvent varier selon la version. Voir les [résultats et les carnets associés](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html#fiches).

> **Note de réconciliation (26/12/2026) :** fiche historique rédigée avant `auteurs v2` et l'IPC INSEE officiel. Les chiffres définitifs de référence (100 % synchronisés avec la Partie II) figurent dans [`05_Effet_Tome_Deces_Rarete_Reventes_et_Souffrance_Gamme.ipynb`](../../notebooks/02_analyses/05_Effet_Tome_Deces_Rarete_Reventes_et_Souffrance_Gamme.ipynb) (`N = 3 341` planches, `4 512` albums EO) et [`07_Monographie_Thorgal_Continu_et_SupWald.ipynb`](../../notebooks/02_analyses/07_Monographie_Thorgal_Continu_et_SupWald.ipynb).

# Rapport d'Analyse 01 — L'Effet du Numéro de Tome : Loi Inverse entre Albums EO et Planches Originales & Vérification de la Courbe en Cloche sur *Thorgal*

**Date :** 13 décembre 2026  
**Jeu de données :** `bd_master_standardise.parquet` (104 564 lots, euros constants 2025 déflatés par l'IPC INSEE)  
**Programmes associés :** [`enrichir_numero_tome.py`](../../scripts/01_preparation/enrichir_numero_tome.py) & [`code_01_audit50_et_thorgal.py`](../../scripts/analysis_legacy/code_01_audit50_et_thorgal.py)

---

## 1. L'Idée et l'Hypothèse Testée

Lors de l'entretien terrain (`1:12:00`), l'expert Florian Bourguet (*Vermot & Associés*) énonce une asymétrie fondamentale dans la formation des prix entre les **albums imprimés** et les **planches originales** d'une même série de bande dessinée :

* **Pour les albums en édition originale (EO) :** la valeur serait portée avant tout par la **rareté historique du premier tirage** (souvent imprimé à petit nombre avant le succès commercial de la série) et par la symbolique fondatrice du **Tome 1**. On s'attend donc à une **décroissance monotone** du prix réel à mesure que le numéro de tome augmente.
* **Pour les planches originales :** la valeur serait portée par la **maturité graphique de l'auteur** et l'attachement affectif des collectionneurs à l'« âge d'or » de la série. Les tout premiers tomes (dessin encore hésitant) comme les tomes tardifs (essoufflement ou renouvellement moins recherché) vaudraient moins que les tomes centraux. On s'attend donc à une **courbe en cloche (U inversé)**.

Florian Bourguet cite explicitement le cas d'école de ***Thorgal*** (Grzegorz Rosinski), en avançant un découpage précis :
* **Tomes 1 à 3** *(débuts de la série)* : dessin encore en construction ;
* **Tomes 4 à 12** *(âge d'or graphique et scénaristique : La Galère noire, Au-delà des ombres, Les Archers, Pays Qâ, La Cité du dieu perdu)* : sommet de la cote ;
* **Tomes 13 à 16** *(fin de la période classique, dont Le Maître des montagnes)* : décrochage marqué ;
* **Tomes 17 et au-delà** *(période tardive)* : demande beaucoup plus faible.

**Double objectif de cette analyse :**
1. Tester la **loi inverse** (chute monotone vs courbe en cloche) sur l'ensemble du marché à auteur constant ;
2. Vérifier empiriquement si la courbe en cloche décrite par l'expert se confirme **spécifiquement sur les planches originales de *Thorgal* dessinées par Grzegorz Rosinski**.

```mermaid
flowchart LR
    T["Numéro de tome croissant<br/>(Tome 1 -> Tome 21+)"]
    A1["ALBUMS EO IMPRIMÉS<br/>Moteur : rareté historique du 1er tirage"]
    A2["Décroissance MONOTONE<br/>(Tome 1 = x4,8 un Tome 21+)"]
    P1["PLANCHES ORIGINALES<br/>Moteur : maturité graphique & âge d'or"]
    P2["Courbe en CLOCHE (U inversé)<br/>(Pic Tomes 4–12/20, décote débuts & tardifs)"]

    T --> A1 --> A2
    T --> P1 --> P2

    style A1 fill:#FADBD8,stroke:#C0392B,color:#111
    style A2 fill:#C0392B,stroke:#922B21,color:#fff
    style P1 fill:#D6EAF8,stroke:#1F4E79,color:#111
    style P2 fill:#1F4E79,stroke:#154360,color:#fff
```

---

## 2. Cheminement Méthodologique et Contrôles Qualité

### 2.1 Extraction hybride déterministe de `numero_tome` (`enrichir_numero_tome.py`)
Les catalogues de ventes ne comportent pas de colonne « numéro de tome ». Pour extraire cette information sans recourir à un LLM sujet aux hallucinations bibliographiques, nous avons conçu un extracteur déterministe à **deux couches** :
1. **Couche 1 (Regex stricte anti-faux-amis) :** capture les mentions explicites (`Tome X`, `T. X`, `Vol. X`, ordinaux `1er` à `5e album`) après exclusion stricte des lots groupés (`tomes 1 à 5`, `n°13 à 16`, `ensemble`, `réunion de`, `3 albums`) et des faux amis techniques (`T.T. 12` pour tirage de tête, numéros de planches ou de revues).
2. **Couche 2 (Dictionnaire bibliographique vérifié de 22 séries majeures) :** lorsque le titre seul est indiqué (cas usuel pour *Tintin*, *Astérix*, *Blueberry*, *Blake & Mortimer*, *Spirou*, *Thorgal*, *Lucky Luke*, *XIII*, *Largo Winch*, *Alix*, etc.), un dictionnaire officiel conditionné par l'auteur ou la série attribue le numéro de tome exact, en gérant les diptyques (*L'Espadon*, *La Grande Pyramide*) et en **excluant les séries dérivées** (*Les Mondes de Thorgal*, *La Jeunesse de Thorgal*, dessinateurs De Vita / Surzhenko / Vignaux).

**Couverture obtenue sur le Master (`16 458 lots annotés`) :**
* **Albums unitaires :** **10 481 / 25 418** (**41,2 %** : 2 036 Regex + 8 445 Dictionnaire) ;
* **Planches originales unitaires :** **4 220 / 16 789** (**25,1 %** : 3 665 Regex + 555 Dictionnaire) ;
* **Couvertures originales unitaires :** **868 / 2 987** (**29,1 %** : 780 Regex + 88 Dictionnaire) ;
* **Dessins / illustrations :** **889 / 13 201** (**6,7 %**).

### 2.2 Audit qualité stratifié sur 50 lots (`code_01_audit50_et_thorgal.py`)
* **Cycle 1 (pré-audit) :** une première vérification manuelle de 50 lots (45/50 = 90,0 %) et un examen des planches *Thorgal* T.15+ ont permis de détecter et corriger deux biais systématiques avant l'estimation finale : les lots groupés notés `n°13 à 16` et **6 planches dérivées *Les Mondes de Thorgal : Kriss de Valnor* (Giulio De Vita)** qui avaient été assimilées à tort au Tome 28 de Rosinski.
* **Cycle 2 (audit final indépendant sur 50 lots, `random_state=2026`, 25 Regex + 25 Dictionnaire) :**
  * **Couche Regex :** **25 / 25 exacts (100,0 %)** ;
  * **Couche Dictionnaire :** **22 / 25 exacts (88,0 %)** — les 3 cas limites résiduels documentés sont : 1 tirage de tête bi-tome (*Blueberry* T.11+T.12, classé T.11), 1 illustration *Alix* citant *L'Enfant Grec* en référence stylistique dans une notice longue, et 1 planche *Largo Winch* T.14 mentionnant le « groupe W » dans le synopsis ;
  * **Score global stratifié :** **47 / 50 (94,0 %, IC 95 % Wilson : [83,8 % ; 97,9 %])**, correspondant à une **précision pondérée estimée de 98,4 % sur les planches originales** (où la Regex représente 86,8 % des détections) et **90,3 % sur les albums**.

### 2.3 Spécifications économétriques
* **Marché global :** régression hédonique sur $\ln(\text{prix\_reel\_2025})$ avec **effets fixes auteur**, année de vente, maison de ventes, dédicace et $\ln(\text{surface\_cm2})$ (pour les planches), écarts-types clusterisés par auteur (méthode de Frisch-Waugh-Lovell, référence = **Tomes 4–10**).
* **Focus *Thorgal* (Rosinski pur) :** filtrage strict sur les planches originales de *Thorgal* attribuées à Grzegorz Rosinski **hors séries dérivées** (**74 planches au total**, **70 avec tome identifié**, **58 vendues avec prix réel 2025**). Estimation de trois modèles OLS robustes à l'hétéroscédasticité (`HC3`) : écarts bruts (M1), contrôle par période post-2015 et maisons prestige Artcurial/Christie's/Maghen (M2), et forme quadratique continue $\text{tome} + \text{tome}^2$ (M3).

---

## 3. Conclusions Statistiques

![Effet du numéro de tome : marché global et planches Thorgal](../../figures/analyses/fig01_effet_tome_albums_vs_thorgal.webp)

### 3.1 Résultat 1 — Loi strictement inverse sur l'ensemble du marché (Panneau A)

À **auteur, année, maison de ventes, dédicace et surface constants**, les deux segments obéissent à des dynamiques opposées :

| Tranche de tome *(Réf. = Tomes 4–10)* | Albums EO unitaires ($N=3\,832$, 78 auteurs) | Planches originales ($N=2\,811$, 140 auteurs) |
|:---|---:|---:|
| **Tome 1** | **+62,1 %** *(p = 0,00025)* | **-9,6 %** *(p = 0,098)* |
| **Tomes 2–3** | **+42,6 %** *(p = 0,00010)* | **-18,7 %** *(p = 0,00082)* |
| **Tomes 4–10 *(Référence)*** | **0,0 %** | **0,0 %** |
| **Tomes 11–20** | **-45,2 %** *(p = 2,9e-7)* | **+4,3 %** *(p = 0,664 — plateau)* |
| **Tome 21+** | **-66,2 %** *(p = 4,9e-13)* | **-16,2 %** *(p = 0,161 ; Q75 : 13,4 k€ $\rightarrow$ 8,0 k€)* |

* **Sur les albums EO :** la chute est monotone et massive. À auteur identique, un **Tome 1 se vend 4,8 fois plus cher qu'un Tome 21+** ($\exp(0{,}483 + 1{,}086) = 4{,}80$).
* **Sur les planches originales :** la relation forme une **cloche asymétrique** : les débuts de série (Tomes 2–3 : **-18,7 %**, $p < 0{,}001$ ; Tome 1 : **-9,6 %**, $p = 0{,}098$) sont significativement décotés face au plateau de maturité (Tomes 4–20), avant un reflux des prix et surtout du haut de distribution (Q75 divisé par 1,7) sur les Tomes 21+.

---

### 3.2 Résultat 2 — Validation nette de la courbe en cloche sur les planches de *Thorgal* (Rosinski pur, Panneau B)

En isolant les **58 planches originales vendues de Grzegorz Rosinski** sur la série mère *Thorgal* (100 % nettoyées des séries dérivées), le profil épouse **très fidèlement** le découpage annoncé par Florian Bourguet :

| Tranche Bourguet *(Planches Thorgal, Rosinski pur)* | Planches vendues ($n$) | Médiane réelle 2025 | Moyenne réelle 2025 | Intervalle Q25–Q75 | Taux de vente *(lots sains)* | Écart contrôlé M2 vs T.4–12 *(HC3)* |
|:---|---:|---:|---:|---:|---:|---:|
| **Tomes 1–3 *(Débuts)*** | 12 | **13 030 €** | 15 497 € | 7 194 € – 21 817 € | **90,9 %** | **-23,7 %** *(p = 0,271)* |
| **Tomes 4–12 *(Âge d'or)*** | **33** | **15 569 €** | **18 105 €** | **9 605 € – 24 754 €** | **86,7 %** | **Référence (0 %)** |
| **Tomes 13–16 *(Fin classique)*** | 9 | **4 839 €** | 5 506 € | 2 762 € – 7 412 € | **60,0 %** | **-62,8 %** *(p = 1,1e-10)* |
| **Tomes 17+ *(Tardifs)*** | **4** | **6 605 €** | 7 476 € | 4 666 € – 9 415 € | **40,0 %** | **-56,5 %** *(p = 0,044)* |

**Enseignements clés de la vérification sur *Thorgal* :**
1. **Un pic massif sur l'âge d'or (Tomes 4–12) :** cette tranche concentre à elle seule **57 % du volume vendu** (33 planches sur 58) et les adjudications records, emmenées par *Au-delà des ombres* (T.5 : $n=10$, médiane **25 253 €**, max 50 806 €) et *Les Archers* (T.9 : $n=8$, médiane **20 359 €**, max 45 509 €).
2. **Une montée progressive entre les débuts et l'âge d'or :** les Tomes 1–3 sont en retrait de **-15,1 % en brut** (-23,7 % après contrôles période/maison), mais l'écart n'est pas statistiquement significatif ($p = 0{,}27$) du fait de la petite taille d'échantillon ($n=12$) et de quelques belles pièces de *La Magicienne trahie* (T.1) et *Les Trois Vieillards du pays d'Aran* (T.3).
3. **Un décrochage brutal et très significatif après le Tome 12 :** dès les Tomes 13–16 (notamment *Le Maître des montagnes*, T.15 : $n=7$, médiane **4 143 €**), le prix réel chute de **-62,8 % à période et maison constantes** ($p = 1{,}1 \times 10^{-10}$, $R^2 = 0{,}483$), et reste en baisse de **-56,5 %** ($p = 0{,}044$) sur les Tomes 17+.
4. **Un effondrement parallèle de la liquidité et de l'offre en salle :** la chute après le Tome 12 ne touche pas que les prix ; le **taux de vente s'effondre** de **87,8 %** sur les Tomes 1–12 ($n=41$ lots sains) à **50,0 %** sur les Tomes 13+ ($n=10$, test exact de Fisher : **$p = 0{,}0165$**), tandis que les maisons de ventes ne présentent presque plus de planches tardives (seulement **4 planches vendues** sur l'ensemble des Tomes 17 à 29 en 26 ans d'archives).
5. **Validation non-paramétrique & concavité continue :** sur la Figure 01 Panneau B, la différence globale de prix entre les 4 tranches Bourguet est hautement significative au test de **Kruskal-Wallis ($H = 15{,}14$, $p = 0{,}0017$)**, tout comme le décrochage T.1–12 vs T.13+ au test de **Mann-Whitney ($p = 0{,}0002$)**. La régression quadratique $\ln(P) = \alpha + \beta_1\,\text{tome} + \beta_2\,\text{tome}^2 + \gamma X$ confirme une courbure concave ($\hat{\beta}_1 = +0{,}043$, $\hat{\beta}_2 = -0{,}00407$, $p = 0{,}096$) avec un **sommet théorique estimé autour du Tome 5–6**, soit exactement le cœur de l'âge d'or (*Au-delà des ombres* / *La Chute de Brek Zarith*).

**Zoom sur les tomes emblématiques de *Thorgal* (Rosinski pur, euros constants 2025) :**

| Tome & Titre | Phase de la série | Planches vendues ($n$) | Médiane réelle 2025 | Fourchette (Min – Max) |
|:---|:---|---:|---:|---:|
| **T.1 — *La Magicienne trahie*** | Débuts (1–3) | 3 | 14 371 € | 7 258 € – 29 202 € |
| **T.3 — *Les Trois Vieillards du pays d'Aran*** | Débuts (1–3) | 6 | 15 425 € | 6 403 € – 32 335 € |
| **T.5 — *Au-delà des ombres*** | **Âge d'or (4–12)** | **10** | **25 253 €** | **3 185 € – 50 806 €** |
| **T.9 — *Les Archers*** | **Âge d'or (4–12)** | **8** | **20 359 €** | **11 393 € – 45 509 €** |
| **T.15 — *Le Maître des montagnes*** | Fin classique (13–16) | 7 | **4 143 €** | 2 348 € – 9 697 € |
| **T.17 à T.24 *(Tomes tardifs)*** | Tardifs (17+) | 4 | **6 605 €** | 3 294 € – 13 401 € |

---

## 4. Programmes Associés et Reproductibilité

Pour reproduire intégralement les variables, l'audit sur 50 lots, les régressions et la figure ci-dessus :

1. **Enrichissement du Master (`numero_tome`, `source_tome`, `est_tome_1`, `tranche_tome`) & régressions globales :**
   * Script : [`enrichir_numero_tome.py`](../../scripts/01_preparation/enrichir_numero_tome.py)
   * Commande : `python enrichir_numero_tome.py`
2. **Audit qualité stratifié sur 50 lots, test économétrique *Thorgal* (Rosinski pur) & génération de la Figure 01 :**
   * Script : [`rapports_analyses/code_01_audit50_et_thorgal.py`](../../scripts/analysis_legacy/code_01_audit50_et_thorgal.py)
   * Commande : `python rapports_analyses/code_01_audit50_et_thorgal.py`
   * Figure produite : [`rapports_analyses/fig01_effet_tome_albums_vs_thorgal.png`](../../figures/analyses/fig01_effet_tome_albums_vs_thorgal.webp)
