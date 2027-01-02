# Dictionnaire des données et des résultats

Ce dictionnaire décrit les fichiers de travail du projet. Seule une partie est distribuée. Voir le [guide des données publiques](README.md) et le fichier `schema_tables.csv` du [dossier de reproduction](reproduction.zip). Les valeurs vides désignent une information absente, inapplicable ou non estimable. Un zéro représente une valeur mesurée ou dénombrée, sauf conventions de matrice précisées ci-dessous.

## Repères pour lire les fichiers

Pour chaque paire, **g** désigne l’année de parution du premier featuring observé dans le corpus. Les comparaisons suivent l’ordre chronologique.

- **P2** porte sur le rapprochement préalable, de g−2 à g−1.
- **P1** mesure la convergence relative de g−1 à g+1.
- **P3** en examine la persistance de g−1 à g+2.
- **P4** compare les niveaux de proximité entre artistes sans lien direct observé, selon leur appartenance à la même communauté. Cette analyse est exploratoire.

Les noms techniques `h4` et `H4` dans les données et le code d’origine désignent **P4**. Les noms des variables et des fichiers utilisés par les programmes restent inchangés.

## Identifiants et unités

| Champ | Définition et règle de jointure |
|---|---|
| ref, i, j | Identifiant local stable, indépendant du nom affiché. i et j désignent une paire sans ordre avec i inférieur à j. Un collectif reste une unité. |
| track_id, famille | Chanson source et famille de doublons. Les familles associées à plusieurs références sont retirées des profils. |
| dyad_id | Identifiant de la dyade événement. Dans un ensemble de témoins, il identifie la traitée de référence. Utiliser i et j pour reconnaître la paire présente sur chaque ligne. |
| t, annee, g, base, offset | Millésime étudié, année du profil, première année de featuring observée, année d’appariement et position relative à g. Les dates ne sont pas imputées. |
| B2, B1, G, A1, A2 | Niveau du cosinus en g−2, g−1, g, g+1 et g+2. L’année g est mixte. |
| k, k_admis | Nombre d’interprètes distincts du titre avant retraits et après retraits. Le calcul du poids fractionné conserve k. |
| principal_invite, co_invites, co_principaux | Types de rôles observés dans les crédits. Un titre incluant des invités peut relier deux principaux ou deux invités. |
| declencheur, n_titres_g | Occurrence à l’année g et nombre de titres à égalité cette année. Aucun ordre intrannuel n’est assigné. |
| identity_status, a_revoir, incertain | L’identité établie relève du registre initial. Une revue en attente ou un crédit assorti d’une réserve demeure signalé. |
| premiere, derniere, titres, reserves | Extrêmes des années observées, nombre de titres distincts et nombre d’occurrences avec réserve pour le lien. |
| t, fenetre, comm | Clé d’interprétation du numéro de groupe temporel. Un numéro identique à deux dates ne prouve aucune continuité. |
| index, i_index, j_index | Positions à partir de zéro des nœuds de communities/index_noeuds.csv. Uniquement pour les tables indexées. |
| u, v | Positions locales des profils dans leur année. Pour les jointures analytiques entre fichiers, utiliser i, j et t. |

## Corpus et sélection

- data/artistes_analytiques.csv réunit les références du graphe et les détenteurs de solos. Les noms peuvent se répéter. Les références exclues ne reviennent pas par les noms.
- data/dyades_et_eligibilite.parquet contient une ligne par dyade retenue. Les champs annuel, statut, raison, n_vivier et n_voisins distinguent disponibilité, exclusion et appariement par panel. data/repetitions.parquet conserve les deux premières années observées, y compris les ex æquo, le délai et la censure. Les dénominateurs à risque sont dans repetition_km.csv.
- tables/corpus_annuel.csv comporte une ligne dédiée aux dates manquantes. Les décomptes de quarantaine, conflits, années candidates et réserves se recoupent. Les motifs de retrait des solos suivent l’ordre des règles de la livraison annuelle. Ils constituent un décompte exclusif.
- data/activite_artistes.parquet compte les titres par artiste et millésime. Un titre à plusieurs interprètes contribue aux catalogues de plusieurs artistes. Les sommes par artiste ne sont pas des nombres de chansons distinctes.

## Graphes et communautés

networks/liens_titres.parquet relie les dyades aux titres. Les fichiers G*_aretes.parquet agrègent par i, j. Les sommets sont communs aux sept graphes globaux. Les variantes temporelles ne donnent une communauté qu’aux membres ayant au moins un lien dans la fenêtre.

