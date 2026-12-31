> **Fiche de travail.** Les effectifs et les modèles peuvent varier selon la version. Voir les [résultats et les carnets associés](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html#fiches).

# Rapport d'Analyse 09 — Vision par Ordinateur sur les Planches Originales & Audit Humain en Aveugle

**Date :** 26 décembre 2026 *(resynchronisé à 100 % sur `Notebook 06`, IPC INSEE officiel, sans `has_rich_decor` ni `has_main_hero_closeup`, spécification principale SANS `maison` + contrôle AVEC `maison`)*  
**Données :** `planches_vision_features.parquet` (**11 027 planches propres** sur 5 maisons hors bug URL *Coutau-Bégarie*) & `validation_humaine_gold_standard.csv` (**50 planches annotées en aveugle**, 36 propres certifiées)  
**Notebook GitHub reproductible :** [`06_Vision_Ordinateur_Planches_Originales_et_Audit_Humain.ipynb`](../../notebooks/02_analyses/06_Vision_Ordinateur_Planches_Originales_et_Audit_Humain.ipynb)

---

## 1. Bilan de l'Audit Humain en Aveugle (`N = 36` planches propres, `Notebook 06` C3)

![Validation humaine en aveugle de l'extraction visuelle](../../figures/analyses/fig09d_audit_humain_vs_ia.webp)

* **6 critères audités et validés, retenus dans les régressions :**
  * **Nombre de cases (`num_panels`) :** Spearman $\rho = +0{,}834$ ($p = 2{,}61\times 10^{-10}$), $\text{MAE} = 1{,}97$ cases.
  * **Femme au 1er plan (`female_is_prominent`) :** accord `88,9 %`, $\kappa = +0{,}774$ ($p = 1{,}03\times 10^{-6}$).
  * **Couleur directe (`is_color`) :** accord `91,7 %`, $\kappa = +0{,}722$ ($p = 0{,}0001$).
  * **Bulles de texte (`has_speech_bubbles`) :** accord `86,1 %`, $\kappa = +0{,}591$ ($p = 0{,}0007$).
  * **Registre glamour / pin-up (`is_glamour_or_pinup`) :** accord `75,0 %`, $\kappa = +0{,}453$ ($p = 0{,}0097$).
  * **Crayonné / esquisse (`is_sketch_or_unfinished`) :** accord `91,7 %` (très peu de positifs dans l'échantillon de 36).
* **Variables écartées des conclusions validées :**
  * **Artefacts invalidés (4) :** `is_planche_tableau` ($\kappa = 0{,}015$, saturé à `92,4 %`), `has_large_panel` (`0,1 %`), `has_female_character` (`95,4 %`) et **`has_rich_decor`** ($\kappa = 0{,}106$, $p = 0{,}675$, non validé).
  * **Variables complémentaires non auditées à la main (4) :** **`has_main_hero_closeup`** (un modèle 3B générique ne connaissant pas les séries ne peut certifier l'identité du héros), `num_bubbles` (contrôle continu secondaire uniquement), `is_opening_plate_or_title`, `is_standalone_gag`.

---

## 2. Effet des 6 Critères Visuels Validés (`N = 7 381` planches, `438` auteurs, `Notebook 06` C5)

* **Contraste brut sur « 1 seule case » :** en brut, les `489` planches vendues d'une seule case atteignent `1 100 €` en médiane (`+49,5 %` vs `736 €` pour `5–7 cases`) et `76,7 %` de ventes — mais à auteur, année et surface constants, l'effet disparaît (`+5,0 %`, $p = 0{,}54$ sans maison ; `+0,6 %`, $p = 0{,}93$ avec maison).

| Critère visuel validé *(Réf. : 5–7 cases)* | **Prix FE SANS maison** *(principal)* | **$p$** | **Prix FE AVEC maison** *(robustesse)* | **$p$** | **Liquidité FE SANS maison** *(N=6 012)* | **$p$** |
|:---|---:|---:|---:|---:|---:|---:|
| **Couleur directe** | **+23,6 %** | **0,0003** | **+14,0 %** | 0,0210 | +1,15 pts | 0,6531 |
| **Registre glamour / pin-up** | **+23,3 %** | **0,0003** | **+15,8 %** | 0,0049 | +3,21 pts | 0,4837 |
| **Femme au 1er plan** | **+15,4 %** | **0,0002** | **+10,7 %** | 0,0040 | +1,81 pts | 0,3021 |
| **Présence de bulles de texte** | **-10,9 %** | **0,0001** | **-8,5 %** | 0,0009 | -0,18 pt | 0,9124 |
| **Crayonné / esquisse** | **-15,7 %** | **0,0021** | **-12,4 %** | 0,0077 | +1,37 pts | 0,5085 |
| **Planche 1 seule case** | +5,0 % | 0,5399 | +0,6 % | 0,9327 | +0,29 pt | 0,9279 |
| **Planche 2 à 4 cases** | -9,4 % | 0,0516 | **-10,3 %** | 0,0230 | -1,80 pts | 0,4493 |
| **Planche 8 cases et plus** | +4,7 % | 0,1025 | +4,2 % | 0,1060 | -1,89 pts *(avec M : **-2,64 pts**, p=0,049)* | 0,1687 |

* Effet continu du nombre de bulles (`log_bubbles`, sans maison) : **`-7,8 %/log` ($p = 1{,}43\times 10^{-7}$)**.

---

## 3. Interactions Couleur × Glamour et Couleur × Femme (`fig09c`, `Notebook 06` C7)

![Effet combiné Couleur directe × Glamour et Couleur directe × Femme](../../figures/analyses/fig09c_vision_interaction_glamour_femme_couleur.webp)

| Combinaison *(vs N&B sans sujet, N=7 381, 438 aut.)* | $n$ (auteurs) | **Effet SANS maison** | **IC 95 %** | **$p$** | **Effet AVEC maison** | **$p$** |
|:---|---:|---:|:---:|---:|---:|---:|
| **N&B + Glamour** | 155 (76) | **+15,6 %** | $[+0{,}7 ; +32{,}7]$ | 0,0401 | +7,8 % | 0,2270 |
| **Couleur sans glamour** | 973 (210) | **+22,3 %** | $[+9{,}1 ; +37{,}1]$ | 0,0006 | +12,7 % | 0,0369 |
| **Couleur + Glamour** | **67 (34)** | **+75,9 %** | **$[+42{,}5 ; +117{,}0]$** | **$1{,}41\times 10^{-7}$** | **+54,8 %** | **$2{,}69\times 10^{-6}$** |
| *Synergie pure (Wald)* | — | *+24,4 %* | — | *0,0614* | ***+27,3 %*** | ***0,0189*** |
| *Hors Top 5 CA (sans maison)* | — | ***+70,8 %*** | — | ***$2{,}11\times 10^{-7}$*** | — | — |
| **N&B + Femme 1er plan** | 1 302 (306) | **+12,6 %** | $[+4{,}0 ; +21{,}9]$ | 0,0033 | +7,9 % | 0,0300 |
| **Couleur sans femme** | 690 (177) | **+18,9 %** | $[+6{,}7 ; +32{,}5]$ | 0,0018 | +9,4 % | 0,0831 |
| **Couleur + Femme 1er plan** | **350 (110)** | **+53,1 %** | **$[+25{,}7 ; +86{,}4]$** | **$2{,}28\times 10^{-5}$** | **+36,2 %** | **0,0025** |
| *Hors Top 5 CA (sans maison)* | — | ***+41,9 %*** | — | ***$3{,}35\times 10^{-6}$*** | — | — |
