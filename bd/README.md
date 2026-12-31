# La planche de bande dessinée ou unicité reproductible
**Ventes aux enchères de bande dessinée en France (2000–2026) — Données, code et carnets de calcul**

*Clémentine Allais & Aristide Martin — Université Paris Sciences et Lettres (PSL), décembre 2026*  
Site compagnon de l'étude : https://clementine-allais.github.io/Clementine_Allais_web/bd/

[Article intégral](documents/article.pdf) · [Sources LaTeX de l’article](documents/sources-tex.zip) · [Annexe](documents/methode.pdf) · [Entretien](documents/entretien.txt) · [Galerie](https://clementine-allais.github.io/Clementine_Allais_web/bd/resultats.html) · [Au-delà de l’article](https://clementine-allais.github.io/Clementine_Allais_web/bd/complements.html) · [Fiches](rapports/fiches_analyses/README_INDEX_RAPPORTS.md) · [Citation](CITATION.cff)

---

Les [données des cinq graphiques complémentaires](donnees/complements.csv) reprennent les résultats des carnets 01a (cellules 7 et 8), 01b (6), 03 (6) et 05 (8). La première figure distingue les lots selon que les deux bornes de l’estimation sont identiques ou distinctes. Les cellules sont numérotées comme dans le lecteur en ligne, en comptant uniquement les cellules de code à partir de 1. Les taux des trois premières figures s’obtiennent en divisant les effectifs de chaque modalité par le total du groupe.

## 1. Présentation du corpus
Ce dépôt rassemble les scripts de collecte, les [sept fichiers détaillés et les carnets adaptés](diffusion/README.md), l’extrait simplifié et les séries agrégées, le protocole d'analyse d'images par vision par ordinateur (`Qwen2.5-VL-3B-Instruct`), l'audit humain en aveugle et les **9 carnets de calcul** qui documentent les calculs de l’étude. Les figures et les effectifs se rapportent aux versions fournies fin décembre. Les documents de travail antérieurs peuvent employer d’autres échantillons.

* **Périmètre :** `104 564` lots issus de `289` vacations spécialisées organisées par `7` maisons de ventes françaises (`Artcurial`, `Christie's Paris`, `Coutau-Bégarie`, `Daniel Maghen Enchères`, `Millon`, `Tessier & Sarrou`, `Vermot & Associés`), de 2000 à 2026.
* **Déflation :** dans la base enrichie, les prix marteau (hors frais) et estimations réelles sont exprimés en **euros constants de 2025** selon la série officielle annuelle de l'IPC France de l'INSEE (`base 100 = 2015`, `2025 = 120,95`). L’indice de 2026 est provisoire. Le carnet 03 s’arrête en 2025.

---

## 2. Arborescence & correspondance Notebooks ↔ Article

| Carnet (`notebooks/02_analyses/`) | Contenu analytique | Repères dans les fichiers de travail |
| :--- | :--- | :--- |
| `01a_Exploration_Dataset_Master_BD.ipynb` | Audit descriptif global des `104 564` lots et `62` variables | Cadrage corpus, Tableau 1 |
| `01b_Positionnement_Vermot_Encheres_BD.ipynb` | Étude dédiée Vermot & Associés (vacations non publiées, biais para-BD) | § II.1.1 (taux de vente observé `55 %`) |
| `02_Audit_Categories_Invendus_et_Normes_Vacations.ipynb` | Reclassification `1 100` originaux, `2 344` invendus recyclés, `173` vacations | § II.1.1, § II.2.2 |
| `03_Cycle_Marche_IPC_2025_et_Declin_Albums.ipynb` | Chiffre d'affaires réel, indice hédonique (`N = 18 051` / `8 988`), albums EO | **Fig. 7** (`fig_07`) |
| `04_Tests_Descriptifs_Partie1_Formats_Concentration_Reprises_Piette.ipynb` | 4 formats, Gini `0,956`, 5 séries reprises, Schuiten vs Pratt, 7 maisons | **Fig. 1**, **Fig. 4**, **Fig. bonus** |
| `05_Effet_Tome_Deces_Rarete_Reventes_et_Souffrance_Gamme.ipynb` | Rang du tome (auteur & auteur × série sur 22 séries), décès (`91`/`129`), fraîcheur, âge, baromètre par gamme | **Fig. 8 / 8b**, **Fig. 9**, **Fig. 15 / 15b** |
| `06_Vision_Ordinateur_Planches_Originales_et_Audit_Humain.ipynb` | Audit humain en aveugle (`N = 36` propres), 6 critères validés (`N = 7 381`), synergies Couleur × Femme / Glamour | **Fig. 11**, **Fig. 12 / 12b** |
| `07_Monographie_Thorgal_Continu_et_SupWald.ipynb` | Monographie *Thorgal* (`N = 58`), régression continue 2D, rupture endogène + 2 000 permutations | **Fig. 16**, **Fig. Thorgal T.12** |
| `08_Modele_Hurdle_SHAP_et_Residus_Originaux.ipynb` | Modèle en deux étapes (sans/avec `maison` & hors Artcurial), décomposition Shapley-Owen `100 %`, prévision `2023–2026`, examen des écarts | **Fig. 13 / 13b**, **Fig. Hurdle** |

---

## 3. Vérifier l’extrait simplifié

Depuis le dossier `bd`, lancer avec Python 3.9 ou ultérieur, sans installer de dépendances supplémentaires.

```sh
python code/verifier.py
```

Le script lit directement [lots-csv.zip](donnees/lots-csv.zip). Il contrôle les clés, la couverture de 104 564 lots, les 289 vacations de sept maisons, les 73 858 prix publiés, le périmètre des 73 666 lots utilisés pour les taux, les 11 331 ventes sur 20 606 lots de Vermot et les cinq résultats de l’étude de Thorgal (tableau 4 et figure 17). Il crée ou remplace `vacations.csv` dans le dossier courant. Comparer à [la version de référence](donnees/vacations.csv) et à [la sortie attendue](code/attendu.txt).

Pour contrôler les téléchargements depuis `bd` sur un système équipé de sha256sum, exécuter `sha256sum -c SHA256SUMS.txt`. Sous PowerShell, comparer le résultat de `Get-FileHash .\donnees\lots-csv.zip -Algorithm SHA256` au manifeste.

## Périmètre et provenance

Les onze champs de [lots.parquet](donnees/lots.parquet) et du CSV (UTF-8, virgule, décimales avec point, vide si manquant) viennent des six fichiers Parquet des maisons et des JSON par vacation de Coutau-Bégarie de l’archive de collecte d’octobre 2026. Les observations vont du 15 avril 2000 au 28 septembre 2026. Importer les identifiants en texte. La clé associe maison, vente_id et lot_id. Le [dictionnaire](donnees/dictionnaire.csv) explicite chaque champ. La colonne ligne est propre à cette diffusion. Les URL, photographies et notices ne sont pas redistribuées.

Les prix sont en euros courants, parfois frais compris. Pour Vermot, le montant retenu est hors frais. Pour Coutau-Bégarie, la convention de frais a été rectifiée d’après le § 4.2 de l’annexe. Les estimations brutes conservent les valeurs conventionnelles très basses. Ne pas traiter les montants publiés comme des prix au marteau comparables en euros de 2025.

Le périmètre des vacations a été comparé au filtre de la base enrichie. Les 73 666 lots sélectionnés coïncident. [Les catégories](donnees/natures.csv) reprennent le tableau 1.

[Indices hédoniques](donnees/indices-hedoniques.csv) — Les colonnes idx, ci_low et ci_high donnent l’indice et ses bornes à 95 % pour les originaux et les albums en édition originale, base 100 en 2008 (carnet 03).

[Marché par segment](donnees/marche-par-segment.csv) — Les prix sont exprimés hors frais en euros 2025. Pour le taux de vente, diviser vendus_eligibles_taux par lots_eligibles_taux. Il n’y a pas de vacation dans le corpus en 2004. La couverture de 2026 s’arrête au 28 septembre. [Coefficients de déflation](donnees/ipc-carnet-03.csv) — Série inscrite dans le [script de recalage](scripts/01_preparation/recaler_ipc_insee_officiel.py).

## Entrées des analyses

[Télécharger les sept fichiers et les neuf carnets adaptés](BD-donnees-et-carnets.zip) · [Guide de diffusion](diffusion/README.md)

Les sept fichiers de cette édition sont pseudonymisés. Les noms, coordonnées, liens, dates de vie, biographies et notices ont été retirés. Les 75 variables de la base de diffusion incluent des indicateurs calculés sur les textes avant leur suppression. Certains lots peuvent rester reconnaissables par recoupement. Le guide précise les jointures et les limites de cette diffusion.

## Relancer les analyses à partir de la base enrichie

Depuis le dossier `diffusion`, dans un environnement Python dédié, installer les dépendances puis ouvrir les neuf carnets du dossier `notebooks/02_analyses/` dans JupyterLab.

```bash
python -m pip install -r requirements.txt jupyterlab
python -m jupyter lab
```

L’archive de recherche conserve le code de collecte, les carnets avec sorties et les scripts de mise en forme des figures. Les programmes qui lisent des notices ou des champs nominatifs dépendent de la base de travail initiale. Les carnets de diffusion utilisent des indicateurs précalculés et excluent le calcul sur l’âge exact et les recherches par nom. Le guide documente les variations dues au mélange des lignes.

---

## Ressources complémentaires

- [21 notebooks et 15 scripts Python](notebooks/code-bd.zip), avec le lanceur Windows. Cette archive ne contient pas les données. Les liens courts historiques des neuf carnets restent valables.
- [Collecte et transcription](notebooks/01_collecte/), [paramètres de Qwen](notebooks/01_collecte/PROMPT_ET_CONFIG_VISION_QWEN.md), [préparation](scripts/01_preparation/) et [annotation](scripts/02_annotation/). Les chemins Google Drive, les fichiers de collecte et la source audio dépendent de l’environnement local. Pour relancer une annotation, travailler sur une copie de la validation humaine.
- [Scripts d’analyse historiques](scripts/analysis_legacy/). Leurs chemins et leurs spécifications renvoient à des étapes antérieures. Pour les résultats actualisés, utiliser les neuf carnets et le générateur harmonisé.
- [Sources LaTeX de l’article final](documents/sources-tex.zip). Ouvrir `Article_BD.tex` à la racine de l’archive décompressée. Les 17 figures et les 4 tableaux se trouvent dans `figures/`. Pour retrouver la pagination de 54 pages, suivre les deux étapes de compilation avec Tectonic indiquées dans `LIRE_MOI.txt`.
- [17 graphiques de recherche en PDF](figures/figures-pdf.zip) et [sources de l’annexe et de la partie II avec les huit images PNG nécessaires](documents/sources-documents-travail.zip). Pour ces deux documents de travail, utiliser pdfLaTeX depuis `rapports/livrables_partage/`.
- [Partie II, document de travail](documents/partie-ii.pdf). Les notes, la feuille de route et l’audit documentent des versions intermédiaires. Les six illustrations manquantes des fiches 01, 02, 03, 06, 07 et 10 ont été produites à partir des scripts correspondants.
- Pour afficher le site localement depuis `bd`, lancer `python -m http.server 8000` puis ouvrir http://localhost:8000/.

## 4. Licences & cadre d'utilisation
* **Code et notebooks :** licence MIT.
* **Texte, tableaux et figures originales :** licence Creative Commons Attribution 4.0 International (`CC-BY 4.0`).
* **Données de catalogues :** issues de catalogues publics de maisons de ventes aux enchères, collectées exclusivement à des fins de recherche académique non commerciale. Les reproductions photographiques de planches protégées sont exclues des versions en libre accès.

Les œuvres de tiers restent soumises à leurs conditions propres. Les crédits figurent dans l’article. Les polices DM Sans et Lora conservent leurs licences OFL.
