> **Fiche de travail.** Les effectifs et les modèles peuvent varier selon la version. Voir les [résultats et les carnets associés](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html#fiches).

> **Note de réconciliation (26/12/2026) :** l'ensemble des courbes, de l'indice hédonique et des tests *Blueberry* (`238 → 115 €`) / *Espadon* (`648 → 312 €`) sur l'IPC officiel INSEE figure désormais directement dans [`03_Cycle_Marche_IPC_2025_et_Declin_Albums.ipynb`](../../notebooks/02_analyses/03_Cycle_Marche_IPC_2025_et_Declin_Albums.ipynb).

# Rapport d'Analyse 04 — Cycle de Marché (Pic 2012–2014), Déflation IPC 2025 et Déclin Structurel des Albums EO

**Date :** 13 décembre 2026 *(analyses consolidées et exécutées le 12/12/2026 sur le Master à jour)*  
**Jeu de données :** `bd_master_standardise.parquet` (corpus 2000–2025 : **98 138 lots**, dont **22 994 originaux vendus** et **22 775 albums vendus**, déflatés en euros constants 2025 via l'IPC annuel INSEE)  
**Notebook associé :** [`Visualisation_Cycle_Marche_Pic_2012_2014_et_Albums.ipynb`](../../notebooks/02_analyses/03_Cycle_Marche_IPC_2025_et_Declin_Albums.ipynb)

---

## 1. L'Idée et les Hypothèses Testées

Trois dynamiques macroéconomiques évoquées dans la littérature et dans l'entretien avec Florian Bourguet (`1:03:26–1:04:16`) sont testées ici en **pouvoir d'achat réel (euros constants 2025)** :

1. **Visualisation du pic 2012–2014 :** l'essor médiatique de l'artification de la BD (records Hergé/Artcurial, arrivée de Christie's en 2014) se traduit-il par un pic identifiable dans nos archives d'enchères ?
2. **Déclin structurel de l'album imprimé (« collections de morts ») :** l'afflux de collections issues de successions combiné au vieillissement des acheteurs fait-il baisser les prix réels des albums en édition originale (EO), et cet effritement touche-t-il différemment le très haut de gamme (*Tintin*) et le milieu de gamme (*Thorgal*, *Blueberry*, autres EO) ?
3. **Vérification « hors états neufs » sur un panier d'albums étalons :** suivant la consigne explicite de Bourguet (`1:04:16`), retirer les états « neufs » (qui tirent artificiellement les moyennes vers le haut) confirme-t-il la baisse réelle sur des titres rigoureusement identiques ?

---

## 2. Cheminement Méthodologique

1. **Déflation monétaire permanente (IPC INSEE) :** ajout dans le Master de `ipc_france_base2015`, `prix_reel_2025` et `estimation_reelle_2025` selon $\text{Prix réel}_{2025} = \text{Prix HT}_t \times \frac{\text{IPC}_{2025}}{\text{IPC}_t}$. Cela neutralise l'inflation cumulée (~+37 % depuis 2005, dont +15 % sur 2021–2024) qui créait une **illusion nominale** sur les prix des albums.
2. **Construction de deux indices hédoniques réels (Base 100 = 2008) :** régression de $\ln(\text{prix\_reel\_2025})$ sur les indicatrices annuelles avec **effets fixes Auteur + Maison + Nature** afin de corriger le biais de composition (retrait progressif d'Artcurial sur les albums au profit de Vermot/Tessier & Sarrou) :
   * **Originaux :** $N = 17\,003$ lots, $R^2 = 0{,}706$ ;
   * **Albums EO :** $N = 7\,463$ lots, $R^2 = 0{,}420$.
3. **Panier d'albums EO étalons hors états neufs :** extraction des albums unitaires hors mentions « état neuf / proche du neuf / TBE+ » sur les titres à effectifs statistiquement suffisants (*Blueberry / Fort Navajo*, *La Marque jaune*, *Le Secret de l'Espadon*, *Tintin au Congo*, *Tintin en Amérique*, *Le Sceptre d'Ottokar*, *Le Lotus bleu*, *L'Île Noire*), après constat d'un effectif nul sur *Thorgal — Le Maître des montagnes* en album (0 album vendu, 7 planches).

---

## 3. Conclusions Statistiques

```mermaid
flowchart LR
    P1["2005–2011<br/>Émergence<br/>Albums & Originaux<br/>progressent ensemble"]
    P2["2012–2014<br/>Pic CA & Bascule<br/>CA réel : 15,8 M€ (2014)<br/>Artification & Christie's"]
    P3["2015–2022<br/>Grande Divergence<br/>Originaux : Indice 203,5<br/>Albums EO : stagnation réelle"]
    P4["2023–2025<br/>Maturité & Correction<br/>Originaux : 139,0 (-31,7 %)<br/>Albums EO : 54,6 (-45,4 %)"]

    P1 --> P2 --> P3 --> P4

    style P2 fill:#E67E22,stroke:#BA4A00,color:#fff
    style P3 fill:#1F4E79,stroke:#154360,color:#fff
    style P4 fill:#C0392B,stroke:#922B21,color:#fff
```

![Cycle du chiffre d'affaires réel 2005–2025](../../figures/cycle_marche/01_cycle_ca_reel_2005_2025.webp)

![Indice hédonique réel Originaux vs Albums EO](../../figures/cycle_marche/02_indice_hedonique_reel_originaux_vs_albums.webp)

### 3.1 Le pic 2012–2014 et la grande divergence Originaux vs Albums EO
* **Chiffre d'affaires réel (2005–2025) :** le CA marteau réel bondit de **10,3 M€ en 2012** jusqu'au **pic historique de 15,8 M€ en 2014** (second sommet à **15,5 M€ en 2016**), avant de refluer dans les années récentes.
* **Trajectoire comparée des indices hédoniques réels à qualité et maison constantes (Base 100 = 2008) :**

| Année | Indice Réel Originaux *(N=17 003, R²=0,706)* | Indice Réel Albums EO *(N=7 463, R²=0,420)* | Lecture du cycle |
|:---:|---:|---:|:---|
| **2008** | 100,0 | 100,0 | Année de référence |
| **2012** | 123,3 | 66,8 | Amorce de la divergence |
| **2013–2014** | **147,3 / 145,5** | **69,6 / 70,5** | **Bascule 2012–2014 :** les originaux décrochent durablement des albums |
| **2015–2018** | **177,3 – 182,2** | **65,2 – 89,3** | Plateau haut post-artification des originaux |
| **2021–2022** | **198,6 / 203,5** | **81,7 / 70,2** | **Sommet post-Covid des originaux** (Base 203,5 en 2022) |
| **2023–2024** | 192,1 / 178,6 | 53,9 / 58,1 | Retournement progressif en valeur réelle |
| **2025** | **139,0** *(-31,7 % vs 2022)* | **54,6** *(-45,4 % vs 2008)* | Correction sévère des originaux ; érosion longue des albums |

* **Tests de significativité sur les indices hédoniques réels (Master v2, SE clusterisées par auteur, [`calcul_pvalues_tous_rapports.py`](../../scripts/analysis_legacy/calcul_pvalues_tous_rapports.py)) :**
  * **Œuvres originales ($N = 18\,463$) :** hausse **2014 vs 2008 = +35,6 % ($p = 0{,}0001$)** ; sommet **2022 vs 2008 = +92,8 % ($p = 2{,}07 \times 10^{-13}$)** ; correction récente **2025 vs 2022 = -28,3 % (test de Wald : $p = 4{,}66 \times 10^{-7}$)**.
  * **Albums EO ($N = 8\,903$) :** décrochage **2014 vs 2008 = -28,5 % ($p = 3{,}87 \times 10^{-6}$)** ; rebond ponctuel post-Covid 2021–2022 ($p = 0{,}749$) puis repli 2025 vs 2022 (-11,8 %, $p = 0{,}361$ — l'indice agrégé FE amortit le recul à cause des pièces *Tintin* d'exception, d'où l'intérêt du contrôle sur le panier d'étalons hors états neufs ci-dessous).

### 3.2 Déclin structurel, illusion nominale et polarisation des albums EO

![Albums nominaux vs réels IPC 2025](../../figures/cycle_marche/05_albums_nominaux_vs_reels_ipc.webp)

![Panier d'albums EO étalons hors états neufs](../../figures/cycle_marche/06_panier_albums_eo_etalons_hors_neufs.webp)
* **Effondrement du poids économique de l'album :** la part des albums dans le CA global tombe de **29,8 %** à **9,2 %**, et leur taux de vente recule de **90,6 % à 67,1 %**.
* **Illusion nominale démontrée :** en euros courants (nominaux), les prix médians d'albums semblent stagner sur 2018–2024 ; une fois déflatés par l'IPC INSEE, la perte de valeur réelle apparaît nettement.
* **Polarisation par gamme :**
  * Le **milieu et bas de gamme EO** s'effondre (médiane divisée par plus de deux : 160 € $\rightarrow$ 65 € ; *Thorgal* EO : pic à 235 € puis reflux à 150 €).
  * **Surprise sur *Tintin* EO :** même *Tintin* recule en médiane (450–480 € $\rightarrow$ 280 €), mais conserve la **meilleure liquidité (78,4 %)** et un maintien/rebond sur le très haut de gamme d'exception (Q95 = 5 000 €).
* **Confirmation à titre identique sur le panier d'étalons EO hors états neufs (2005–2016 vs 2020–2025, tests de Mann-Whitney, Figure `06`) :**

| Album EO étalon *(hors états neufs)* | Effectifs *(2005–16 $\rightarrow$ 2020–25)* | Médiane réelle 2025 *(Avant $\rightarrow$ Après)* | Variation | **$p$-value *(Mann-Whitney)*** |
|:---|---:|---:|---:|---:|
| ***Blueberry* — Albums EO (tous)** | $114 \rightarrow 28$ | 238 € $\rightarrow$ 115 € | **-51,7 %** | **$5{,}05 \times 10^{-5}$ (***)** |
| ***Le Secret de l'Espadon*** *(Jacobs)* | $28 \rightarrow 21$ | 650 € $\rightarrow$ 313 € | **-51,8 %** | **$0{,}0070$ (**)** |
| ***L'Île Noire*** *(Hergé)* | $49 \rightarrow 18$ | 1 935 € $\rightarrow$ 959 € | **-50,5 %** | **$0{,}0553$ *(marg.)*** |
| ***Tintin au Congo*** *(Hergé)* | $60 \rightarrow 30$ | 968 € $\rightarrow$ 774 € | **-20,0 %** | **$0{,}0651$ *(marg.)*** |
| ***Le Lotus bleu*** *(Hergé)* | $51 \rightarrow 15$ | 1 149 € $\rightarrow$ 362 € | -68,5 % | 0,1260 *(ns)* |
| ***La Marque jaune*** *(Jacobs)* | $13 \rightarrow 11$ | 544 € $\rightarrow$ 398 € | -26,8 % | 0,2024 *(ns)* |
| ***Le Sceptre d'Ottokar*** *(Hergé)* | $52 \rightarrow 16$ | 610 € $\rightarrow$ 332 € | -45,6 % | 0,3817 *(ns)* |
| ***Tintin en Amérique*** *(Hergé)* | $51 \rightarrow 29$ | 774 € $\rightarrow$ 854 € | +10,4 % | 0,7186 *(ns)* |

---

## 4. Notebook et Graphiques Associés

* **Notebook exécuté (6 graphiques embarqués) :** [`Visualisation_Cycle_Marche_Pic_2012_2014_et_Albums.ipynb`](../../notebooks/02_analyses/03_Cycle_Marche_IPC_2025_et_Declin_Albums.ipynb)
* **6 figures HD exportées dans `graphiques_cycle_marche/` :**
  1. [`01_cycle_ca_reel_2005_2025.png`](../../figures/cycle_marche/01_cycle_ca_reel_2005_2025.webp)
  2. [`02_indice_hedonique_reel_originaux_vs_albums.png`](../../figures/cycle_marche/02_indice_hedonique_reel_originaux_vs_albums.webp)
  3. [`03_quantiles_reels_polarisation.png`](../../figures/cycle_marche/03_quantiles_reels_polarisation.webp)
  4. [`04_declin_albums_eo_par_gamme_reel.png`](../../figures/cycle_marche/04_declin_albums_eo_par_gamme_reel.webp)
  5. [`05_albums_nominaux_vs_reels_ipc.png`](../../figures/cycle_marche/05_albums_nominaux_vs_reels_ipc.webp)
  6. [`06_panier_albums_eo_etalons_hors_neufs.png`](../../figures/cycle_marche/06_panier_albums_eo_etalons_hors_neufs.webp)
