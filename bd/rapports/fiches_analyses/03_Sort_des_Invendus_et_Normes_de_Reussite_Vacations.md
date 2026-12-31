> **Fiche de travail.** Les effectifs et les modèles peuvent varier selon la version. Voir les [résultats et les carnets associés](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html#fiches).

> **Note de réconciliation (26/12/2026) :** les chiffres définitifs de référence (synchronisés avec la Partie II) figurent dans [`02_Audit_Categories_Invendus_et_Normes_Vacations.ipynb`](../../notebooks/02_analyses/02_Audit_Categories_Invendus_et_Normes_Vacations.ipynb) (`2 344` invendus recyclés, `99,4 %` même maison, `173` vacations complètes, `ρ = +0,75 / +0,70`).

# Rapport d'Analyse 03 — Sort des Invendus Recyclés et Normes Professionnelles de Réussite d'une Vente aux Enchères

**Date :** 13 décembre 2026 *(analyses consolidées le 12/12/2026 sur le Master à jour)*  
**Jeu de données :** `bd_master_standardise.parquet` (périmètre sain anti-biais : **73 666 lots** avec `eligible_hurdle_stage1 == True`)  
**Notebook associé :** [`Etude_Invendus_Reventes_et_Audit_Categories.ipynb`](../../notebooks/02_analyses/02_Audit_Categories_Invendus_et_Normes_Vacations.ipynb) *(Sections 2 et 3)*

---

## 1. L'Idée et les Hypothèses Testées

Deux questions opérationnelles centrales soulevées lors de l'entretien avec Florian Bourguet structurent cette étude :

1. **Le sort des lots invendus (« recyclage ») :** lorsqu'un lot échoue en salle, les maisons de ventes tendent à le représenter ultérieurement. Peut-on tracer ces retours dans nos archives (en évitant le biais des ventes où les invendus sont invisibles), mesurer la fréquence d'une **baisse d'estimation**, son impact sur la **probabilité de vente au 2e passage**, et suivre son évolution selon le type d'objet et le cycle du marché (2005–2026) ?
2. **Les normes de réussite d'une vacation :** le seul « taux de lots vendus » (volume) peut être trompeur (notamment si les estimations sont bradées ou si une maison efface ses invendus en ligne). Comment identifier les vraies « ventes cartons » et quelles **normes complémentaires** permettent de juger rigoureusement la réussite commerciale d'une vacation ?

---

## 2. Cheminement Méthodologique

1. **Filtre anti-biais de survie web :** exclusion stricte d'Artcurial (invendus purgés), des 14 ventes Vermot non publiées et des 4 ventes Christie's à 100 % artificiel $\rightarrow$ analyse menée exclusivement sur `eligible_hurdle_stage1 == True` (**73 666 lots**) et sur **173 vacations saines de $\ge 50$ lots**.
2. **Appariement déterministe des invendus recyclés :** construction d'une clé normalisée `(auteur, titre nettoyé)` chronologiquement ordonnée afin de repérer un lot `est_vendu == False` réapparaissant à une date ultérieure, en mesurant le délai (en jours), le changement éventuel de maison, la variation d'estimation moyenne et le statut au 2e passage.
3. **Grille à 4 indicateurs de performance par vacation :**
   * **Norme 1 — Volume :** taux d'adjudication (`% de lots vendus`) ;
   * **Norme 2 — Valeur :** taux de réalisation en valeur (`CA marteau total / Somme des estimations moyennes`) ;
   * **Norme 3 — Chaleur des enchères :** `% des lots vendus au-dessus de l'estimation haute` (révélateur empirique des prix d'appel attractifs) ;
   * **Norme 4 — Structure / Concentration :** poids du Top 5 des lots dans le CA total et taille du catalogue.

---

## 3. Conclusions Statistiques

![Sort des invendus recyclés et normes de réussite des vacations](../../figures/analyses/fig03_invendus_recycles_et_normes_reussite.webp)

### 3.1 Traçabilité et mécanique des invendus recyclés (`2 324 paires` retrouvées)

```mermaid
flowchart LR
    I1["Lot Invendu (1er passage)<br/>2 324 paires retrouvées<br/>(99,7 % même maison | méd. 7,6 mois)"]
    D1["Estimation abaissée<br/>(58,5 % des cas | -22,2 % méd.)"]
    D2["Estimation maintenue<br/>ou relevée (41,5 % des cas)"]
    R1["Vendu au 2e passage :<br/>51,2 % (+17,2 pts)"]
    R2["Vendu au 2e passage :<br/>34,0 %"]

    I1 --> D1 --> R1
    I1 --> D2 --> R2

    style R1 fill:#27AE60,stroke:#1E8449,color:#fff
    style R2 fill:#C0392B,stroke:#922B21,color:#fff
```
* **Un recyclage quasi exclusivement intra-maison :** **2 318 cas (99,7 %)** réapparaissent dans la **même maison de ventes** contre seulement **6 cas (0,3 %)** dans une maison différente, après un délai médian de **230 jours (7,6 mois)**. *(Limite méthodologique : le matching textuel sous-estime les transferts inter-maisons lorsque la maison suivante réécrit intégralement le titre du lot — levier pour le futur matching visuel `DINOv2`).*
* **L'effet décisif de la baisse d'estimation :** les estimations sont revues à la baisse dans **58,5 % des représentations** (baisse médiane de **-22,2 %**). Cette concession fait bondir significativement la probabilité de vente au 2e passage (Figure 03 Panneau A : **34,0 % $\rightarrow$ 51,2 %**, +17,2 pts sur les paires strictes ; test $\chi^2 = 21{,}9$, **$p = 2{,}80 \times 10^{-6}$** sur l'échantillon étendu $n=3\,201$).
* **Hiérarchie par nature d'objet :** les œuvres originales subissent significativement plus d'invendus au 1er passage (**33,8 %** vs **24,5 %** pour les albums ; $\chi^2 = 513{,}9$, **$p = 8{,}79 \times 10^{-114}$**, car les vendeurs d'originaux — souvent vivants ou collectionneurs — fixent des prix de réserve plus rigides que les successions d'albums), mais les **planches et couvertures originales** sont les mieux recyclées au 2e passage (attente ~1 an, ajustement d'estimation de -14 % à -20 %, succès de **57,5 % à 60,0 %**).
* **Signal fort de durcissement du marché (2023–2026) :** non seulement le taux global d'invendus atteint un record historique en 2023–2025 (**34,5 %**), mais l'**efficacité du recyclage recule** entre 2015–2018 et 2023–2026 (**63,0 % $\rightarrow$ 40,9 %** sur les paires strictes ; test $\chi^2 = 3{,}8$, **$p = 0{,}0503$** sur l'échantillon étendu).

### 3.2 Les 4 normes de réussite et les deux modèles de « ventes cartons » (`N = 175 vacations saines`)
* **Repères médians du marché :** **72,6 %** en Volume | **73,7 %** en Valeur | **35,7 %** en Chaleur (`> estimation haute`).
* **Corrélations statistiques sur la Figure 03 Panneau B ($N = 175$ vacations $\ge 50$ lots) :**
  * **Volume vs Valeur :** $\rho_{\text{Spearman}} = +0{,}702$, **$p = 2{,}42 \times 10^{-27}$** — lien fort en moyenne, mais avec des divorces spectaculaires (ex. *Tessier & Sarrou Online 05/12/2021* : **96,5 %** en volume mais seulement **58,1 %** en valeur et **7,8 %** de chaleur).
  * **Chaleur (`> est. haute`) vs Valeur :** $\rho_{\text{Spearman}} = +0{,}748$, **$p = 1{,}16 \times 10^{-32}$** — meilleur marqueur empirique des prix d'appel attractifs qui déclenchent des batailles d'enchères.
* **Deux modèles gagnants distincts parmi les ventes au-dessus de 91 % de volume (et un contre-exemple) :**

| Modèle de vacation | Exemple emblématique | Lots | Est. médiane | Norme 1 : Volume | Norme 2 : Valeur (CA/Est.) | Norme 3 : Chaleur (> Est. haute) |
|:---|:---|---:|---:|---:|---:|---:|
| **Thématique / Prix d'appel** | *Tessier & Sarrou — Tintinomania 8* (2017) | 413 | 150 € | **92,7 %** | **136,3 %** | **59,7 %** |
| **Thématique / Prix d'appel** | *Tessier & Sarrou — Albums BD* (mai 2025) | 511 | 200 € | **93,7 %** | **156,8 %** | **66,4 %** |
| **Hyper-sélectif Prestige** | *Daniel Maghen* (nov. 2021) | 136 | 6 000 € | **97,1 %** | **114,0 %** | **49,2 %** |
| **Hyper-sélectif Prestige** | *Daniel Maghen* (juin 2024) | 129 | 6 000 € | **91,5 %** | **102,6 %** | **48,3 %** |
| **Contre-exemple *(liquidation)*** | *Tessier & Sarrou — Vente Online* (déc. 2021) | 373 | 125 € | 96,5 % | **58,1 %** | **7,8 %** |
| **Repère médian du marché** | *173 vacations saines (≥ 50 lots)* | — | — | **72,6 %** | **73,7 %** | **35,7 %** |

---

## 4. Notebook Associé et Reproductibilité

* **Notebook complet exécuté (4 graphiques embarqués) :** [`Etude_Invendus_Reventes_et_Audit_Categories.ipynb`](../../notebooks/02_analyses/02_Audit_Categories_Invendus_et_Normes_Vacations.ipynb) *(Sections 2 et 3, Cellules 5 à 12)*
