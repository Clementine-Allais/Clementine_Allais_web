# Réseaux de collaboration et proximité linguistique dans le rap français

Clémentine Allais, Université PSL, janvier 2027

Décompresser le dossier puis, dans un environnement Python 3.11 ou 3.12, lancer depuis ce dossier

    python -m pip install -r requirements.txt
    python reproduire.py

Le script écrit dans sorties/ et compare aux fichiers de reference/ les tableaux 1 à 6, les sept contrastes temporels BGE-M3, les modèles communautaires BGE-M3 M0, M2 et M5, et le modèle M5 lexical. Les contrôles portent sur les estimations, erreurs-types et bornes bilatérales à 95 %. Le script contrôle aussi les effectifs du graphique des premiers liens. Les appariements, les partitions et les similarités sont tenus fixes. Les p du fichier estimations.csv sont bilatérales et non corrigées. Pour les familles de tests et les corrections, consulter les tableaux de l’article.

## Contenu

- extraire.py vient des sources de l’article. calculs.py reprend les fonctions utiles de stats.py et h4.py avec des imports indépendants des chemins du projet. Les programmes de recherche d’origine sont dans l’archive des scripts.
- Les données dérivées de décembre 2026 proviennent de LRFAF (Benoît de Courson, https://huggingface.co/datasets/regicid/LRFAF), des crédits et dates documentés en section II. Les textes et les vecteurs individuels sont absents. Les programmes ne refont ni la collecte, ni l’encodage, ni la sélection des témoins.
- exports/ contient les colonnes utiles aux calculs et à l’étude du réseau. Les track_id sont renumérotés de 0 à 37 306 dans audit_solo et liens_titres. Ils sont communs à ces deux fichiers seulement. audit_15180 contient les décomptes de sélection. dyades_et_eligibilite renseigne les paires et leur observabilité. Les identifiants i et j se relient au champ ref de coordonnees.csv pour les artistes du graphe. Les identités peuvent être incertaines.
- Dans paires_annees, cos est la similarité BGE-M3 et mots est le cosinus TF-IDF des mots et bigrammes, ajouté depuis mesures_paires sur le champ H4 uniquement. mots_i et mots_j mesurent les volumes de texte. Dans poids_historiques_principaux, B2, B1, A1 et A2 désignent les années −2, −1, +1 et +2. Les données manquantes ne valent pas zéro.
- G2.graphml, G2_aretes et coordonnees décrivent le réseau cumulé. La partition descriptive n’intervient pas dans les modèles annuels. Dans nouveaux_liens, grands compte les paires dont au moins un titre commun la première année compte dix interprètes ou plus avant exclusions.
- data_dictionary.md et schema_tables.csv documentent l’ensemble du projet d’origine. Leur périmètre est plus large que celui des exports fournis. Le fichier reproduction_196.csv rassemble les résultats déjà calculés des variantes nécessaires au tableau 6.
