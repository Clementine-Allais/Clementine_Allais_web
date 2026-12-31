> **Fiche de travail.** Les effectifs et les modèles peuvent varier selon la version. Voir les [résultats et les carnets associés](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html#fiches).

# Rapport d'Analyse 10 — Monographie Économétrique de *Thorgal* : Supports, Évolution 2000–2026 et Contrôle par la Maturité Artistique de Rosinski

**Date :** 14 décembre 2026  
**Jeu de données :** `bd_master_standardise.parquet` (**Master v2**, euros constants 2025 déflatés par l'IPC INSEE) — sous-corpus chirurgical **Thorgal** de **311 lots** (**217 vendus**, CA réel cumulé **1,24 M€** sur 2000–2026), dont **283 lots série mère (Rosinski)** et **28 lots spin-offs / repreneurs** (*Les Mondes de Thorgal*)  
**Programme associé :** [`rapports_analyses/code_10_monographie_thorgal.py`](../../scripts/analysis_legacy/code_10_monographie_thorgal.py)

---

## 1. L'Idée et les Questions Testées

*Thorgal* (Grzegorz Rosinski & Jean Van Hamme, Le Lombard, depuis 1977) constitue un **laboratoire idéal** pour observer en miniature toutes les lois du marché de la BD aux enchères — et répond directement aux observations de Florian Bourguet (`1:03` & `1:12` : âge d'or graphique, rétention des œuvres récentes, décote des repreneurs et déclin des albums).

Nous menons une analyse monographique en **trois axes** :
1. **Hiérarchie des 6 types d'objets *Thorgal* :** comparer en prix réel 2025 et en liquidité les *Couvertures & Peintures originales Rosinski*, les *Planches originales Rosinski*, les *Dessins & Dédicaces*, les *Albums série mère*, les *Estampes / Para-BD* et les **Spin-offs / Repreneurs** (*Les Mondes de Thorgal* — De Vita, Surzhenko, Vignaux, Recht).
2. **Évolution temporelle 2000–2026 par support :** mesurer le divorce entre l'appréciation des originaux de Rosinski et la stagnation / perte de liquidité des albums imprimés.
3. **Effet de la période de maturité artistique de Rosinski & test de composition :** la baisse apparente des planches *Thorgal* en `2022–2026` (`19 162 € -> 12 089 €`, `-36,9 %`) est-elle une **vraie baisse de cote**, ou un **effet de composition** dû à la disparition temporaire des planches de l'**Âge d'or (T.4–12)** au profit de tomes plus tardifs ?

---

## 2. Cheminement Méthodologique et Audit Chirurgical du Sous-Corpus

### 2.1 Filtrage strict et reclassement de 10 œuvres originales de Rosinski mal classées
* **Exclusion stricte des autres séries de Rosinski** (*Le Grand Pouvoir du Chninkel*, *Complainte des Landes Perdues*, *Hans*, *Western*, *Skarbek*) et des faux amis textuels (*La Louve d'Arnac*, *Natacha la Louve*).
* **Séparation rigoureuse Série mère vs Spin-offs :** les lots *Les Mondes de Thorgal* (*Kriss de Valnor*, *La Jeunesse de Thorgal*, *Louve*) par De Vita, Surzhenko, Vignaux ou Robin Recht sont isolés (`28` lots), tout en préservant le **Tome 28 *Kriss de Valnor* (2004)** dessiné par Rosinski dans la série mère.
* **Correction documentée de 10 lots originaux Rosinski mal étiquetés dans le scraping brut** (détectés par inspection manuelle des lots $> 1\,500\,€$) : **6 peintures/couvertures originales** (huiles/gouaches/acryliques de `4 682 €` à `44 824 €`, ex. couverture T.2 *L'Île des Mers Gelées* à `37 458 €` classée à tort en `album`), **2 planches couleur directe du Tome 31 *Le Bouclier de Thor* (2008)** (`15 854 €` classée en `album` et `4 000 €` classée en `objet_3d`), et **3 dessins/dédicaces majeurs**. Ce nettoyage évite toute distorsion des moyennes/médianes d'albums et d'estampes.

### 2.2 Rejet des tranches arbitraires : modélisation 100 % continue + test de rupture endogène

Découper manuellement la carrière de Rosinski en tranches fixes (ex. `T.4–12` vs `T.9–16`) comporte un risque d'arbitraire. Pour éviter tout biais de découpage, nous estimons l'effet de l'avancement dans la série par **quatre méthodes économétriques sans seuil imposé a priori** sur le numéro de tome exact $t \in [1, 31]$ (`58/58` planches Rosinski renseignées) :
1. **Régression linéaire continue** en $t$ ;
2. **Régression log-quadratique continue** ($\ln t + (\ln t)^2$), permettant une courbe en cloche asymétrique dont le **sommet $t^*$ est estimé de manière endogène** par les données ;
3. **Spline cubique naturelle** (`df = 3`) et **modèle 100 % continu 2D** combinant temps continu ($\text{Année} + \text{Année}^2$) et tome continu ($\ln t + (\ln t)^2$) — **zéro tranche arbitraire sur aucun des deux axes** ;
4. **Scan de rupture structurelle endogène (Sup-Wald)** balayant systématiquement **chaque coupure possible** $c \in \{3, 4, \dots, 16\}$ (`T.1..c` vs `T.c+1..31`, à période de vente constante) pour laisser les données révéler elles-mêmes où se situe l'éventuelle rupture.

---

## 3. Conclusions Statistiques (Euros Constants 2025)

### 3.1 Hiérarchie des 6 segments d'objets *Thorgal* et divorce temporel 2000–2026

![Hiérarchie des 6 segments Thorgal et divorce temporel 2000-2026](../../figures/analyses/fig10a_thorgal_types_et_evolution.webp)

| Segment *Thorgal* *(2000–2026, euros constants 2025)* | Lots *(vendus)* | CA réel 2025 *(part)* | **Médiane 2025** *(Q25–Q75)* | Max 2025 | **Taux de vente** *(lots sains)* |
|:---|---:|---:|---:|---:|---:|
| **1. Couvertures & Peintures (Rosinski)** | 13 *(12)* | 264 469 € *(21,4 %)* | **17 011 €** *(7 635 – 37 964 €)* | 44 824 € | **87,5 %** *(n=8)* |
| **2. Planches originales (Rosinski)** | 70 *(58)* | **868 907 € *(70,2 %)*** | **11 541 €** *(6 553 – 21 258 €)* | **50 806 €** | **80,0 %** *(n=50)* |
| **3. Dessins & Dédicaces (Rosinski)** | 22 *(20)* | 69 592 € *(5,6 %)* | **1 681 €** *(547 – 5 866 €)* | 13 003 € | **90,0 %** *(n=20)* |
| **4. Albums BD (Série mère)** | 131 *(84)* | 22 540 € *(1,8 %)* | **133 €** *(85 – 312 €)* | 1 480 € | **69,8 %** *(n=106)* |
| **5. Estampes, Para-BD & Divers** | 47 *(28)* | 5 285 € *(0,4 %)* | **110 €** *(77 – 212 €)* | 1 066 € | 70,3 % *(n=37)* |
| **6. Spin-offs / Repreneurs (*Mondes de Thorgal*)** | 28 *(15)* | 6 823 € *(0,6 %)* | **512 €** *(83 – 714 €)* | 1 139 € | **53,6 %** *(n=28 ; albums **37,5 %**)* |
| *Tests globaux 6 segments* | *311 (217)* | *1 237 617 €* | **KW $H = 151{,}95$, $p = 5{,}13 \times 10^{-31}$** | — | **$\chi^2 = 10{,}84$, $p = 0{,}0547$** |

**Trois constats structurels immédiats :**
1. **Hyper-concentration de la valeur sur les originaux de Rosinski :** les 90 originaux vendus de Rosinski (planches + peintures/couvertures + dessins) pèsent **97,2 % du chiffre d'affaires total** (`1,20 M€` sur `1,24 M€`), alors que les 84 albums vendus ne représentent que **1,8 %** du CA !
2. **Décote vertigineuse des repreneurs (-93,9 %, $p = 5{,}41 \times 10^{-6}$) :** sur les planches originales, un repreneur des *Mondes de Thorgal* se négocie à **709 € médian ($n=8$)** contre **11 541 € ($n=58$)** pour Rosinski — un ratio de **16,3×** en faveur du créateur historique ! Sur les albums spin-offs, la liquidité tombe à **37,5 %**.
3. **Divorce temporel 2000–2026 entre Planches et Albums (Panneau B) :**
   * **Planches Rosinski :** médiane réelle multipliée par **3,7×** entre `2000–2011` (**5 162 €**) et `2017–2021` (**19 162 €**), puis repli brut à **12 089 €** en `2022–2026` (Kruskal-Wallis **$p = 0{,}0001$**, Spearman $\rho = +0{,}427$, **$p = 0{,}0008$**). Les **Dessins & Dédicaces** suivent exactement la même trajectoire (`602 € -> 8 289 € -> 2 031 €`, KW **$p = 0{,}0104$**, Spearman $\rho = +0{,}670$, **$p = 0{,}0012$**).
   * **Albums BD série mère :** le prix médian réel est totalement plat depuis 25 ans (`107 € -> 140 € -> 142 € -> 130 €`, KW $p = 0{,}957$), mais la **liquidité décroche significativement en `2022–2026`**, chutant de **77,6 %** (`2000–2021`, pic 82,8 % en 2012–2016) à **56,4 %** (**test exact de Fisher $p = 0{,}0287$ (*)**).

---

### 3.2 Modélisation 100 % continue (zéro seuil arbitraire), rupture endogène et démasquage de l'effet de composition

![Effet continu du numéro de tome et trajectoire temporelle 100 % continue des planches Thorgal](../../figures/analyses/fig10b_thorgal_maturite_et_evolution_controlee.webp)

#### A. Comparaison des modèles continus sans seuils arbitraires (Planches Rosinski, $N = 58$, erreurs-types robustes `HC3`)

| Spécification *(zéro tranche arbitraire de maturité)* | $R^2$ *(Adj-$R^2$)* | AIC | Effet continu du numéro de tome ($p$-value) | **Test Wald `2022–26` vs `2017–21`** *(stabilité récente)* |
|:---|---:|---:|:---|---:|
| **A. Linéaire continu $t$** *(+ périodes vente)* | 0,450 *(0,409)* | 113,8 | **-3,5 % par tome** (**$p = 0{,}0315$** *) | — |
| **B. Log-Quadratique $\ln t + (\ln t)^2$** *(+ périodes)* | 0,471 *(0,420)* | 113,6 | **Sommet endogène = Tome 4,1** ($\hat{\gamma}_2 = -0{,}264$, $p = 0{,}0918$ ; $p = 0{,}071$ hors T.31) | **-10,4 % *(p = 0,650, ns)*** *(hors T.31 : -4,9 %, p = 0,838)* |
| **C. Spline cubique naturelle (`df=3`)** *(+ périodes)* | 0,487 *(0,437)* | 111,9 | Courbe libre non paramétrique (pic T.4–9 puis décroissance) | **-7,6 % *(p = 0,743, ns)*** |
| **D. Modèle 100 % continu 2D** *($\text{Année}+\text{Année}^2$ & $\ln t+(\ln t)^2$)* | **0,522 *(0,486)*** | **105,8** | **Pic temporel endogène = `2020,2`** ($\hat{\beta}_1$ **$p = 2{,}01\times 10^{-5}$**, $\hat{\beta}_2$ **$p = 0{,}0035$**) ; pic tome = **T.4,15** | **Meilleur AIC global** *(zéro tranche sur les 2 axes)* |
| **E. Rupture endogène Sup-Wald** *(scan $c = 3\dots 16$)* | **0,545** | — | **Coupure optimale endogène après le Tome 12 (`T.1–12` vs `T.13+`) :** **-55,6 %** ($\|t\| = 4{,}70$, **$p = 2{,}67 \times 10^{-6}$**) | **-8,4 % *(p = 0,705, ns)*** |
| *Contre-test hypothèse alternative :* **`T.9–16` vs reste** | 0,363 | — | **-4,9 % ($p = 0{,}7855$, rejeté)** *(ex. T.15 Le Maître des Montagnes = 4 143 € médian, $n=7$)* | — |

#### B. Quatre enseignements majeurs (totalement indépendants de tout seuil arbitraire)

> **Note méthodologique — Qu'est-ce qu'un test de rupture endogène Sup-Wald (Andrews, 1993) et quelles sont ses hypothèses ?**  
> Pour éviter d'imposer à la main un découpage arbitraire (comme « T.4–12 » ou « T.9–16 »), la procédure **Sup-Wald** teste **l'une après l'autre toutes les coupures possibles** $c$ entre le Tome 3 et le Tome 16 (à chaque fois : *tomes $\le c$* contre *tomes $> c$*, à période de vente constante). Pour chaque coupure candidate, on calcule la statistique de Wald $W(c) = t(c)^2$ qui mesure la netteté de l'écart de prix entre l'avant et l'après, puis on retient le **supremum** (« Sup »), c'est-à-dire la frontière $c^*$ où la cassure statistique est maximale.  
> **Vérification des 5 hypothèses sur nos $N = 58$ planches :**  
> 1. *Correction du test multiple & petit échantillon :* parce que l'on sélectionne le maximum sur 14 coupures, la $p$-value ponctuelle naive (`2,67e-6`) sous-estime l'erreur de type I ; on la vérifie donc face à la valeur critique non-standard d'Andrews (1993) au seuil de 1 % ($W = 22{,}04 \gg 12{,}35$) et par un **test de permutation exact à taille finie** (2 000 permutations de `numero_tome` recalculant $\sup_c |t(c)|$ sans aucune hypothèse de normalité ni d'asymptotique : **3/2 000**, soit **$p_{\text{perm}} = 0{,}0020$**).  
> 2. *Rognage (*trimming* $\ge 15\,\%$ de chaque côté) :* vérifié à $c^* = 12$ avec **43 planches à gauche (`74,1 %`)** et **15 à droite (`25,9 %`)**.  
> 3. *Normalité & variance des résidus :* non rejetées en log-prix (Shapiro-Wilk $W = 0{,}968$, $p = 0{,}125$ ; Breusch-Pagan $\text{LM} = 1{,}27$, $p = 0{,}867$), avec erreurs-types robustes petit échantillon `HC3`.  
> 4. *Absence de confusion par les autres attributs :* en ajoutant `log(surface)` et `maison de prestige`, la coupure reste **exactement $c^* = 12$** (**`-55,3 %`**, $|t| = 5{,}05$, $W = 25{,}53$, $p_{\text{HC3}} = 4{,}36\times 10^{-7}$).  
> 5. *Forme fonctionnelle (marche d'escalier unique) :* hypothèse la plus forte du Sup-Wald, raison pour laquelle il est systématiquement croisé avec les modèles lisses (log-quadratique et spline cubique).

1. **Les données valident d'elles-mêmes la rupture après le Tome 12 (fin du cycle du *Pays Qâ*, 1987) et rejettent `T.9–16` :** en scannant toutes les coupures possibles $c = 3\dots 16$, aucune coupure avant le T.9 n'est significative ($p > 0{,}13$) ; la statistique $|t|$ atteint son **maximum absolu exactement entre le T.12 et le T.13** (**-55,6 %, $|t| = 4{,}70$, $p = 2{,}67\times 10^{-6}$**, $R^2 = 0{,}545$), doublée d'une chute significative de liquidité (`87,2 %` vendues sur `T.1–12` vs `54,5 %` sur `T.13+`, **Fisher $p = 0{,}0299$**). Inversement, l'hypothèse alternative d'une maturité située sur `T.9–16` est nettement rejetée ($p = 0{,}786$). En continu, la courbe log-quadratique situe le sommet endogène autour du **Tome 4,1** (*La Galère noire* / *Au-delà des ombres*, puis plateau haut jusqu'au T.12).
2. **Un résultat non-significatif riche d'enseignements sur la borne basse (`T.1–3` vs `T.4–12`) :** sur les 58 planches *Thorgal* seules, les tomes de genèse (`T.1–3`, $n=11$) affichent bien un retrait numérique d'environ `-25,4 %` (médiane `13 030 €` vs `16 252 €` sur `T.4–12`), mais **cet écart n'est pas statistiquement significatif** ($p = 0{,}268$, et aucune coupure Sup-Wald en début de série n'est significative). Loin d'être un simple « non-résultat », cette absence de décrochage net révèle une **tension entre deux forces opposées** en début de série culte : d'un côté la moindre maturité graphique pointée par Florian Bourguet (*« son style un peu américain »*), de l'autre la **prime historique et de rareté absolue attachée au Tome 1** (*La Magicienne trahie*, dont les 2 planches pures vendues atteignent `21 786 €` médian). C'est précisément pour cette raison que, sur *Thorgal* seul, l'effet de borne basse est amorti, alors qu'à l'échelle agrégée des **2 869 planches du corpus** (Rapport `01`, FE auteur), la décote des débuts de série (`T.2–3` à **-18,5 %**, **$p = 0{,}0007$**) ressort de façon hautement significative.
3. **La baisse apparente de `-36,9 %` en `2022–2026` reste un pur effet de composition, même sans aucune tranche de maturité :** en brut, la médiane recule de `19 162 €` (`2017–2021`) à `12 089 €` (`2022–2026`) parce que la part des tomes `T.4–12` chute de **64,0 % à 33,3 %**. Dès que l'on contrôle continûment par le numéro de tome, le recul `2022–2026 vs 2017–2021` **n'est plus du tout significatif**, quel que soit le modèle retenu : **-10,4 % ($p = 0{,}650$)** en log-quadratique (**-4,9 %, $p = 0{,}838$** hors T.31), **-7,6 % ($p = 0{,}743$)** en spline cubique, **-8,4 % ($p = 0{,}705$)** avec la rupture endogène T.12, et **+9,1 % ($p = 0{,}744$)** sur les 90 originaux Rosinski confondus ($R^2 = 0{,}672$).
4. **Trajectoire temporelle concave sans tranches (`Modèle 100 % continu 2D`, AIC = `105,8`, $R^2 = 0{,}522$) :** à numéro de tome constant, les planches *Thorgal* connaissent une forte ascension réelle des années 2000 jusqu'à un **pic / plateau endogène autour de `2020,2`** ($\hat{\beta}_1$ $p = 2{,}01\times 10^{-5}$, concavité $\hat{\beta}_2$ $p = 0{,}0035$), puis une **stabilisation haute** accompagnée d'un tarissement des volumes d'Âge d'or (gel du Prestige).

### 3.3 Dialogue direct avec Florian Bourguet (`1:11–1:12` & `0:50`) : ce que les données valident, ce qu'elles affinent et ce qu'elles ne peuvent pas encore prouver

* **Ce que disait Florian Bourguet mot pour mot :**
  * Sur la maturité des planches (`1:11–1:12`) : *« Tout le monde préfère la période entre le **tome 4 et le tome 12** »* (car sur les tomes 1–3 *« c'est quand il avait son style un peu américain »*), *« pour la plupart des collectionneurs, **ça s'arrête au tome 16** de Thorgal »*, et *« personne n'a envie d'avoir une planche du tome 25 »*.
  * Sur la saturation des collectionneurs de planches (`0:50`) : *« Et Rosinski, absolument tout le monde est servi parce que **Maghen a vendu 400 planches il y a deux ans, en galerie**. […] L'exceptionnel va se maintenir. »* *(Il mentionnait séparément le recul des tirages neufs d'albums en librairie de 200 000 à 30 000 exemplaires — phénomène d'édition primaire distinct des enchères de planches.)*
* **Ce que nos données confirment sur les planches originales :**
  1. **La rupture après le Tome 12 est prouvée de façon endogène** (scan Sup-Wald : `-55,6 %`, $p = 2{,}67 \times 10^{-6}$ ; liquidité `87,2 % -> 54,5 %`, Fisher $p = 0{,}0299$, tombant à `40,0 %` après le T.16), et l'hypothèse alternative `T.9–16` est rejetée ($p = 0{,}786$).
  2. **Nuance précise sur la borne gauche (`T.1–3` vs `T.4–12`) :** sur les 58 planches de *Thorgal* seules, les tomes `T.1–3` sont bien en retrait (`-25,4 %`), mais l'écart n'est pas significatif sur ce petit effectif ($n=11$, $p = 0{,}268$) à cause de 2 planches très rares du Tome 1 (`21 786 €` médian). C'est en revanche **hautement significatif à l'échelle du corpus complet des planches** (Rapport `01`, $N = 2\,869$ : `T.2–3` à `-18,5 %`, $p = 0{,}0007$).
  3. **Basculement de canal (hors effet post-expo non concluant écarté du rapport final) :** de 2019 à 2024, 100 % des planches *Thorgal* passées aux enchères dans nos 7 maisons (`14/14`) l'ont été chez *Daniel Maghen Enchères*. *(Note : le recul post-rétrospective galerie d'avril–mai 2025 étant trop court et non significatif — Poisson `2019–26 p = 0,60`, prix `MW p = 0,26` —, ce volet est volontairement écarté du rapport final.)*

---

## 4. Programme et Figures Associés

* **Script reproductible complet :** [`rapports_analyses/code_10_monographie_thorgal.py`](../../scripts/analysis_legacy/code_10_monographie_thorgal.py)
* **Figures HD produites (police Garamond) :**
  * [`rapports_analyses/fig10a_thorgal_types_et_evolution.png`](../../figures/analyses/fig10a_thorgal_types_et_evolution.webp)
  * [`rapports_analyses/fig10b_thorgal_maturite_et_evolution_controlee.png`](../../figures/analyses/fig10b_thorgal_maturite_et_evolution_controlee.webp)
