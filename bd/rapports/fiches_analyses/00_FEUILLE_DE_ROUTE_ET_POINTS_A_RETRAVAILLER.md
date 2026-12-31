> **Archive de travail.** Ce document décrit une étape de l’enquête. Pour les résultats mis à jour, voir les [carnets d’analyse](https://clementine-allais.github.io/Clementine_Allais_web/bd/#notebooks).

# 00 — Feuille de Route Globale : Ce qui est Fait, ce qu'il Reste à Retravailler, à Tester et à Rendre Rigoureux

**Dernière mise à jour :** 13 décembre 2026  
**Dossier de référence :** [`rapports_analyses/`](README_INDEX_RAPPORTS.md) | **Base Master actuelle :** `bd_master_standardise.parquet` (104 564 lots, 62 colonnes)

Ce document est le **tableau de bord critique** de l'étude. Il distingue clairement ce qui est **validé et reproductible** (Rapports `01` à `08`), ce qui doit être **corrigé/retravaillé en priorité** dans les données, ce qu'il reste à **tester de nouveau**, et les **vérifications de rigueur** à mener avant la rédaction finale du mémoire.

---

## 1. Synthèse de l'Acquis (Ce qui est déjà démontré et documenté)

| Rapport | Sujet couvert | Statut de maturité | Niveau de fiabilité actuel |
|:---:|:---|:---:|:---|
| [**01**](01_Effet_Numero_Tome_et_Courbe_Cloche_Thorgal.md) | Effet `numero_tome` (Albums EO vs Planches) & courbe en cloche *Thorgal* | **Validé** | Élevé (audit 50 lots = 94 %, 100 % Regex, 58 planches pures Rosinski) |
| [**02**](02_Audit_Categories_ParaBD_et_Doublons_Christies_Maghen.md) | Audit `reproduction_ou_facsimile`, biais Para-BD & doublons Christie's/Maghen | **Validé** | Très élevé (appliqué en dur sur le Master + sauvegarde backup) |
| [**03**](03_Sort_des_Invendus_et_Normes_de_Reussite_Vacations.md) | Sort des 2 324 invendus recyclés & grille des 4 normes de réussite | **Validé** | Élevé *(réserve : transferts inter-maisons sous-estimés sans matching visuel)* |
| [**04**](04_Cycle_Marche_Pic_2012_2014_et_Declin_Albums_EO.md) | Cycle 2005–2025, pic 2012–2014, déflation IPC 2025 & déclin des albums EO | **Validé** | Très élevé (6 figures HD + indices hédoniques FE + panier étalons hors neufs) |
| [**05**](05_Effet_Mort_Auteur_et_Inondation_Successorale.md) | Effet mort de l'auteur & typologie des inondations successorales | **Consolidé — à enrichir** | Bon *(à ré-estimer après refonte v2 Bédéthèque pour récupérer Greg, Gotlib, etc.)* |
| [**06**](06_Rarete_Dessinateurs_Vivants_et_Strategie_Estimation.md) | Rareté des dessinateurs vivants (`log_delai_jours`, `age`) & stratégie estimation | **Validé** | Élevé ($p < 10^{-5}$ et $p = 0{,}00027$, 226–921 auteurs, SE clusterisées) |
| [**07**](07_Ventes_Repetees_et_Decote_Reventes_Rapides.md) | Ventes répétées & décote sur reventes rapides (`0–1 an`) | **Exploratoire** | Moyen *(appariement texte+dimensions : faux positifs possibles $\rightarrow$ à certifier via `DINOv2`)* |
| [**08**](08_Barometre_Souffrance_Marche_par_Gamme_et_Problematique.md) | Baromètre de souffrance par gamme *ex-ante* & problématique générale | **Validé** | Très élevé (contrôle hors Vermot inclus, euros constants 2025, $p$-values complètes) |
| [**09**](09_Analyse_Vision_Planches_Originales.md) | Analyse Vision par Ordinateur (`Qwen2.5-VL`, 13 960 planches × Master v2) | **Validé — audit humain 50 pl. en attente** | Très élevé en FE auteur ($N=8\,467$, 349 auteurs, 3 artefacts VLM-3B filtrés, 3 tests de robustesse) |

---

## 2. Bloc A — Ce qu'il Faut Retravailler / Corriger dans les Données *(Priorité Haute — avant le Hurdle)*

### A1. Refonte v2 de l'appariement des auteurs Bédéthèque *(Étape 1 DÉTERMINISTE TERMINÉE ✅ — Étape 2 LLM optionnelle)*
* **Acquis (13/12/2026, `enrichir_auteurs_canoniques.py` v2) :**
  * **Global :** `62,2 %` $\rightarrow$ **`74,4 %`** (~77 746 lots, +12 663 lots nets).
  * **Œuvres originales :** `77,8 %` $\rightarrow$ **`88,6 %`** (~30 820 / 34 791, dont **92,2 % des planches originales** !).
  * **Albums :** `63,4 %` $\rightarrow$ **`80,8 %`** (+17,4 pts). **Tessier & Sarrou :** `39,8 %` $\rightarrow$ **`64,9 %`** (+25,1 pts ; **86,1 %** sur les originaux).
  * Correction de 5 IDs erronés hérités de la v1 (*Jijé, Tillieux, Jacobs, Tardi, Roba*), synchronisation des 10 colonnes Bédéthèque sur **100 % des ~77 746 lots** (vs 42 512 avant), et audit qualité 50 lots récupérés (**47/50 $\rightarrow$ 49/50 = 98 %** après patch chirurgical *Quick et Flupke* et *Luce ANDRÉ*).
* **Reste éventuel (Étape 2 optionnelle) :** évaluer sur le petit reliquat d'originaux encore non matchés (**~3 970 lots = 11,4 %**, dont une part d'animation, d'anonymes et d'illustrateurs hors Bédéthèque) si une passe LLM ciblée est encore nécessaire.

