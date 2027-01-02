# Scripts de recherche

Clémentine Allais · Université PSL · décembre 2026

Ces deux séries de scripts documentent les calculs du projet local. Elles utilisent des fichiers intermédiaires et des chemins propres à cet environnement, dont certains modules Windows. Pour exécuter directement les calculs publics, utiliser le dossier de reproduction et son fichier reproduire.py sur le site. Les scripts des figures du manuscrit sont fournis avec les sources LaTeX.

## Repères pour lire les fichiers

Pour chaque paire, **g** désigne l’année de parution du premier featuring observé dans le corpus. Les comparaisons suivent l’ordre chronologique.

- **P2** porte sur le rapprochement préalable, de g−2 à g−1.
- **P1** mesure la convergence relative de g−1 à g+1.
- **P3** en examine la persistance de g−1 à g+2.
- **P4** compare les niveaux de proximité entre artistes sans lien direct observé, selon leur appartenance à la même communauté. Cette analyse est exploratoire.

Les noms techniques `h4` et `H4` dans les données et le code d’origine désignent **P4**. Les noms des variables et des fichiers utilisés par les programmes restent inchangés.

[Télécharger le dossier de reproduction](../donnees/reproduction.zip) · [Guide des données](../donnees/README.md) · [Télécharger les scripts de recherche](scripts.zip)

## annuel

events.py établit les premières collaborations observées. solo.py, profils_solo.py et annual_embeddings.py construisent les profils. matching.py, tests_annuels.py et compute.py définissent les appariements, les estimations et leur variance. Les fichiers d’entrée, les caches d’encodage et la matrice de vecteurs ne sont pas redistribués.

## extensions

graphs.py construit les graphes et applique Louvain. layout.py place les artistes, language.py construit les mesures de proximité et panel.py assemble les données. annual.py traite les contrastes temporels. h4.py, stats.py et alternatives.py portent sur les communautés et les mesures alternatives. Les scripts de conditionnement, tests et rapports se rapportent à l’arborescence locale d’origine. requirements.txt décrit les versions du projet d’origine.

Les fichiers base.py et reproduce.py sont propres à chaque dossier. Conserver les deux ensembles séparés.
