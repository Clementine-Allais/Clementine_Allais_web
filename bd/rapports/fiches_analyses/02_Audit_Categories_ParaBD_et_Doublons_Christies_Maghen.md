> **Fiche de travail.** Les effectifs et les modèles peuvent varier selon la version. Voir les [résultats et les carnets associés](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html#fiches).

# Rapport d'Analyse 02 — Audits de Fiabilité Post-Entretien : Reclassification `reproduction_ou_facsimile`, Biais Para-BD et Vérification Anti-Doublons Christie's / Daniel Maghen

**Date :** 13 décembre 2026 *(analyses menées le 12/12/2026, appliquées en production sur le Master)*  
**Jeu de données :** `bd_master_standardise.parquet` (sauvegarde pré-correctif : `bd_master_standardise_backup_avant_audit_repro.parquet`)  
**Notebook associé :** [`Etude_Invendus_Reventes_et_Audit_Categories.ipynb`](../../notebooks/02_analyses/02_Audit_Categories_Invendus_et_Normes_Vacations.ipynb) *(Section 1)*

---

## 1. L'Idée et les Hypothèses Testées

Lors de la présentation des premiers notebooks exploratoires à Florian Bourguet (*Vermot & Associés*), trois signaux d'alerte méthodologiques sont ressortis de son expertise de terrain :

1. **Anomalie sur `reproduction_ou_facsimile` (`0:17:08`) :** l'expert s'est étonné d'un volume et surtout d'un **prix moyen anormalement élevé (3 263 €)** dans la catégorie `reproduction_ou_facsimile` (notamment chez Vermot), suspectant une confusion avec des sérigraphies ou de véritables œuvres originales.
2. **Biais des objets Para-BD (`objet_3d`) sur les classements d'auteurs :** en mélangeant figurines *Pixi/Leblon-Delienne*, produits dérivés *Moulinsart* et planches originales, des auteurs patrimoniaux très déclinés en objets (*Hergé*, *Franquin*, *Uderzo*, *Peyo*) apparaissent artificiellement surreprésentés dans les maisons de flux Drouot.
3. **Risque de doublons entre Christie's Paris et Daniel Maghen Enchères :** l'expert ayant souligné que c'est le même opérateur (Daniel Maghen) qui animait les ventes Christie's puis ses propres ventes, il fallait vérifier que les mêmes vacations ou lots n'avaient pas été scrapés en double dans deux datasets distincts.

---

## 2. Cheminement Méthodologique

1. **Audit lexical de `reproduction_ou_facsimile` :** inspection des 1 974 lots initialement classés dans cette catégorie pour identifier les mots-clés déclencheurs, puis rédaction de règles déterministes hiérarchisées distinguant les véritables fac-similés/reproductions des œuvres originales portant la mention *« d'après »* ou *« hommage »* (qui sont des dessins/planches authentiques réalisés à la main par un artiste).
2. **Test de sensibilité Para-BD :** comparaison du Top 10 des auteurs en volume et en valeur (global et chez Vermot) *tous lots confondus* vs *œuvres originales seules* (`est_oeuvre_originale == True`).
3. **Contrôle croisé Christie's vs Daniel Maghen :** comparaison systématique des dates de vacations, des titres de ventes et des clés `(auteur, titre, dimensions, prix)` entre les 1 638 lots Christie's (2014–2024) et les 1 830 lots Daniel Maghen (2019–2025).

---

## 3. Conclusions Statistiques

![Audit catégories et biais Para-BD](../../figures/analyses/fig02_audit_categories_et_parabd.webp)

### 3.1 Reclassification majeure de `reproduction_ou_facsimile` (+1 100 originaux récupérés)
L'audit a confirmé pleinement l'intuition de Florian Bourguet : **47,6 %** des lots de cette catégorie y avaient été aspirés par le mot *« d'après »* et **33,7 %** par le mot *« hommage »*, capturant des centaines de dessins et planches authentiques.

| Indicateur | Avant audit | Après reclassification | Écart / Impact | Test & **$p$-value** |
|:---|---:|---:|:---|:---|
| **Volume `reproduction_ou_facsimile` (total)** | 1 974 lots | **720 lots** | **-1 254 lots (-63,5 %)** | — |
| **Dont chez Vermot & Associés** | 687 lots *(34,8 %)* | **136 lots** *(18,9 %)* | **-551 lots (-80,2 %)** | $\chi^2 = 62{,}22$, **$p = 3{,}07 \times 10^{-15}$** |
| **Prix moyen HT (médiane)** | 3 263 € *(300 €)* | **1 157 €** *(200 €)* | **Divisé par 2,8** | Mann-Whitney : **$p = 4{,}01 \times 10^{-7}$** |
| **Œuvres originales récupérées (`est_oeuvre_originale = True`)** | — | **+1 100 lots** | `+934` dessins, `+142` planches, `+24` couvertures | — |
| **Autres reclassements propres** | — | **+154 lots** | `+109` estampes/sérigraphies, `+45` albums | — |

### 3.2 Confirmation du biais Para-BD et règle des 3 périmètres
* Lorsque l'on retire le Para-BD (`objet_3d`, 6 609 lots) et les albums pour ne conserver que les **œuvres originales** (`est_oeuvre_originale == True`, 34 791 lots après audit), les classements changent radicalement : sur la Figure 02 Panneau B, les 5 grands noms patrimoniaux du Top Vermot (*Hergé, Franquin, Uderzo, Moebius, Peyo*) ne comptent en moyenne que **2,2 % d'œuvres originales**, contre **88,5 % pour *Greg*** ($\chi^2 = 2\,870{,}0$, **$p < 10^{-300}$**).
* **Règle méthodologique désormais gravée dans le projet :** toute cote d'auteur, indice hédonique ou régression sur le marché de l'art BD doit être scindé selon **trois périmètres hermétiques** :

```mermaid
flowchart TD
    M["Corpus Unifié Master<br/>(104 564 lots, 7 maisons)"]
    P1["PÉRIMÈTRE 1 : Œuvres Originales<br/>(est_oeuvre_originale == True : 34 791 lots)<br/>Planches, Couvertures, Dessins -> Marché de l'art pur"]
    P2["PÉRIMÈTRE 2 : Marché Imprimé<br/>(nature_lot == 'album' : 33 643 lots)<br/>Éditions originales & collections -> Marché bibliophilique"]
    P3["PÉRIMÈTRE 3 : Para-BD & Multiples<br/>(objet_3d, estampes, fac-similés, revues)<br/>Analysés à part pour éviter tout biais de cote auteur"]

    M --> P1
    M --> P2
    M --> P3

    style P1 fill:#1F4E79,stroke:#154360,color:#fff
    style P2 fill:#E67E22,stroke:#BA4A00,color:#fff
    style P3 fill:#7F8C8D,stroke:#566573,color:#fff
```

### 3.3 Zéro doublon entre Christie's Paris et Daniel Maghen Enchères
* Le croisement intégral des 10 vacations Christie's (2014–2024) et des 11 vacations Daniel Maghen Enchères (2019–2025) atteste **0 date commune** et **0 lot en double**.
* La remarque de l'expert correspond simplement au **changement d'enseigne de l'opérateur** à partir d'octobre 2019 (création de la maison Daniel Maghen Enchères en relais de sa collaboration antérieure avec Christie's). Les deux enseignes doivent donc être conservées distinctes dans la base.

| Maison | Période | Vacations | Lots | Dates communes | Doublons de lots |
|:---|:---|---:|---:|---:|---:|
| **Christie's Paris** | 2014–2024 | 10 | 1 638 | **0** | **0** |
| **Daniel Maghen Enchères** | 2019–2025 | 11 | 1 830 | **0** | **0** |

---

## 4. Notebooks Associés et Reproductibilité

* **Audit Avant/Après et graphiques de vérification :** [`Etude_Invendus_Reventes_et_Audit_Categories.ipynb`](../../notebooks/02_analyses/02_Audit_Categories_Invendus_et_Normes_Vacations.ipynb) *(Cellules 1 à 4)*
* **Notebooks exploratoires ré-exécutés sur le Master corrigé :** [`Exploration_Dataset_Master_BD.ipynb`](../../notebooks/02_analyses/01a_Exploration_Dataset_Master_BD.ipynb) & [`Etude_Positionnement_Vermot_Encheres_BD.ipynb`](../../notebooks/02_analyses/01b_Positionnement_Vermot_Encheres_BD.ipynb)