### A2. Correction en dur de la colonne `auteur_decede_au_moment_vente` *(TERMINÉE ✅)*
* Corrigé directement dans `enrichir_auteurs_canoniques.py` v2 : la colonne passe de **24 277** à **~77 908 lots renseignés** (`0.0` pour tous les auteurs toujours vivants).

### A3. Re-synchronisation rapide après A1 + A2 *(Priorité P1)*
* Relancer [`enrichir_numero_tome.py`](../../scripts/01_preparation/enrichir_numero_tome.py) et [`rapports_analyses/code_05_a_08_analyses_avancees.py`](../../scripts/analysis_legacy/code_05_a_08_analyses_avancees.py) (en particulier le Rapport `05` qui bénéficie désormais des 35 234 métadonnées Bédéthèque fraîchement synchronisées et de tous les nouveaux auteurs switchers).

---

## 3. Bloc B — Ce qu'il Reste à Tester de Nouveau *(Cœur Économétrique & Innovations)*

### B1. Le Grand Modèle Économétrique Hurdle en 2 Étapes + ML/SHAP *(Futur Rapport `09` — Priorité P0 après A1/A2)*
* **Étape 1 (Liquidité — Probit / Logit sur `eligible_hurdle_stage1 == True`) :**
  * *Probit 1 (sans estimation)* : effets intrinsèques (support, surface, dédicace, signature, technique, `numero_tome`, âge/décès de l'auteur, fraîcheur `log_delai_jours`, taille de vacation, position du lot dans la vente, année, maison).
  * *Probit 2 (avec stratégie d'estimation)* : ajout du résidu d'agressivité relative $\text{SurEst}_i = \ln(\text{Est. Basse}_i) - \ln(\widehat{E}_i)$ et du `spread` relatif (cf. Rapport `06`).
* **Étape 2 (Valorisation — MCO Hédonique à effets fixes auteur sur `ln(prix_reel_2025)`) :**
  * *Spec A (principale, sans estimation)* : mesure *ceteris paribus* de chaque attribut, avec interactions clés (`dédicace × support`, `post_mort × choc_volume_annuel`, `surface × nature_lot`).
  * *Spec B (avec estimation)* : déterminants de la « surprise d'enchère ».
* **Complément non-linéaire (`LightGBM + SHAP`) :** vérification des effets de seuil (surface, âge, position dans le catalogue, taille de vacation) et confrontation systématique avec les propos de Florian Bourguet.

### B2. Exploitation des 15 Variables de Vision par Ordinateur (`planches_vision_features.parquet`) *(Futur Rapport `10`)*
* Une fois l'inférence Colab GPU achevée dans [`Pipeline_Vision_Planches_BD_Colab.ipynb`](../../notebooks/01_collecte/Pipeline_Vision_Planches_BD_Colab.ipynb) :
  1. **Validation humaine obligatoire (Étape 7 Colab) :** annotation manuelle en aveugle sur **50 planches** $\rightarrow$ calcul du Kappa de Cohen, Spearman (`num_panels`, `num_bubbles`) et F1 (`has_woman`, `is_color`, `is_planche_tableau`).
  2. **Tests économétriques intra-auteur (FE Auteur + Surface + Année + Maison) :**
     * Effet **planche-tableau** (1 case / grande case) et nombre de cases (`num_panels`) sur la liquidité et le prix ;
     * Effet de la **présence / absence de bulles de texte** (`has_speech_bubbles`, `num_bubbles`) ;
     * Effet de la **couleur directe vs noir & blanc** ;
     * Test du **triptyque de Bourguet** sur les planches à faible nombre de cases (présence féminine / héroïne, cadrage, registre sensuel).

### B3. Certification Visuelle des Ventes Répétées & Invendus Inter-Maisons (`DINOv2` / `CLIP`) *(Futur Rapport `11`)*
* Concevoir un notebook Colab GPU rapide (`~3–5 min` sur les 15 000+ visuels) calculant les embeddings visuels `DINOv2` intra-auteur pour :
  1. **Certifier à 100 %** les paires de ventes répétées (en éliminant les faux positifs de dimensions identiques et en capturant les reventes inter-maisons où le titre a été réécrit) ;
  2. **Construire un véritable indice de ventes répétées** (Case-Shiller / Mei & Moses) et re-tester rigoureusement la décote sur reventes rapides (`0–1 an`) ;
  3. **Mesurer la vraie part des invendus recyclés d'une maison à une autre** (actuellement sous-estimée à 0,3 % par le matching textuel du Rapport `03`).

### B4. Hypothèses Complémentaires Spécifiques à Tester *(Optionnel / Valorisation du Mémoire)*
* **Effet Pseudonyme vs Nom civil :** comparer en intra-personne (`createur_personne_physique` fixe vs `auteur_canonique` variable) si signer sous pseudonyme (*Moebius* vs *Jean Giraud* et autres auteurs à double signature) modifie la liquidité et le prix.
* **Extraction LLM ciblée de l'état matériel des albums (`Neuf / TBE / BE / Moyen / Restauré`) :** permettrait de contrôler finement l'état physique dans la régression des albums EO (aujourd'hui approché uniquement par l'exclusion regex des « états neufs »).
* **Facteurs de consécration institutionnelle (si enrichissement externe ajouté) :** Grand Prix d'Angoulême (test intra-auteur avant/après récompense), expositions muséales, nombre de traductions.

---

## 4. Bloc C — Ce qu'il Faut Rendre Encore Plus Rigoureux *(Standards Académiques)*

1. **Batterie de tests de robustesse systématiques sur chaque grande régression :**
   * *Double clustering* des écarts-types (par **auteur** et par **vacation `vente_id`**) ;
   * *Sensibilité aux outliers* : estimations avec et sans le **Top 1 %** des prix et avec/sans le **Top 5 des auteurs** (*Hergé*, *Uderzo*, *Franquin*, *Giraud/Moebius*, *Bilal*) ;
   * *Sensibilité aux maisons* : estimations de liquidité **avec et sans Vermot** (déjà amorcé dans le Rapport `08`, à généraliser au Probit Hurdle).
2. **Spécification causale plus fine de l'Effet Mort (Rapport `05`) :**
   * Remplacer le seul découpage par médiane pré-décès par une **interaction directe `post_mort × choc_flux_annuel`** ($\text{vol}_{\text{après}}/\text{vol}_{\text{avant}}$) pour démontrer statistiquement que c'est le choc d'offre successoral — et non le décès en soi — qui gouverne la baisse ou la hausse des prix.
3. **Contrôle du biais de sélection sur `numero_tome` (Rapport `01`) :**
   * Vérifier que les planches avec `numero_tome` identifié (25,1 %) ne diffèrent pas systématiquement des planches non annotées (ou documenter explicitement que l'analyse porte sur les séries numérotées / 22 grandes séries classiques).
4. **Traçabilité 100 % reproductible, charte typographique Garamond, $p$-values systématiques et absence de chiffres orphelins :**
   * **Règle graphique permanente (13/12/2026) :** toutes les figures du projet — et de tous les projets futurs — sont rendues en police **Garamond** (`font.family = "serif"`, `font.serif = ["Garamond", "Georgia", "DejaVu Serif", "DejaVu Sans"]`, `mathtext.fontset = "stix"`).
   * **Règle statistique permanente (13/12/2026) :** **chaque test statistique, comparaison de groupes et graphique** présenté dans un rapport doit systématiquement être accompagné de sa **$p$-value exacte** (et du nom du test employé : Mann-Whitney, Kruskal-Wallis, $\chi^2$, Fisher, Wilcoxon, Spearman, OLS/Probit clusterisé), reproductible via [`calcul_pvalues_tous_rapports.py`](../../scripts/analysis_legacy/calcul_pvalues_tous_rapports.py).
   * Règle maintenue : chaque nouvelle conclusion statistique produit un rapport numéroté dans `rapports_analyses/` rattaché à un script ou notebook versionné, avec mention systématique de la taille d'échantillon ($N$), de la base monétaire (**euros constants 2025 IPC INSEE**), du périmètre exact (`est_oeuvre_originale`, `eligible_hurdle_stage1`) et des limites.
   * Rappeler clairement les **limites de périmètre** dans le mémoire final : hors ventes de gré à gré en galerie, hors Belgique, hors province généraliste, et rareté invisible hors-enchères (rétention d'atelier type *Bourgeon*, travail numérique).

---

## 5. Ordre d'Exécution Recommandé (Chemin Critique)

```mermaid
flowchart LR
    A1["1. Refonte v2 Auteurs Bédéthèque<br/>+ Fix auteur_decede_au_moment_vente<br/>(Local, ~15s + audit 50 lots)"]
    A2["2. Re-sync rapide<br/>(numero_tome + Rapport 05 Effet Mort)"]
    B1["3. Grand Modèle Hurdle<br/>(Probit 1&2 + MCO FE Spec A&B + SHAP)<br/>-> Rapport 09"]
    B2["4. Intégration Vision Colab<br/>(15 vars + audit humain 50 planches)<br/>-> Rapport 10"]
    B3["5. Matching Visuel DINOv2<br/>(Ventes répétées + invendus inter-maisons)<br/>-> Rapport 11"]

    A1 --> A2 --> B1 --> B2 --> B3
```
