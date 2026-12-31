> **Archive de travail.** Ce document décrit une étape de l’enquête. Pour les résultats mis à jour, voir les [carnets d’analyse](https://clementine-allais.github.io/Clementine_Allais_web/bd/#notebooks).

# Note de Travail — Ajouts Chiffrés, Précautions Théoriques et Réflexions Nouvelles pour Compléter la Partie I

**Destinataire :** Clémentine (en appui de *Introduction et partie I — Version de travail du 9 décembre 2026*)  
**Sources empiriques :** `bd_master_standardise.parquet` (Master v2, 104 564 lots, 34 791 originaux, euros constants 2025) & [`10b_Tests_Descriptifs_Partie1_Formats_Reprises_Concentration_Piette.md`](../fiches_analyses/10b_Tests_Descriptifs_Partie1_Formats_Reprises_Concentration_Piette.md)

> **Principe directeur :** conformément au conseil de notre enseignante d'ancrer la Partie I dans des faits quantitatifs sans pour autant anticiper l'économétrie de la Partie II, cette note recense **uniquement les insertions descriptives qui prolongent directement le propos de chaque sous-partie**, en explicitant à chaque fois les **écueils théoriques à éviter** et les **pistes de réflexion nouvelles** que ces résultats ouvrent.

*(Resynchronisé le 26/12/2026 sur l'IPC INSEE officiel et le Notebook `04` ré-exécuté.)*

---

## 1. Corrections Factuelles Rapides (Mise à Jour Master v2)

Trois ajustements ponctuels suffisent pour aligner le brouillon actuel de la Partie I sur le corpus consolidé (détaillé dans le PDF annexe `RAPPORT_METHODOLOGIQUE_CONSTRUCTION_DATASET_BD.pdf`) :

1. **Table 1 (p. 4) et paragraphe d'introduction associé :** à la suite de l'audit sur la catégorie *reproductions et fac-similés* (déclenché par l'entretien avec Florian Bourguet), `1 100` œuvres originales classées à tort en fac-similés ont été restituées. Les effectifs consolidés sont :
   * **Œuvres originales :** **`34 791` lots (`33,3 %`)** — dont **`17 533` planches originales (`16,8 %`)**, **`14 189` dessins et illustrations (`13,6 %`)** et **`3 069` couvertures originales et projets (`2,9 %`)** ;
   * **Albums imprimés :** `33 643` (`32,2 %`) ; **Estampes et sérigraphies :** `9 570` (`9,2 %`) ; **Reproductions et fac-similés :** **`720` (`0,7 %`)** *(au lieu de `1 974`)* ;
   * **Encre de Chine (p. 5) :** `29 361` lots sur `34 791` originaux, soit **`84,4 %`** *(précision : `87,1 %` sur le périmètre initial avant reclassement des `1 100` lots)*.
2. **Orthographe de l'expert interrogé (p. 4, 5, 9, 10, 11 et notes) :** uniformiser `Florian Bourget` → **`Florian Bourguet`**.
3. **Renvoi p. 11 (`ICI VERIFIER AVEC ARISTIDE…`) :** à conserver provisoirement comme transition vers la **Section II.3**, où l'hypothèse de Florian Bourguet (héros / figure féminine / grande case / couleur) est testée quantitativement par vision par ordinateur.

---

## 2. Les 5 Ajouts Chiffrés Retenus pour la Partie I (Emplacement & Précautions Théoriques)

### Ajout 1 — Section I.1 *(p. 5 : matérialité et séparation trait / couleur)*
* **Ancrage exact dans le texte :** juste après la remarque issue de Piette (*« certaines planches sont dessinées et encrées sur papier, alors que les couleurs de la version publiée ont été réalisées sur un support séparé »*, p. 4–5).
* **Insertion chiffrée sobre (1 phrase) :** sur notre sous-corpus de `11 027` planches originales auditées visuellement, **`87,3 %` sont exécutées en noir et blanc**, contre seulement **`12,7 %` en couleur directe**.
* **Ce qu'on laisse volontairement hors de I.1 :** le propos de I.1 étant conceptuel et définitionnel, on n'y ajoute pas de catalogue de prix ni de segmentation de formats (qui viendront proprement dans la **table de statistiques descriptives** en ouverture de la Partie II).

### Ajout 2 — Section I.2 *(p. 6 : séries reprises au-delà du créateur initial)*
* **Ancrage exact dans le texte :** juste après *« Le cas des personnages repris par plusieurs dessinateurs montre que l'identité d'une série peut être maintenue au-delà de son créateur initial »*.
* **Insertion chiffrée (4 grandes séries franco-belges, planches originales vendues, € constants 2025) :**
  * **Blueberry :** Jean Giraud (`14 516 €`, $n=123$) vs repreneurs (`884 €`, $n=52$) $\rightarrow$ **`-93,9 %`** ($p = 5{,}7\times 10^{-22}$) ;
  * **Thorgal :** Grzegorz Rosinski (`11 393 €`, $n=61$) vs repreneurs (`709 €`, $n=8$) $\rightarrow$ **`-93,8 %`** ($p = 5{,}0\times 10^{-6}$) ;
  * **Spirou et Fantasio :** André Franquin (`38 325 €`, $n=30$) vs repreneurs (`2 668 €`, $n=53$) $\rightarrow$ **`-93,0 %`** ($p = 1{,}2\times 10^{-11}$) ;
  * **Lucky Luke :** Morris (`45 895 €`, $n=44$) vs repreneurs (`5 800 €`, $n=13$) $\rightarrow$ **`-87,4 %`** ($p = 0{,}0003$).
  *(Nuance utile : sur *Blake et Mortimer*, l'écart Jacobs `5 584 €` vs repreneurs `2 381 €` n'est pas significatif, $p = 0{,}429$, car les rares lots Jacobs incluent beaucoup de crayonnés/demi-planches face à des repreneurs très cotés comme Juillard ou Ted Benoît.)*
* **Écueil théorique à éviter absolument :** ne pas attribuer `100 %` de cette décote au seul « statut de repreneur ». Les planches des repreneurs sont aussi **plus récentes de 30 à 50 ans** (moindre ancienneté patrimoniale, moindre nostalgie générationnelle, offre plus abondante d'auteurs vivants). Il faut donc formuler cet écart comme un **fait stylisé révélateur d'une dissociation** entre la continuité *éditoriale* d'une série et la valorisation *artistique* de la main fondatrice.

### Ajout 3 — Section I.3.4 *(p. 10 : l'artification sélective et incomplète selon Seveau)*
* **Ancrage exact dans le texte :** en appui de *« cette reconnaissance artistique reste sélective : elle ne concerne pas également tous les auteurs »* (p. 2) et *« Seveau aboutit ainsi au constat d'une artification incomplète »* (p. 10).
* **Insertion chiffrée (concentration sur les 21 628 originaux vendus rattachés à un auteur, CA réel = `105,95 M€`) :**
  * Sur **`1 655` auteurs** vendus en œuvres originales, l'**indice de Gini du chiffre d'affaires atteint `0,956`** *(contre `0,771` sur le nombre de lots)* ;
  * **Hergé seul (`0,1 %`)** capte **`25,9 %`** du CA (`27,45 M€`) ;
  * Le **Top 5 (`0,3 %` : Hergé, Uderzo, Bilal, Franquin, Pratt)** concentre **`45,3 %`** du CA ;
  * Le **Top 10 (`0,6 %`)** atteint **`56,3 %`** et le **Top 20 (`1,2 %`)** près de **`70 %` (`69,6 %`)**.
* **Écueil théorique à éviter :** ne pas confondre **concentration marchande** (chiffre d'affaires aux enchères) et **reconnaissance culturelle ou critique** (un auteur célébré à Angoulême ou au musée peut vendre peu ou pas en salle des ventes, notamment s'il travaille en numérique, conserve ses planches ou vend exclusivement en galerie). Le chiffre mesure la sélectivité *du marché public*, non celle du champ critique dans son entier.

### Ajout 4 — Section I.3.4 *(p. 9–10 : confrontation directe à Piette sur Schuiten et Pratt)*
* **Ancrage exact dans le texte :** juste après la mention de Piette (2016, p. 390) sur les expositions d'**Hugo Pratt** (aquarelles) et de **François Schuiten** (illustrations).
* **Insertion chiffrée (en distinguant impérativement les *illustrations aquarelle/couleur* des simples *croquis N&B*) :**
  * **François Schuiten (`N = 77` originaux vendus) :** ses illustrations aquarelle/couleur (`n = 11`, médiane **`25 537 €`**) valent **`+365,4 %` ($\times 4{,}7$)** de plus que ses planches narratives N&B (`5 491 €`, $n = 40$, **Mann-Whitney $p = 4{,}97\times 10^{-7}$**).
  * **Hugo Pratt (`N = 149` originaux vendus, 5e auteur du marché) :** ses aquarelles/couleur (`n = 19`) atteignent bien les sommets absolus (médiane **`16 854 €`**, record **`376 138 €`**, soit `+394,5 %` face aux croquis N&B à `3 418 €`, $p = 5{,}16\times 10^{-5}$), **mais ne distancent pas statistiquement ses planches narratives N&B en médiane** (`13 409 €`, $n = 63$, **Mann-Whitney $p = 0{,}489$, ns**).
* **Écueil théorique majeur à bien marquer :** Piette (2016) étudiait la **mise en scène muséale et les expositions** (instances de légitimation culturelle), tandis que notre corpus observe les **adjudications aux enchères** (valorisation marchande). Les deux sphères ne se confondent pas — et c'est justement leur comparaison qui est féconde !

### Ajout 5 — Section I.4 *(p. 10, note 140 : hétérogénéité des circuits de vente)*
* **Ancrage exact dans le texte :** en prolongement du paragraphe citant Florian Bourguet sur l'opposition entre ventes de prestige courtes et vacations fréquentes à petits lots (p. 10). Cela permet de **compléter (et lever partiellement) la réserve de la note 140**.
* **Mini-tableau ou synthèse chiffrée sur les 7 maisons (Kruskal-Wallis $p < 10^{-300}$) :**
  * *Maisons sélectives / prestige :* **Christie's** (`158` lots/vente médian, `86,8 %` d'originaux, médiane **`8 799 €`**) et **Daniel Maghen** (`169` lots/vente, `96,4 %` d'originaux, **`6 818 €`**) ;
  * *Intermédiaire :* **Artcurial** (`179` lots/vente, `41,9 %` d'originaux, **`1 188 €`**) ;
  * *Maisons Drouot généralistes / successions :* **Millon** (`274` lots/vente, `600 €`), **Coutau-Bégarie** (`422` lots/vente, `459 €`), **Tessier & Sarrou** (`406` lots/vente, `21,4 %` d'originaux, `341 €`) et **Vermot & Associés** (`542` lots/vente, `28,8 %` d'originaux, **`131 €`**).
* **Trois écueils théoriques à garder explicitement en tête :**
  1. **Effet de sélection en amont $\neq$ effet causal de la maison :** une médiane de `8 799 €` chez Christie's contre `131 €` chez Vermot ne signifie pas qu'une *même* planche se vend 67 fois plus cher chez Christie's ; elle mesure d'abord le **tri opéré en amont** (pièces choisies de prestige vs inventaires complets de successions). L'effet propre de la maison « à objet et auteur identiques » ne pourra être isolé qu'en Partie II par régression à effets fixes.
  2. **Biais d'archivage sur Artcurial :** les invendus étant retirés des archives en ligne d'Artcurial, sa médiane porte uniquement sur les lots adjugés (et mêle grandes ventes de prestige et ventes online plus accessibles).
  3. **Hors-champ du gré à gré :** les galeries privées (évoquées par Bourguet au début du paragraphe p. 10) restent invisibles dans les enchères publiques — le tableau mesure la stratification *interne au marché public*, pas le poids relatif des galeries face aux enchères.

---

## 3. Quatre Réflexions Nouvelles pour Enrichir le Propos de la Partie I et Préparer la Partie II

Au-delà de « mettre quelques chiffres », ces petits tests font émerger **quatre idées théoriques nouvelles** qui renforcent considérablement la cohérence entre la Partie I (sociologie/histoire) et la Partie II (économétrie) :

1. **La double vie de l'œuvre : pérennité de la marque éditoriale vs irréductibilité de la main du créateur (I.2).**  
   Clémentine montrait déjà (p. 6) que la fabrication sérielle rend la figure de l'auteur ambiguë parce qu'un personnage survit à son dessinateur. Les tests sur *Blueberry, Thorgal, Spirou* et *Lucky Luke* (`-87 %` à `-94 %`) révèlent un **renversement spectaculaire** dès que l'on passe du livre imprimé à la planche originale : dans l'économie éditoriale, la *série* prime sur l'individu ; dans l'économie de l'artification aux enchères, l'aura de la **main fondatrice** reprend totalement le dessus — tout en restant liée à l'âge d'or de la série (ce que testera la Partie II via le numéro de tome).

2. **L'artification comme processus doublement sélectif : « winner-take-all » sur les noms, mais aussi sur les supports (I.3.4).**  
   Le Gini de `0,956` (Top 5 = `45,3 %`, Top 20 = `69,6 %`) donne une traduction économique saisissante au constat d'« artification incomplète » de Seveau : la requalification de la bande dessinée en « neuvième art » n'a pas homogénéisé le marché, elle a au contraire **structuré un canon patrimonial ultra-étroit** où une poignée de classiques concentre l'essentiel de la valeur, laissant une immense « longue traîne » de planches d'auteurs moins consacrés à quelques centaines d'euros.

3. **Consécration muséale (Piette) vs valorisation marchande : quand la narration résiste aux beaux-arts (I.3.4).**  
   Le contraste entre **Schuiten** (où l'illustration couleur écrase la planche narrative de `+365 %`) et **Pratt** (où l'aquarelle détient les records à `376 k€`, mais où la planche narrative N&B de *Corto Maltese* tient à `13 409 €` sans écart statistique significatif) enrichit directement la discussion de Piette (p. 9–10). Il suggère que **deux régimes de valeur coexistent au sein même du panthéon** :
   * un **régime « beaux-arts / image autonome »** (dominant chez Schuiten, où l'œuvre proche du tableau autonome surpasse largement la page séquentielle) ;
   * un **régime « icône narrative »** (visible sur les planches N&B de *Corto Maltese* chez Pratt, où la puissance du récit et du personnage emblématique compense l'absence de couleur et de cadrage pictural).  
   Cette tension annonce **exactement** le test quantitatif général par vision par ordinateur de la **Section II.3** !

4. **Le circuit de vente comme filtre institutionnel — et pourquoi l'économétrie de la Partie II est indispensable (I.4).**  
   Le tableau des 7 maisons montre empiriquement que le marché public est segmenté en circuits très distincts (`131 €` à `8 799 €` médian). Mais il pose immédiatement la question méthodologique qui ouvre la Partie II : **quand une planche se vend cher chez Christie's ou Maghen, est-ce dû à ses qualités propres, au nom de son auteur, ou au filtre de sélection et au prestige de la maison ?** C'est précisément cette question que démêlera le modèle unifié *Hurdle* + décomposition de variance de la Partie II.

---

## 4. Récapitulatif : Où Placer Chaque Élément (Partie I vs Partie II vs Annexe)

| Élément empirique | Place optimale | Raison éditoriale |
|:---|:---|:---|
| Table 1 actualisée Master v2 + `87,3 %` planches N&B | **Partie I (I.1)** | Directement dans le fil de la définition matérielle |
| Décote des séries reprises (`-87 %` à `-94 %`, avec nuance époque) | **Partie I (I.2)** | Contrepoint concret à la pérennité éditoriale des séries |
| Concentration extrême (Gini `0,956`, Top 5 / Top 20) + contraste *Schuiten / Pratt* | **Partie I (I.3.4)** | Mesure directe de l'artification sélective & dialogue avec Piette |
| Stratification des 7 maisons (avec précautions sélection / Artcurial / galeries) | **Partie I (I.4)** | Prolonge empiriquement l'entretien Bourguet et la note 140 |
| **Table de statistiques descriptives** (~12–15 variables clés, dont **4 formats de planches** A4 → Grand format et hiérarchie dédicace/dessin/planche/couv.) | **Ouverture de la Partie II** | Présente proprement toutes les variables modélisées sans désordre |
| Dictionnaire complet des **62 variables** et protocole technique | **Annexe (`PDF corpus`)** | Préserve la fluidité académique de l'article |