| Graphe | Contribution à une paire |
|---|---|
| G1 | Un par titre distinct |
| G2 | 1/(k−1) par titre. Le poids incident par interprète est un si tous les autres sont retenus. |
| G3 | Un par titre principal–invité, zéro pour les autres rôles |
| G4_duo | Un par titre à deux interprètes |
| G4_lt10 | Un par titre de moins de dix interprètes |
| G4_bin | Une seule unité après agrégation, quel que soit le nombre de titres |
| G4_mass | 2/[k(k−1)] par paire et titre, soit une unité au total avant exclusions |

Dans les fichiers Gephi, label est le nom, community le groupe global, active l’indicateur de degré positif, degree le nombre de voisins, strength la somme des poids et weight le poids du lien. n_songs, first_year, last_year et flagged correspondent aux décomptes et bornes des arêtes. Les isolés ont une communauté indisponible dans ces exports.

Dans centralites.parquet, force est la somme des poids incidents. Le degré compte les partenaires. Intermédiarité et centralité harmonique utilisent les longueurs 1/w. PageRank utilise les poids de lien. Le clustering local et le numéro de cœur se calculent sur le graphe simple. La participation vaut 1 moins la somme des carrés des fractions de force allant vers chaque communauté. Le score pont est la moyenne géométrique des rangs d’intermédiarité et de participation. Un rang faible indique une position élevée. Les coordonnées sont graphiques.

Les partitions globales sont identifiées par partition, seed, index. Les initialisations signalent la modularité, la résolution, les tailles, les groupes déconnectés et le choix final. La coappartenance est enregistrée pour i_index inférieur à j_index avec sur_100 positif. Un couple absent vaut zéro accord sur 100 départs, la diagonale vaut 100. ARI et NMI comparent les partitions indépendamment de leurs numéros. Dans matrice_liens.csv les couples de communautés sont non ordonnés. La fraction interne d’une fiche compte deux fois chaque poids interne dans la force incidente.

Les instantanés cumul utilisent exclusivement les occurrences antérieures à t. mobile5 conserve de t−5 à t−1. Les communautés alternatives de variantes_avant_t.parquet sont propres à chaque combinaison de partition et de t. jaccard_annuel.csv rapporte les intersections et unions sur les artistes communs à deux dates. Une mobilité candidate reste un diagnostic d’affectation.

## Langage et relations

composition_profils.parquet relie les solos à ref et annee. Les profils n’utilisent aucun titre partagé. Chaque chanson admise contribue une fois. Les vecteurs BAAI/bge-m3 existants, de dimension 1 024, sont normalisés puis moyennés à poids égal par artiste et année. La moyenne est renormalisée. cos et bge désignent le produit scalaire de deux moyennes normalisées. La révision du modèle est 5617a9f61b028005a4858fdac845db406aefb181 et le prétraitement light_lyrics_20261206_v1. Aucun réencodage dans cette livraison.

La clé commune de paires_annees.parquet et mesures_paires.parquet est i, j, t. Les suffixes _i et _j identifient chaque membre. Le suffixe _5 indique le réseau mobile. n et mots comptent les solos et mots. part_fr est un indicateur linguistique indirect. qualite_date donne la fraction des dates strictes. activite, nb_annees et anciennete décrivent les solos passés, les années de solos passées et la durée depuis la première présence observable. Une ancienneté nulle à la première présence ne fournit aucune date de début de carrière.

| Classe | Crédit au cours d’une année antérieure | Communauté antérieure |
|---|---|---|
| A | Observé | Même |
| B | Aucun crédit ou signal antérieur observé | Même |
| C | Aucun crédit ou signal antérieur observé | Différente |
| D | Observé | Différente |
| INCERTAIN | Alerte antérieure sans crédit admissible | Deux positions disponibles |
| INDISPONIBLE | Statut conservé séparément | Position manquante pour au moins un membre |

direct_avant utilise tous les co-crédits admis, y compris les co-principaux. direct_avec_reserve signale l’absence de crédit divulgué sans cette réserve avant t. signal_en_t repère le premier signal ou le premier crédit arrivant en t. h4 sélectionne B et C hors de ces arrivées. Le statut sans signal se limite aux sources exploitées. Il reste compatible avec une relation non observée. Le fichier presence_H4.parquet agrège les années d’une paire, avec change_groupe si elle figure en B et en C.

distance compte les arêtes d’un plus court chemin. dist_cat distingue 1 à 4, 5+, SEP pour composantes distinctes et ND pour position manquante. Les deux derniers codes n’ont pas de distance numérique. communs dénombre les voisins partagés. jaccard est leur nombre divisé par le nombre de voisins de l’union.

