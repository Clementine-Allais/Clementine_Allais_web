# La planche de bande dessinée ou unicité reproductible

Clémentine Allais et Aristide Martin, Université Paris Sciences et Lettres, décembre 2026. Document de travail.

[Site](https://clementine-allais.github.io/Clementine_Allais_web/bd/) · [Article](documents/article.pdf) · [Méthode](documents/methode.pdf) · [Entretien du 23 octobre 2026](documents/entretien.txt) · [Citer](citation.bib)

## Ce que chacun peut vérifier

Depuis le dossier `bd`, lancer avec Python 3.9 ou ultérieur, sans installer de dépendances supplémentaires.

```sh
python code/verifier.py
```

Le script lit directement [lots-csv.zip](donnees/lots-csv.zip). Il contrôle les clés, la couverture de 104 564 lots, les 289 vacations de sept maisons, les 73 858 prix publiés, le périmètre des 73 666 lots utilisés pour les taux, les 11 331 ventes sur 20 606 lots de Vermot et les cinq résultats de l’étude de Thorgal (tableau 3 et figure 17). Il crée ou remplace `vacations.csv` dans le dossier courant. Comparer à [la version de référence](donnees/vacations.csv) et à [la sortie attendue](code/attendu.txt).

Pour contrôler les téléchargements depuis `bd` sur un système équipé de sha256sum, exécuter `sha256sum -c SHA256SUMS.txt`. Sous PowerShell, comparer le résultat de `Get-FileHash .\donnees\lots-csv.zip -Algorithm SHA256` au manifeste.

## Périmètre et provenance

Les onze champs de [lots.parquet](donnees/lots.parquet) et du CSV (UTF-8, virgule, décimales avec point, vide si manquant) viennent des six fichiers Parquet des maisons et des JSON par vacation de Coutau-Bégarie de l’archive de collecte d’octobre 2026. Les observations vont du 15 avril 2000 au 28 septembre 2026. Importer les identifiants en texte. La clé associe maison, vente_id et lot_id. Le [dictionnaire](donnees/dictionnaire.csv) explicite chaque champ. La colonne ligne est propre à cette diffusion. Les URL, photographies et notices ne sont pas redistribuées.

Les prix sont en euros courants, parfois frais compris. Pour Vermot, le montant retenu est hors frais. Pour Coutau-Bégarie, la convention de frais a été rectifiée d’après le § 4.2 de l’annexe. Les estimations brutes conservent les valeurs conventionnelles très basses. Ne pas traiter les montants publiés comme des prix au marteau comparables en euros de 2025.

Chaque ligne de vacations.csv décrit une vacation. lots compte les entrées, avec_prix les montants positifs. perimetre vaut retenue pour le calcul des taux, archives_tronquees pour Artcurial, aucun_prix_publie pour les ventes sans prix, adjudications_seules pour les quatre vacations complètes en apparence de Vermot. Ces règles reconstituent les totaux de l’article. Elles concernent cette collecte et ne s’appliquent pas mécaniquement à d’autres ventes. Les identifiants 97195 et 101276 datent de 2019, 105742 et 109452 de 2020. Deux vacations de Tessier & Sarrou (848 et 99664) ajoutent 95 lots sans prix aux 14 de Vermot et 2 de Coutau-Bégarie mentionnées dans le texte de l’annexe. L’identité de la sélection au niveau des lots reste à contrôler sur la base de travail.

[natures.csv](donnees/natures.csv) reprend les dix lignes du tableau 1 de l’article. part_pct est la part en pourcentage arrondie à une décimale. Le détail du classement après audit est absent de la diffusion. [ipc-carnet-03.csv](donnees/ipc-carnet-03.csv) transcrit les valeurs utilisées par le carnet 03 et le rapport IPC 2025 / IPC annuel. Ce sont les paramètres de calcul du carnet, sans nouvelle validation de la série. La référence exacte de la série Insee reste à documenter.

Pour reconstruire l’extrait avec l’archive source (non distribuée), installer pandas et pyarrow puis lancer dans un autre dossier de sortie.

```sh
python code/extraire.py Projet_BD_Benavent-20261014T125928Z-1-001.zip nouvelle_extraction
```

## Carnets d’analyse

Les carnets sont consultables sur le [site](https://clementine-allais.github.io/Clementine_Allais_web/bd/#notebooks). Les noms de fichiers ont été abrégés, les métadonnées de session et les chemins locaux personnels dans les sorties ont été retirés. Les cellules de calcul ont été conservées. Les sorties proviennent des auteurs. Le carnet Vermot n’a pas de sorties enregistrées. Les études préparatoires peuvent porter sur une version antérieure du corpus. Pour les résultats retenus, se reporter au [tableau de correspondance](https://clementine-allais.github.io/Clementine_Allais_web/bd/#correspondance).

Les modèles n’ont pas été réestimés pour cette édition. Ils exigent des fichiers supplémentaires absents du dépôt. Le CSV public et le Parquet public ne remplacent pas la base enrichie. Les dépendances de [requirements.txt](requirements.txt) sont déduites des imports. Les numéros de versions d’origine ne sont pas tous disponibles. Les métadonnées déclarent Python 3.13 pour 02 et 03 et 3.14 pour 04 à 08. Les carnets 07 et 08 spécifient une graine de 42 pour les tirages ou modèles concernés.

Une fois les entrées réunies, depuis le dossier bd, installer les dépendances dans un environnement isolé puis lancer Jupyter.

```sh
python -m pip install -r requirements.txt
python -m jupyter lab
```

Ouvrir chaque fichier depuis `notebooks/analyses/`, redémarrer le noyau et exécuter les cellules dans leur ordre. Les chemins relatifs supposent que le répertoire courant est celui du notebook. Les carnets 02 à 08 lisent tous `data/03_processed/bd_master_standardise.parquet`, depuis la racine bd. Les données additionnelles du tableau se placent dans `data/03_processed/`, sauf indication contraire.

| Carnet | Fichiers supplémentaires ou particularités |
| --- | --- |
| 02 | Placer `bd_master_standardise_backup_avant_audit_repro.parquet` à côté du carnet. Sans cette copie, le code reprend la base courante pour les deux périodes et la comparaison avant/après est ininterprétable. |
| 03 | Indice des prix inscrit dans le code. L’année 2026 est exclue des courbes annuelles. |
| 04 | `planches_vision_features.parquet` |
| 05 | `ventes_repetees_couvertures.csv` et `ventes_repetees_planches.csv` |
| 06 | `planches_vision_features.parquet` et `validation_humaine_gold_standard.csv` |
| 07 | La base enrichie suffit. |
| 08 | `planches_vision_features.parquet` |
| exploration et vermot | En local, placer la base enrichie à côté des carnets. Pour exploration, `auteurs_bedetheque_complet.parquet` peut aussi être lu à cet emplacement. |

Les scripts historiques de collecte, de normalisation, de rapprochement avec Bédéthèque, de repérage des tomes et d’analyse d’images sont décrits à la page 7 de l’annexe. Ils ne sont pas inclus dans cette édition. Les deux programmes Python du répertoire code concernent la préparation et le contrôle de l’extrait public.

## Citation et diffusion

Citer les auteurs, décembre 2026 et l’identifiant du commit consulté. L’article reproduit l’affiche de Hugo Pratt et trois planches de Grzegorz Rosiński avec leurs crédits et des liens vers leurs sources. Le fac-similé de Töpffer reproduit en accueil est celui de la [BnF](https://gallica.bnf.fr/ark:/12148/btv1b8529023n/f20.item), domaine public. Les crédits des autres illustrations figurent dans l’article. Les polices DM Sans et Lora sont accompagnées de leurs licences OFL. Aucune licence générale n’est attribuée aux autres fichiers.

Le site est statique. Pour l’afficher en local avec les carnets, exécuter `python -m http.server 8000` depuis bd et ouvrir http://localhost:8000/ .
