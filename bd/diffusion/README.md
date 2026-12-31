# Enchères de bande dessinée en France

## Édition publique des données détaillées

Les sept fichiers conservent les effectifs de la base de travail. Cette édition accompagne les **neuf carnets adaptés** du dossier `notebooks/02_analyses/`. Les carnets de recherche et les figures de l’article restent consultables sur le [site du projet](https://clementine-allais.github.io/Clementine_Allais_web/bd/).

| Fichier | Contenu |
| --- | --- |
| [Base des ventes](data/03_processed/bd_master_standardise.parquet) | 104 564 lots, 75 variables. Prix, estimations, caractéristiques des œuvres et indicateurs calculés avant le retrait des notices. |
| [Base avant reclassement](data/04_archives_backups/bd_master_standardise_backup_avant_audit_repro.parquet) | 104 564 lots. Le carnet 02 compare les catégories avant et après l’audit des reproductions. |
| [Annotations des images](data/03_processed/planches_vision_features.parquet) | 15 044 planches. Découpage, couleur, personnages, bulles et indicateurs de qualité. |
| [Validation humaine](data/03_processed/validation_humaine_gold_standard.csv) | 50 planches annotées à l’aveugle, dont 36 retenues pour la comparaison avec le modèle. |
| [Reventes de planches](data/03_processed/ventes_repetees_planches.csv) | 186 paires de ventes rapprochées à partir des notices et des dimensions. |
| [Reventes de couvertures](data/03_processed/ventes_repetees_couvertures.csv) | 97 paires de ventes possibles. L’identité de l’œuvre reste incertaine. |
| [Référentiel Bédéthèque](data/05_references_externes/auteurs_bedetheque_complet.parquet) | 53 346 fiches codées. Activité éditoriale, rôles et indicateurs de notoriété. |

## Confidentialité et jointures

Nous avons retiré les noms et pseudonymes des personnes, les coordonnées, les textes biographiques, les liens, les dates de naissance et de décès, les lieux, les titres et les descriptions libres. Nous conservons les noms des maisons de vente, les intitulés des séries étudiées, les dates de vente et les mesures utiles aux analyses. Les variables de dédicace et de signature indiquent une présence, sans mentionner de destinataire ou reproduire le texte.

Les données sont **pseudonymisées**. Le croisement de ventes publiques, de montants et de caractéristiques rares peut permettre de reconnaître une œuvre ou un artiste. Les codes sont propres à cette diffusion. Aucune table reliant ces codes aux identités ou aux numéros de catalogue n’est fournie.

- `lot_uid` relie la base, sa version avant audit et les annotations. Les deux bases suivent la même permutation des lignes.
- `vente_id` désigne la vacation. L’ordre relatif des codes préserve le départage des ventes intervenues le même jour. Les codes ne sont pas ceux de l’extrait à onze champs.
- `auteur_canonique` regroupe les lots pour les effets fixes. L’attribution d’un lot peut différer avant et après audit.
- `id_auteur_bedetheque` rejoint `id_auteur` dans le référentiel. La base principale comporte 77 743 correspondances.
- Les deux fichiers de reventes décrivent des paires de ventes possibles. Les colonnes `an1`, `an2`, `prix1` et `prix2` suffisent à la comparaison des années et des montants du carnet 05. Les champs `dim1_a_cm` et `dim1_b_cm` désignent les deux dimensions du premier lot, lorsqu’elles sont lisibles. Le même principe vaut pour le second.

## Relancer les calculs

Depuis le dossier qui contient ce guide, dans un environnement Python dédié, lancer les commandes suivantes.

```bash
python -m pip install -r requirements.txt jupyterlab
python -m jupyter lab
```

Ouvrir les carnets 01a à 08 dans `notebooks/02_analyses/` et exécuter leurs cellules dans l’ordre depuis ce répertoire. Ils utilisent des chemins relatifs. Ces copies sont livrées sans sorties. Le fichier `SHA256SUMS.txt` permet de vérifier tous les fichiers de l’archive avec `sha256sum -c SHA256SUMS.txt`.

## Comment les carnets utilisent les variables de diffusion

| Carnet | Adaptation |
| --- | --- |
| 01a et 01b | Les tableaux par auteur affichent des codes. Le référentiel contient 20 champs statistiques et de liaison. |
| 02 | Les sept colonnes `audit_1` à `audit_7` reprennent les tests de la cellule 2 dans l’ordre des motifs. Le champ `groupe_titre` code les titres normalisés d’au moins 18 caractères, limités à 90 caractères dans le calcul initial. Il permet de refaire le rapprochement des invendus avec les autres critères. |
| 03 | `is_eo`, `is_lot_groupe`, `etat_neuf` et `test_eo` reprennent les filtres des cellules 1 et 7. Les groupes `gamme_a` et `gamme_b` correspondent aux deux premiers segments du carnet. Les indicateurs `album_0` à `album_5` suivent l’ordre du panier de six albums. `test_serie` repère les mentions de Blueberry. |
| 04 | `reprise_0` à `reprise_4` distinguent le groupe de référence (1), les reprises (2) et les autres cas (0) dans les cinq séries. `comparaison_technique` et `mention_couleur` reprennent les critères des cellules 7 et 8. |
| 05 | `serie_canonique` et `mention_eo` reprennent les classements calculés sur les notices. `deces_periode` indique si le décès se situe entre 2001 et 2025. `variation_offre` donne le rapport des volumes annuels après et avant décès pour les cas étudiés. Les régressions sur l’âge exact et la recherche nominative sont exclues de cette édition. |
| 06 et 08 | Le champ `image_multiple` remplace la recherche du séparateur dans l’URL. Les photographies, liens et textes de catalogue sont exclus. |
| 07 | `corpus_07`, `derive_07`, `support_07` et `tome_07` fixent le périmètre de Thorgal, les séries dérivées et le classement corrigé. |

Les critères textuels sont fournis sous forme d’indicateurs. Pour consulter les règles d’extraction, se reporter au code des carnets de recherche en ligne. Les notices originales ne peuvent pas être reconstituées à partir de ces indicateurs.

## Contrôles de la diffusion

Les neuf carnets publics ont été exécutés sous Python 3.12. Les contrôles retrouvent 73 666 lots éligibles à l’analyse des taux de vente, 2 344 retours possibles après un invendu, 36 planches pour l’audit humain, 58 planches pour l’étude du rang du tome dans Thorgal et 20 578 ventes dans le modèle de prix à auteur constant, dont 7 381 dans le modèle visuel.

Le mélange des lignes change les tirages des tests de permutation et des modèles prédictifs qui utilisent un sous-échantillon aléatoire. Par exemple, sous l’environnement de contrôle, le test du carnet 07 donne 0,0015 contre 0,0020 et le R² en prévision sans contrôle de la maison atteint 0,436 contre 0,439. Les résultats des modèles à effets fixes sont inchangés aux arrondis présentés. Les figures, les sorties de recherche et le texte de l’article restent ceux de l’étude.

Les catalogues proviennent des sept maisons de vente documentées dans l’annexe méthodologique. Le référentiel statistique est issu de Bédéthèque. Les conditions propres aux sources et les droits des tiers demeurent applicables.