Les similarités mots et caracteres utilisent TF-IDF sur mots et bigrammes, ou caractères de longueur 3 à 5. Fréquences logarithmiques, IDF lissé et vocabulaire présent dans au moins deux documents au début du contraste. Aucun n-gramme ne traverse les titres. Pour une comparaison à deux dates, le même espace initial est appliqué aux deux années. Les indicateurs de style sont des moyennes des valeurs par solo. mattr mesure la diversité sur fenêtres de 50 mots ou moins, fonction la part de mots fonctionnels, repetition la fraction de bigrammes répétés et longueur les mots par ligne. La proximité correspond à l’opposé de l’écart absolu. Les niveaux de style et de cosinus ne sont pas directement comparables.

## Estimations et incertitude

Le registre estimations_exhaustives permet de retrouver une ligne par source et rang_source, rang commençant à 1 hors en-tête. nature distingue reproduction, description, exploration et compléments après gel. cible distingue l’estimation d’intérêt des autres termes. n dépend de unite_n. Les champs debut, fin, artistes, annees, paires, communautes_annees et temoins comptent des unités distinctes dans chaque support. Les lignes de modèles ne sont pas indépendantes.

- beta est le coefficient ou la moyenne descriptive. se est l’erreur-type dyadique. bas et haut bornent l’IC bilatéral à 95 %. p est bilatérale, p_hausse unilatérale et p_holm ajustée selon famille_holm. borne_sup_95 est la borne unilatérale annuelle de P2. Le champ p_holm_21 étend la famille aux trois tests et sept mesures par stratégie. Une p descriptive relative à zéro n’évalue pas un contraste entre groupes.
- Les effets fixes absorbés ne sont pas des coefficients indépendants publiés. rang_X, rang_effets, condition et termes_retires décrivent la matrice de régression. 23 termes de contrôle sont non identifiables par dépendance linéaire et le contraste B−C entre composantes manque de variation. Une variance non positive laisse le test et les bornes vides.
- Pour chaque coefficient, les scores s’additionnent par artiste dans les deux positions. La variance additionne les carrés des scores par artiste et retranche les carrés des scores par paire distincte, toutes années confondues. Les témoins et les communautés sont tenus fixes.
- Pour P4, M0 est brut, M1 absorbe l’année. M2 ajoute les moyennes et écarts absolus d’activité, ancienneté, degré, nombre de solos et volume lexical. Les comptes passent par log(1+x). M3 ajoute les effets des artistes des deux positions et de l’année. M4 absorbe les effets artiste-année. M5 ajoute à M2 distance, voisins et Jaccard. Pour ces modèles, standardise divise par l’écart-type de la variable dépendante.
- M6 apparie à année égale sur caractéristiques antérieures avec un maximum de trois voisins C par B, distance standardisée au plus égale à 1 et remise. Dans H4_voisins.parquet, ensemble identifie la cible et ligne la paire-année dans l’échantillon de P4. poids totalise un par côté. Le modèle M6 comporte 47 258 lignes pondérées, dont 39 133 paires-années distinctes. H4_partitions maintient les contrôles structurels G2 en faisant varier le classement communautaire et rapporte G2 sur le même support. H4_ponderations donne un poids total de un par paire, ou un par classe et année parmi les années où B et C sont présents.
- P1, P2 et P3 comparent respectivement g−1 à g+1, g−2 à g−1 et g−1 à g+2. Le panel commun impose les quatre dates. P3−P1 compare g+1 à g+2. Les données de poids_historiques_principaux.parquet indiquent l’ensemble, le statut treated et le poids weight de chaque paire. Les témoins sans signal observé sont suivis jusqu’à la fin du contraste ou g au minimum. Les covariables de sélection sont mesurées à la date initiale ou avant. Le futur sert à déterminer le suivi et la censure.
- initial_T, final_T et moy_T sont les niveaux initial, final et la variation des traitées. Le suffixe C désigne ici les témoins. Le contraste est la différence des variations. Dans alternatives_P, standardise est calculé avec sd_initial, l’écart-type pondéré du niveau initial. Dans interactions, les indicateurs sont ceux des traitées. Le coefficient compare le contraste du groupe 1 à celui du groupe 0.
- Dans fiabilite_profils, m est la taille de chaque lot, n le nombre de solos disponibles, intra la moyenne sur divisions disjointes et inter la comparaison avec un autre artiste admissible de la même année. Les plages de sensibilite_tirages sont des quantiles de tirages de titres. Elles quantifient une composante de l’incertitude de mesure.
