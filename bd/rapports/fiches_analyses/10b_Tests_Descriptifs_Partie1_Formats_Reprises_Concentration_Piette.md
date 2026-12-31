> **Fiche de travail.** Les effectifs et les modèles peuvent varier selon la version. Voir les [résultats et les carnets associés](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html#fiches).

> **Note de réconciliation (26/12/2026) :** les chiffres définitifs sur l'IPC INSEE officiel (formats `right=False`, KW `H = 628,67, p = 6,14e-136`, Gini `0,9557`) figurent dans [`04_Tests_Descriptifs_Partie1_Formats_Concentration_Reprises_Piette.ipynb`](../../notebooks/02_analyses/04_Tests_Descriptifs_Partie1_Formats_Concentration_Reprises_Piette.ipynb).

# Rapport 10b — Tests Descriptifs Ciblés pour la Partie I : Formats des Planches, Concentration de l'Artification, Séries Reprises et Confrontation à Piette (*Pratt* & *Schuiten*)

**Base mobilisée :** `bd_master_standardise.parquet` (Master v2 : 104 564 lots, 34 791 œuvres originales, euros constants 2025 déflatés par l'IPC INSEE) & `planches_vision_features.parquet` (11 027 planches propres)  
**Programme reproductible :** [`rapports_analyses/code_10b_tests_partie1.py`](../../scripts/analysis_legacy/code_10b_tests_partie1.py)

---

## 1. L'Idée et les Hypothèses Testées (ancrage direct dans la Partie I)

À la suite de la recommandation d'intégrer des éléments statistiques concrets dès la **Partie I** (historique, matérialité et artification) pour ancrer le cadre sociologique de Piette (2016) et Seveau (2012) dans notre corpus, nous avons exécuté **cinq tests ciblés** :

1. **Segmentation réelle des formats de planches originales** (au lieu d'une médiane unique peu informative) et évolution de la surface selon les générations d'auteurs.
2. **Concentration économique de l'artification** (indice de Gini et loi de Pareto sur les 1 655 auteurs vendus en œuvres originales — *Section I.3.4*).
3. **Séries reprises au-delà du créateur initial** (*Section I.2, p. 6*) : tester systématiquement la décote des repreneurs sur cinq grandes séries franco-belges (*Blueberry, Thorgal, Spirou et Fantasio, Lucky Luke, Blake et Mortimer*).
4. **Confrontation empirique directe à Piette (2016, p. 390) sur Hugo Pratt et François Schuiten** (*Introduction p. 2 & Section I.3.4 p. 9–10*) : vérifier si les enchères valorisent davantage leurs **illustrations picturales / aquarelles** que leurs **planches narratives**, en distinguant rigoureusement les aquarelles/couleurs des simples croquis noir & blanc.
5. **Stratification empirique des sept maisons de ventes** (*Section I.4, p. 10, note 140*), transformant le constat de terrain de Florian Bourguet en mesure directe sur le corpus.

---

## 2. Cheminement Méthodologique

* Tous les prix sont exprimés en **prix marteau hors frais en euros constants 2025** (`prix_reel_2025`).
* Les tests non paramétriques (Kruskal-Wallis pour les comparaisons multi-groupes, Mann-Whitney bilatéral pour les paires, $\chi^2$ pour la liquidité sur `eligible_hurdle_stage1 == True`, corrélation de Spearman $\rho$) sont systématiquement rapportés avec leur **$p$-value exacte**.
* Pour la confrontation à Piette sur *Hugo Pratt* et *François Schuiten*, une **double lecture** est produite : (A) par catégorie brute `nature_lot` (qui mélange croquis N&B et aquarelles dans `dessin_illustration`), puis (B) en séparant explicitement les **illustrations aquarelle / couleur** des **dessins / croquis N&B** et des **planches N&B**.

---

## 3. Conclusions Statistiques Chiffrées

### 3.1 Segmentation des formats des planches originales (`N = 16 439` dimensions propres, `11 413` vendues)

Plutôt qu'une dimension médiane globale (`44,0 × 32,5 cm`), le marché se structure nettement en **quatre formats physiques usuels** *(Note : dans le Master, `hauteur_cm` correspond par convention à la plus grande dimension)*.

| Format de planche originale | Effectif total (%) | Dimensions médianes ($H \times L$) | Prix médian réel 2025 (`Q75`) | Taux de vente (lots sains) |
|:---|---:|---:|---:|---:|
| **1. Petit format** ($\approx$ A4, `< 900 cm²`) | 2 483 *(15,1 %)* | 31,5 × 22,0 cm | **347 €** *(1 089 €)* | **70,6 %** |
| **2. Format moyen** ($\approx$ A3, `900–1 400 cm²`) | 5 204 *(31,7 %)* | 40,1 × 30,0 cm | **607 €** *(1 827 €)* | 66,0 % |
| **3. Format classique FB** (`1 400–2 000 cm²`) | **6 354 *(38,7 %)*** | **48,0 × 35,7 cm** | **971 €** *(4 122 €)* | 67,3 % |
| **4. Grand format / Double** ($\ge 2\,000\,\text{cm}^2$) | 2 398 *(14,6 %)* | 57,0 × 43,0 cm | **1 211 €** *(4 353 €)* | 67,3 % |

* **Tests statistiques :** écart de prix hautement significatif entre les 4 formats (**Kruskal-Wallis $H = 650{,}35$, $p = 1{,}22 \times 10^{-140}$** ; **Spearman surface–prix $\rho = +0{,}244$, $p = 1{,}20 \times 10^{-154}$**) — le prix médian est multiplié par **3,5×** du petit au grand format. En liquidité, les petits formats (moins chers) se vendent légèrement plus facilement (**$\chi^2 = 11{,}97$, $p = 0{,}0075$**).
* **Évolution générationnelle des supports :** la surface médiane des planches recule légèrement chez les dessinateurs contemporains (`1 457 cm²` pour les auteurs nés avant 1930 et `1 477 cm²` pour `1930–1949`, contre `1 437 cm²` pour `1950–1969` et **`1 316 cm²`** pour les auteurs nés à partir de 1970 ; **Kruskal-Wallis $H = 57{,}43$, $p = 2{,}08 \times 10^{-12}$**).

---

### 3.2 Concentration extrême du marché des originaux : mesure de l'artification sélective *(I.3.4)*

Sur les **21 628 œuvres originales vendues** rattachées à un auteur Bédéthèque (**1 655 auteurs distincts**, chiffre d'affaires réel cumulé de **106,18 M€** en euros constants 2025) :

* **Indice de Gini du chiffre d'affaires par auteur : `0,9557`** *(contre `0,7710` sur le volume de lots)* — concentration comparable aux segments les plus élitistes du marché de l'art contemporain.

| Seuil du palmarès | Part des auteurs | Part du CA réel 2025 | Part des lots vendus |
|:---|---:|---:|---:|
| **Top 1** *(Hergé seul — 27,45 M€)* | 0,1 % | **25,9 %** | 3,2 % |
| **Top 5** *(Hergé, Uderzo, Bilal, Franquin, Pratt)* | 0,3 % | **45,3 %** | 6,6 % |
| **Top 10** *(+ Gibrat, Moebius, Morris, Peyo, Sempé)* | 0,6 % | **56,3 %** | 10,4 % |
| **Top 20** | 1,2 % | **69,6 %** | 18,7 % |
| **Top 50** | 3,0 % | **83,6 %** | 33,6 % |
| **Top 100** | 6,0 % | **91,0 %** | 48,2 % |

---

### 3.3 Séries reprises au-delà du créateur initial : une décote homogène de -87 % à -94 % *(I.2, p. 6)*

Pour tester si la continuité éditoriale d'une série se transmet à la valeur marchande des planches originales des repreneurs, cinq grandes séries franco-belges ont été comparées (planches originales vendues uniquement) :

| Série franco-belge | Créateur historique ($n$) | Médiane créateur (2025) | Repreneurs ($n$) | Médiane repreneurs (2025) | Décote relative | Test Mann-Whitney ($p$-value) |
|:---|---:|---:|---:|---:|---:|---:|
| **Blueberry** *(Giraud vs Vance, Wilson, Blanc-Dumont…)* | 123 | **14 516 €** | 52 | 884 € | **-93,9 %** | **$5{,}69 \times 10^{-22}$ (***)** |
| **Thorgal** *(Rosinski vs De Vita, Surzhenko, Vignaux…)* | 61 | **11 393 €** | 8 | 709 € | **-93,8 %** | **$5{,}02 \times 10^{-6}$ (***)** |
| **Spirou et Fantasio** *(Franquin vs Fournier, Janry, Yoann…)* | 30 | **38 325 €** | 53 | 2 668 € | **-93,0 %** | **$1{,}22 \times 10^{-11}$ (***)** |
| **Lucky Luke** *(Morris vs Achdé, Bonhomme, Bouzard)* | 44 | **45 895 €** | 13 | 5 800 € | **-87,4 %** | **$0{,}0003$ (***)** |
| **Blake et Mortimer** *(Jacobs vs Juillard, Benoît, Aubin…)* | 24 | 5 584 € | 50 | 2 381 € | -57,4 % | *0,4290 (ns)* |

* **Enseignement direct pour I.2 :** sur quatre séries majeures sur cinq, la décote des repreneurs se situe dans une fourchette remarquablement étroite de **-87 % à -94 %** (tous $p \le 0{,}0003$). L'exception apparente de *Blake et Mortimer* ($p = 0{,}429$) s'explique par la rareté extrême des planches encrées achevées de Jacobs (beaucoup de crayonnés/demi-planches dans le lot Jacobs) face à des repreneurs eux-mêmes très cotés comme André Juillard ou Ted Benoît. **Si la marque éditoriale survit au créateur, la valeur artistique aux enchères reste indexée sur la main du fondateur.**

---

### 3.4 Confrontation directe à Piette (2016, p. 390) : le cas *Hugo Pratt* et *François Schuiten* *(I.3.4)*

Piette (2016, p. 390), cité par Clémentine (p. 2 et p. 9–10), souligne que certaines expositions consacrent *Hugo Pratt* à travers ses **aquarelles** et *François Schuiten* à travers ses **illustrations**, mettant au second plan leurs planches narratives.

**Attention au piège de la catégorie brute `dessin_illustration` :** celle-ci mélange de grands formats picturaux en couleur/aquarelle et de petits croquis rapides à l'encre N&B. Chez Hugo Pratt, ce mélange donnait l'illusion d'une contradiction (`6 624 €` pour `dessin_illustration` vs `13 333 €` pour `planche_originale`, MW $p = 0{,}0267$). **Dès que l'on sépare les illustrations aquarelle/couleur des croquis N&B**, le résultat devient limpide et particulièrement intéressant :

#### A. François Schuiten (`N = 77` originaux vendus, CA = `0,78 M€`) — **Validation massive de Piette**

| Sous-catégorie (support × technique) | $n$ | Médiane réelle 2025 | `Q25 – Q75` | Maximum |
|:---|---:|---:|---:|---:|
| **Illustration aquarelle / couleur** | **11** | **25 610 €** | `[24 490 ; 32 927]` | **53 659 €** |
| Couverture / projet | 4 | 11 722 € | `[8 144 ; 18 396]` | 27 701 € |
| Dessin / croquis N&B | 18 | 7 239 € | `[2 351 ; 9 756]` | 24 390 € |
| **Planche narrative N&B** | **40** | **5 503 €** | `[3 471 ; 8 481]` | 15 543 € |
| Planche couleur / aquarelle | 4 | 5 454 € | `[2 428 ; 8 304]` | 9 581 € |

* **Verdict statistique sur Schuiten :** les illustrations couleur/aquarelle valent **+365,4 % ($\times 4{,}7$)** de plus que ses planches narratives N&B (**Mann-Whitney $p = 4{,}97 \times 10^{-7}$**) et **+253,8 %** de plus que ses dessins N&B (**$p = 1{,}94 \times 10^{-5}$**). **Le marché des enchères valide intégralement l'observation de Piette.**

#### B. Hugo Pratt (`N = 149` originaux vendus, CA = `3,02 M€`) — **Nuance fine (validation sur les sommets, résistance des planches narratives N&B)**

| Sous-catégorie (support × technique) | $n$ | Médiane réelle 2025 | `Q25 – Q75` | Maximum |
|:---|---:|---:|---:|---:|
| **Illustration aquarelle / couleur** | **19** | **16 901 €** | `[7 509 ; 31 669]` | **376 138 €** |
| **Planche narrative N&B** | **63** | **13 447 €** | `[5 519 ; 25 361]` | 85 889 € |
| Couverture / projet | 11 | 10 282 € | `[4 200 ; 21 943]` | 260 022 € |
| Planche couleur / aquarelle | 32 | 7 648 € | `[3 031 ; 24 855]` | 65 000 € |
| Dessin / croquis N&B | 24 | 3 418 € | `[1 239 ; 8 635]` | 14 516 € |

* **Verdict statistique sur Pratt :**
  1. Les **aquarelles / illustrations couleur** dominent bien les sommets absolus (médiane **16 901 €**, record **376 138 €** ; **+394,5 %** face aux croquis N&B à `3 418 €`, **Mann-Whitney $p = 5{,}16 \times 10^{-5}$**).
  2. **Mais contrairement à Schuiten, elles ne distancent pas statistiquement ses planches narratives N&B en médiane** (`16 901 €` vs `13 447 €`, soit `+25,7 %`, **Mann-Whitney $p = 0{,}4887$, ns**). Autrement dit, aux enchères, la planche narrative N&B de *Corto Maltese* conserve un prestige propre très élevé — **le marché nuance donc Piette** : la prime aux formats proches des beaux-arts est écrasante chez Schuiten, mais plus équilibrée face aux planches narratives chez Pratt.

---

### 3.5 Stratification empirique des sept maisons de ventes *(I.4, p. 10, note 140)*

| Maison de ventes | Vacations | Taille médiane (lots/vente) | Part d'originaux | Prix médian réel originaux (`Q75`) |
|:---|---:|---:|---:|---:|
| **Christie's Paris** | 10 | 158 | **86,8 %** | **8 824 €** *(16 970 €)* |
| **Daniel Maghen Enchères** | 11 | 169 | **96,4 %** | **6 833 €** *(11 024 €)* |
| **Artcurial** | 80 | 179 | 41,9 % | **1 190 €** *(3 644 €)* |
| **Millon** | 9 | 274 | 41,5 % | 600 € *(1 500 €)* |
| **Coutau-Bégarie** | 36 | 422 | 44,2 % | 460 € *(1 040 €)* |
| **Tessier & Sarrou** | 87 | 406 | 21,4 % | 342 € *(723 €)* |
| **Vermot & Associés** | 56 | **542** | 28,8 % | **132 €** *(310 €)* |

* **Test global :** différence de prix entre maisons hautement significative (**Kruskal-Wallis $H = 10\,389{,}3$, $p < 10^{-300}$**). Ce tableau valide empiriquement le constat de terrain de Florian Bourguet (et permet de lever la prudence de la note 140 en p. 10).

---

## 4. Programme Associé

* Script reproductible : [`rapports_analyses/code_10b_tests_partie1.py`](../../scripts/analysis_legacy/code_10b_tests_partie1.py)
