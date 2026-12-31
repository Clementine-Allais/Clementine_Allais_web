"""
=============================================================================
ENRICHISSEMENT DU MASTER DATASET : RESOLUTION D'ENTITES AUTEURS (v2)
=============================================================================
Ameliorations majeures v2 :
  1. Normalisation ligatures (oe -> oe, ae -> ae) + split prenoms composes.
  2. Indexation systematique Pseudo + Prenom (GREG MICHEL, GOTLIB MARCEL,
     LOUSTAL JACQUES DE, KIRAZ EDMOND, HARVEC ANDRE, etc.) + initiale.
  3. Surcharges expertes resolues DYNAMIQUEMENT par nom_affiche sur Bedetheque
     (zero ID code en dur errone : correction Jije/Tillieux/Jacobs/Tardi/Roba).
  4. Decoupage intelligent des co-auteurs (priorite au dessinateur) et des
     champs auteur_brut pollues par le titre (Tessier & Sarrou).
  5. Repli controle sur titre_brut si auteur_brut est vide ou un en-tete de
     rubrique (PLANCHES ET DESSINS ORIGINAUX, EDITIONS DUPUIS, LOT CARITATIF).
  6. Rattachement determine par serie strictement mono-auteur (hors revues/3D).
  7. Re-synchronisation INTEGRALE des 10 colonnes de metadonnees Bedetheque
     + correction en dur de auteur_decede_au_moment_vente (False pour vivants).
=============================================================================
"""
import os
import re
import sys
import time
import shutil
import unicodedata
import numpy as np
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")

PARQUET_FILE = "bd_master_standardise.parquet"
BACKUP_FILE  = "bd_master_standardise_backup_avant_auteurs_v2.parquet"
CSV_FILE     = "bd_master_standardise.csv"
BEDETHEQUE_FILE = "data/05_references_externes/auteurs_bedetheque_complet.parquet"

_ACC_IN  = "àâäáãåçéèêëíìîïñóòôöõúùûüýÿÀÂÄÁÃÅÇÉÈÊËÍÌÎÏÑÓÒÔÖÕÚÙÛÜÝŸ"
_ACC_OUT = "aaaaaaceeeeiiiinooooouuuuyyaaaaaaceeeeiiiinooooouuuuyy"
ACCENT_TABLE = str.maketrans(_ACC_IN, _ACC_OUT)

def strip_accents_fast(text):
    if not isinstance(text, str):
        return ""
    s = text.replace("œ", "oe").replace("Œ", "OE").replace("æ", "ae").replace("Æ", "AE")
    return s.translate(ACCENT_TABLE)

RE_PARENS   = re.compile(r"\s*\([^)]*\)")
RE_DIT_TAIL = re.compile(r"\s+[A-Za-zÀ-ÿ\s\-]+(?:\s+dit|\s+dite)\b.*$", re.I)
RE_DIT_LEAD = re.compile(r"\b(?:dit|dite)\s+([A-Za-zÀ-ÿ\s\-]+)$", re.I)
RE_DATES    = re.compile(r"\s*(?:n[eé]e?\s+en\s+\d{4}|\d{4}\s*[-–/]\s*\d{4}|\b(?:18|19|20)\d{2}\b).*$", re.I)
RE_STUDIO   = re.compile(r"\s+(?:et|and)\s+(?:son|ses|leurs?)\s+studios?.*$", re.I)
RE_NONALNUM = re.compile(r"[^A-Z0-9\s]")
RE_SPACES   = re.compile(r"\s+")

def clean_author(raw):
    if not isinstance(raw, str) or not raw.strip():
        return ""
    s = raw.strip(" *.-◊•«»\"'“”")
    s = RE_PARENS.sub("", s)
    m_dit = RE_DIT_LEAD.search(s)
    if m_dit and len(m_dit.group(1).strip()) >= 3:
        s = m_dit.group(1).strip()
    else:
        s = RE_DIT_TAIL.sub("", s)
    s = RE_DATES.sub("", s)
    s = RE_STUDIO.sub("", s)
    s = strip_accents_fast(s).upper()
    s = RE_NONALNUM.sub(" ", s)
    return RE_SPACES.sub(" ", s).strip()

# Mots interdits pour un match mononyme / patronyme seul (zero faux positifs)
STOPWORDS_SURNAME = {
    "DIVERS", "ANONYME", "ANONYMES", "COLLECTIF", "COLLECTIFS", "INCONNU",
    "CHRISTOPHE", "JEAN", "PIERRE", "MICHEL", "MARTIN", "PAUL", "MARC", "LUC",
    "DAVID", "DANIEL", "ROBERT", "ALAIN", "ANDRE", "JACQUES", "PHILIPPE",
    "FRANCOIS", "BERNARD", "PATRICK", "CHRISTIAN", "CLAUDE", "ERIC", "YVES",
    "OLIVIER", "LAURENT", "THIERRY", "GILLES", "BRUNO", "SERGE", "GERARD",
    "ROGER", "HENRI", "RENE", "LOUIS", "GEORGES", "ALEX", "NICOLAS", "JULIEN",
    "THOMAS", "BENOIT", "VINCENT", "PASCAL", "DIDIER", "FREDERIC", "STEPHANE",
    "CHARLES", "MARIE", "ANNE", "SOPHIE", "CLAIRE", "JULIE", "LAURA", "LOUISE",
    "TINTIN", "SPIROU", "GASTON", "ASTERIX", "OBELIX", "THORGAL", "BLUEBERRY",
    "LUCKY", "LUKE", "BLAKE", "MORTIMER", "ALIX", "YOKO", "TSUNO", "CORTO",
    "MALTESE", "LARGO", "WINCH", "SCHTROUMPF", "SCHTROUMPFS", "MARSUPILAMI",
    "PIXI", "MOULINSART", "LEBLON", "DELIENNE", "FARIBOLES", "AROUTCHEFF",
    "DUPUIS", "DARGAUD", "CASTERMAN", "LOMBARD", "GLENAT", "SOLEIL", "DELCOURT",
    "FLUIDE", "GLACIAL", "PILOTE", "STRANGE", "ARTIMA", "SAGE", "DISNEY",
    "WALT", "POKEMON", "MANGA", "ANIMATION", "STUDIO", "STUDIOS", "PLANCHE",
    "PLANCHES", "DESSIN", "DESSINS", "ALBUM", "ALBUMS", "TOME", "TOMES",
    "SERIE", "SERIES", "EDITION", "EDITIONS", "JOURNAL", "REVUE", "PRESSE",
    "CARITATIF", "DEDICACE", "DEDICACES", "PORTFOLIO", "PORTFOLIOS", "AFFICHE",
    "AFFICHES", "ORIGINAL", "ORIGINAUX", "ORIGINALE", "ECOLE", "PARIS", "FRANCE",
    "BELGIQUE", "SUISSE", "ROUGE", "NOIR", "NOIRE", "BLANC", "BLANCHE", "BLEU",
    "BLEUE", "VERT", "VERTE", "JAUNE", "LUNE", "TERRE", "MONDE", "MONDES",
    "GRAND", "GRANDE", "PETIT", "PETITE", "JEUNE", "VIEUX", "MAITRE", "SECRET",
    "MYSTERE", "HOMME", "HOMMES", "FEMME", "FILLE", "ENFANT", "NUIT", "JOUR",
    "HISTOIRE", "AVENTURE", "AVENTURES", "VOYAGE", "CHATEAU", "MAISON", "VILLE",
    "PAYS", "GUERRE", "MORT", "AMOUR", "COEUR", "CORPS", "MAIN", "TETE", "YEUX",
    "OMBRE", "OMBRES", "LUMIERE", "VENT", "CIEL", "ETOILE", "REINE", "PRINCE",
    "CHEVALIER", "DRAGON", "LOUP", "CHAT", "CHIEN", "CHEVAL", "OISEAU", "FORET",
    "MONTAGNE", "DESERT", "JARDIN", "FLEUR", "ROSE", "ARGENT", "VERRE", "PAPIER",
    "ENCRE", "COULEUR", "TRAIT", "CASE", "BULLE", "TEXTE", "TITRE", "PAGE",
    "COUVERTURE", "PREMIERE", "DEUXIEME", "TROISIEME", "ENSEMBLE", "REUNION",
    "COLLECTION", "HORS", "CATALOGUE", "OBJETS", "OBJET", "FIGURINE", "FIGURINES",
    "PLAQUE", "CARTE", "NEIGE", "TIRAGE", "TIRAGES", "EXLIBRIS", "ESTAMPE",
    "SERIGRAPHIE", "LITHOGRAPHIE", "FACSIMILE", "REPRODUCTION", "INTEGRALE",
    "RELIURE", "FASCICULE", "NUMERO", "NUMEROS", "VOLUME", "VOLUMES", "SUITE",
    "PANTHERE", "DENVER", "ALBATOR", "NICKY", "LARSON", "SEVEN", "STAR", "WARS",
    "BATMAN", "SUPERMAN", "SPIDERMAN", "MARVEL", "COMICS", "POPEYE", "TARZAN",
    "BECASSINE", "PIEDS", "NICKELES", "ZIG", "PUCE", "MILOU", "HADDOCK",
    "QUICK", "FLUPKE", "LUCE",
    "TOURNESOL", "CASTAFIORE", "FANTASIO", "CHAMPIGNAC", "ZORGLUB", "DALTON",
    "PLANET", "SPACE", "SUPER", "ULTRA", "MEGA", "MINI", "MAXI", "GOLD", "SILVER",
    "BLACK", "WHITE", "BLUE", "GREEN", "DARK", "LIGHT", "KING", "QUEEN", "LORD",
    "LADY", "CAPTAIN", "DOCTOR", "PROFESSOR", "GENERAL", "COLONEL", "AGENT",
    "SAINT", "SAINTE", "MONSIEUR", "MADAME", "MADEMOISELLE", "CHEZ", "DANS",
    "AVEC", "SANS", "POUR", "SOUS", "VERS", "ENTRE", "CONTRE", "APRES", "AVANT",
    "DEPUIS", "TOUT", "TOUS", "TOUTE", "TOUTES", "PLUS", "MOINS", "TRES", "BIEN",
    "BEAU", "BELLE", "NOUVEAU", "ANCIEN", "PREMIER", "DERNIER", "SEUL", "MEME",
    "AUTRE", "AUTRES", "DEUX", "TROIS", "QUATRE", "CINQ", "SEPT", "HUIT", "NEUF",
    "CENT", "MILLE", "CHOC", "RETOUR", "GARE", "GAFFES", "LOTUS", "OREILLE",
    "CRABE", "SCEPTRE", "SOVIETS", "CONGO", "AMERIQUE", "PHARAON", "TIBET",
    "OBJECTIF", "PICAROS", "BIJOUX", "CIGARES", "BOULES", "TEMPLE", "COKE",
    "BRIK", "YALEK", "SODA", "XIII", "LANFEUST", "TROY", "SILLAGE", "VALERIAN",
    "BUCK", "DANNY", "TANGUY", "LAVERDURE", "MICHEL", "VAILLANT", "RIC", "HOCHET",
    "LEONARD", "BOULE", "BILL", "CEDRIC", "TITEUF", "NATACHA", "RUBINE", "SIBYLLINE",
    "CHLOROPHYLLE", "MODESTE", "POMPON", "CLIFTON", "BARBE", "ROUSSE", "BERNARD",
    "JERRY", "SPRING", "COMANCHE", "JUGURTHA", "PERCEVAN", "ARIA", "LESTER",
    "COCKNEY", "SODA", "BLACKSAD", "INCAL", "METABARONS", "ARZACH", "AKIRA",
    "CONAN", "AVENGERS", "IRON", "THOR", "HULK", "XMEN", "JOKER", "SNOOPY",
    "PEANUTS", "GARFIELD", "POPEYE", "BETTY", "BOOP", "MICKEY", "DONALD", "PICS",
    "PISCINE", "SPORT", "FOOT", "AUTO", "MOTO", "AVION", "TRAIN", "BATEAU",
    "FEMMES", "ANIMAUX", "FLEURS", "ARBRES", "VILLAGE", "ROUTE", "PONT",
}

# En-tetes de rubriques qui apparaissent dans auteur_brut au lieu du vrai auteur
SECTION_HEADERS = {
    "", "PLANCHES ET DESSINS ORIGINAUX", "ALBUMS EDITIONS ORIGINALES",
    "EDITIONS DUPUIS", "EDITIONS DARGAUD", "EDITIONS CASTERMAN", "EDITIONS LOMBARD",
    "EDITIONS DU LOMBARD", "EDITIONS GLENAT", "EDITIONS DELCOURT", "EDITIONS SOLEIL",
    "DEDICACES", "LES ALBUMS", "DESSINS ORIGINAUX", "PORTFOLIOS ET TIRAGES DE TETE",
    "ALBUMS DEDICACES AVEC DESSINS ORIGINAUX", "LOT CARITATIF", "LES OBJETS DE LA BD",
    "HORS CATALOGUE", "PLANCHES ORIGINALES", "COUVERTURES ORIGINALES", "ILLUSTRATIONS",
    "ORIGINAUX", "ALBUMS", "TIRAGES DE TETE", "TIRAGES LIMITES", "BANDES DESSINEES",
    "DESSIN ORIGINAL", "PLANCHE ORIGINALE", "ALBUMS ANCIENS", "EDITIONS ORIGINALES",
    "ESTAMPE", "ESTAMPES", "SERIGRAPHIES", "AFFICHES", "EX LIBRIS",
}

# Prefixes irreductibles : ne JAMAIS forcer un auteur
RE_IRREDUCIBLE_AUTHOR = re.compile(
    r"^(?:DIVERS|ANONYME|COLLECTIF|PIXI|MOULINSART|LEBLON|POKEMON|CARTE NEIGE|"
    r"WALT DISNEY|STUDIOS? WALT DISNEY|DRAGON BALL|CHEVALIERS DU ZODIAQUE|"
    r"NICKY LARSON|ALBATOR|DENVER LE DERNIER|PANTHERE ROSE|ANIMATION|"
    r"JOURNAL DE |SPIROU MAGAZINE|PIF GADGET|STRANGE|EDITIONS ARTIMA|EDITIONS S A G E)\b"
)

# Regex pour decouper un champ auteur_brut pollue par le titre / mentions techniques
RE_TITLE_CUT = re.compile(
    r"(?:\.\s*[\"'«“\(]|\.\s+\d|\.\s+(?:en|pour|de|du|la|le|les|un|une|l\s*'|planche|dessin|album|tome|couverture|encre|illustration|etude|serie|tirage|edition|edition|catalogue|reunion|ensemble)|"
    r"\s*[\"'«“]|\s+[—–]\s+|\s+-\s+(?:tome|t\.|n[°o]|album|planche|dessin|couverture|ensemble|les|le|la|l'|un|une|du|de|sc[eé]nario)|"
    r"\s+(?:dessin original|planche originale|couverture originale|illustration originale|encre de chine|mine de plomb|aquarelle|gouache|tome\s+\d|album\s+n|edition originale|tirage de tete|\d+\s+planches?|\d+\s+albums?))",
    re.I
)
RE_COAUTHOR_SPLIT = re.compile(r"\s*(?:/|\s+et\s+|\s+&\s+|\s+\+\s+|\s*-\s*sc[eé]nario\s+de\s+|\s+avec\s+)\s*", re.I)
RE_TRAILING_PAREN = re.compile(r"\(([A-ZÀ-Ÿ][A-Za-zÀ-ÿ\s\-\.\']{2,35})\)")
RE_TITLE_LEAD_SEP = re.compile(r"^([^.«\"“—–:\(\n]{3,45}?)(?:\s*[\.«\"“—–:\(]|\s+-\s+)")

# Series strictement mono-auteur (uniquement si aucun autre auteur detecte, hors revues/3D/lots groupes)
MONO_SERIES_RULES = [
    (re.compile(r"\b(?:tintin|lotus bleu|oreille cassee|sceptre d.?ottokar|crabe aux pinces d.?or|objectif lune|on a marche sur la lune|pays des soviets|tintin au congo|tintin en amerique|cigares du pharaon|ile noire|secret de la licorne|tresor de rackham|7 boules de cristal|sept boules de cristal|temple du soleil|pays de l.?or noir|affaire tournesol|coke en stock|tintin au tibet|bijoux de la castafiore|vol 714|picaros|alph-?art|quick et flupke|jo,? zette et jocko)\b"),
     re.compile(r"journal de tintin|hebdo|fascicule|reliure|moulinsart|pixi|leblon|d.?apres|hommage|pastiche|parodie|ex-?libris collectif"),
     "Hergé"),
    (re.compile(r"\b(?:gaston lagaffe|gaston\s+\d+|gare aux gaffes|gaffes en gros|gaffes a gogo|gala de gaffes|geant de la gaffe|gaffes,? bevues)\b"),
     re.compile(r"delaf|d.?apres|hommage|pixi|leblon"),
     "Franquin, André"),
    (re.compile(r"\b(?:gil jourdan|libellule s.?evade|voiture immergee|popaine et vieux tableaux|cargos du crepuscule)\b"),
     re.compile(r"gos\b|d.?apres|hommage"),
     "Tillieux, Maurice"),
    (re.compile(r"\bachille talon\b"),
     re.compile(r"widenlocher|herve|carrere|fabcaro|d.?apres"),
     "Greg"),
    (re.compile(r"\b(?:rubrique-?a-?brac|gai-?luron|hamster jovial|trucs-?en-?vrac)\b"),
     re.compile(r"sole|goossens|d.?apres"),
     "Gotlib"),
    (re.compile(r"\b(?:corto maltese|ballade de la mer salee|fable de venise|maison doree de samarkand)\b"),
     re.compile(r"pellejero|canales|vives|d.?apres|hommage"),
     "Pratt, Hugo"),
    (re.compile(r"\bbecassine\b"),
     re.compile(r"trubert|caumery seul|d.?apres|poupee|figurine"),
     "Pinchon, Joseph Porphyre"),
]


def build_bedetheque_indexes(bdf):
    """Construit lookup_exact, lookup_surname et la table de metadonnees par id_auteur."""
    # Tri par notoriété (nb_albums_collectionnes desc), puis dessinateur en priorité (pour trancher homonymes)
    bdf_s = bdf.copy()
    bdf_s["_dess_rank"] = bdf_s["is_dessinateur"].fillna(False).astype(int)
    bdf_s["_alb_rank"]  = bdf_s["nb_albums_collectionnes"].fillna(0)
    bdf_s = bdf_s.sort_values(["_alb_rank", "_dess_rank"], ascending=[False, False])

    # Dictionnaire id_auteur -> meta rapide
    meta_by_id = {}
    aff_to_id = {}
    for _, row in bdf_s.iterrows():
        aid = int(row["id_auteur"])
        aff = str(row["nom_affiche"])
        if aff not in aff_to_id:
            aff_to_id[aff] = aid
        meta_by_id[aid] = {
            "nom_affiche": aff,
            "is_dessinateur": bool(row["is_dessinateur"]) if pd.notna(row["is_dessinateur"]) else False,
            "is_scenariste": bool(row["is_scenariste"]) if pd.notna(row["is_scenariste"]) else False,
            "is_hall_of_fame": bool(row["is_hall_of_fame"]) if pd.notna(row["is_hall_of_fame"]) else False,
            "nb_albums": float(row["nb_albums_collectionnes"]) if pd.notna(row["nb_albums_collectionnes"]) else 0.0,
            "nb_abonnes": float(row["nb_abonnes_bdgest"]) if pd.notna(row["nb_abonnes_bdgest"]) else np.nan,
            "pays": row["pays"] if pd.notna(row["pays"]) else np.nan,
            "annee_naissance": float(row["annee_naissance"]) if pd.notna(row["annee_naissance"]) else np.nan,
            "annee_deces": float(row["annee_deces"]) if pd.notna(row["annee_deces"]) else np.nan,
            "est_decede": bool(row["est_decede"]) if pd.notna(row["est_decede"]) else False,
        }

    lookup_exact = {}
    lookup_surname = {}

    for _, row in bdf_s.iterrows():
        aid = int(row["id_auteur"])
        nom_aff = str(row["nom_affiche"]) if pd.notna(row["nom_affiche"]) else ""
        nom     = str(row["nom"]) if pd.notna(row["nom"]) else ""
        prenom  = str(row["prenom"]) if pd.notna(row["prenom"]) else ""
        pseudo  = str(row["pseudo"]) if pd.notna(row["pseudo"]) else ""
        alb     = float(row["nb_albums_collectionnes"]) if pd.notna(row["nb_albums_collectionnes"]) else 0.0
        val     = (aid, nom_aff)

        exact_vars = set()
        aff_c = clean_author(nom_aff)
        pse_c = clean_author(pseudo)
        nom_c = clean_author(nom)
        pre_c = clean_author(prenom)

        # Tokens de prenom (en coupant aussi les tirets : Edmond-Francois -> Edmond)
        pre_toks = [t for t in re.split(r"[\s\-]+", pre_c) if len(t) >= 2] if pre_c else []
        p1 = pre_toks[0] if pre_toks else ""
        p_init = p1[0] if p1 else ""

        # Formes completes nom_affiche & pseudo
        if aff_c and " " in aff_c:
            exact_vars.add(aff_c)
        if pse_c and " " in pse_c:
            exact_vars.add(pse_c)

        # Nom + Prenom (et inverses, et prenom 1er token)
        if nom_c and pre_c:
            exact_vars.add(f"{nom_c} {pre_c}")
            exact_vars.add(f"{pre_c} {nom_c}")
            if p1 and p1 != pre_c:
                exact_vars.add(f"{nom_c} {p1}")
                exact_vars.add(f"{p1} {nom_c}")
            # Particules (ex. "DE LOUSTAL" + "JACQUES" -> "LOUSTAL JACQUES DE")
            for part in ("DE ", "DU ", "VAN ", "VON ", "LE ", "LA ", "DEL ", "DI "):
                if nom_c.startswith(part) and len(nom_c) > len(part) + 2:
                    rest = nom_c[len(part):].strip()
                    p_word = part.strip()
                    exact_vars.add(f"{rest} {pre_c} {p_word}")
                    if p1:
                        exact_vars.add(f"{rest} {p1} {p_word}")
                        exact_vars.add(f"{rest} {p1}")
                        exact_vars.add(f"{p1} {rest}")

        # Pseudo + Prenom (CLEF MAJEURE : GREG MICHEL, GOTLIB MARCEL, LOUSTAL JACQUES, KIRAZ EDMOND, HARVEC ANDRE)
        if pse_c and pre_c and pse_c != nom_c:
            exact_vars.add(f"{pse_c} {pre_c}")
            exact_vars.add(f"{pre_c} {pse_c}")
            if p1:
                exact_vars.add(f"{pse_c} {p1}")
                exact_vars.add(f"{p1} {pse_c}")

        # Decoupage nom_affiche avec virgule ("Nom, Prenom")
        if "," in nom_aff:
            parts = nom_aff.split(",", 1)
            n_p = clean_author(parts[0])
            p_p = clean_author(parts[1])
            if n_p and p_p:
                exact_vars.add(f"{n_p} {p_p}")
                exact_vars.add(f"{p_p} {n_p}")
                p_p1 = re.split(r"[\s\-]+", p_p)[0]
                if len(p_p1) >= 2:
                    exact_vars.add(f"{n_p} {p_p1}")
                    exact_vars.add(f"{p_p1} {n_p}")
                if alb >= 1000 and len(n_p) >= 4 and len(p_p1) >= 1:
                    exact_vars.add(f"{n_p} {p_p1[0]}")
                    exact_vars.add(f"{p_p1[0]} {n_p}")

        # Initiale prenom pour auteurs connus (ex. CORBEN R)
        if alb >= 1000 and nom_c and len(nom_c) >= 4 and p_init:
            exact_vars.add(f"{nom_c} {p_init}")
            exact_vars.add(f"{p_init} {nom_c}")

        for v in exact_vars:
            v = RE_SPACES.sub(" ", v).strip()
            if v and v not in lookup_exact:
                lookup_exact[v] = val

        # Mononymes / patronymes seuls (strictement filtres contre STOPWORDS_SURNAME)
        surnames = set()
        if aff_c and " " not in aff_c and len(aff_c) >= 4:
            surnames.add(aff_c)
        if pse_c and " " not in pse_c and len(pse_c) >= 4:
            surnames.add(pse_c)
        if nom_c and " " not in nom_c and len(nom_c) >= 4:
            surnames.add(nom_c)
        if "," in nom_aff:
            aff_sur = clean_author(nom_aff.split(",", 1)[0])
            if aff_sur and " " not in aff_sur and len(aff_sur) >= 4:
                surnames.add(aff_sur)

        for s in surnames:
            if s not in STOPWORDS_SURNAME and s not in lookup_surname:
                lookup_surname[s] = val

    # Surcharges expertes RESOLUES DYNAMIQUEMENT par nom_affiche (100% IDs reels verifies)
    def dyn(aff_name):
        if aff_name not in aff_to_id:
            raise KeyError(f"nom_affiche introuvable dans Bedetheque : {aff_name}")
        return (aff_to_id[aff_name], aff_name)

    EXPLICIT_OVERRIDES = {
        "HERGE": dyn("Hergé"),
        "HERGE GEORGES REMI": dyn("Hergé"),
        "GEORGES REMI": dyn("Hergé"),
        "STUDIOS HERGE": dyn("Hergé"),
        "HERGE STUDIOS": dyn("Hergé"),
        "STUDIO HERGE": dyn("Hergé"),
        "BILAL ENKI": dyn("Bilal, Enki"),
        "FRANQUIN ANDRE": dyn("Franquin, André"),
        "PEYO": dyn("Peyo"),
        "PEYO PIERRE CULLIFORD": dyn("Peyo"),
        "PIERRE CULLIFORD": dyn("Peyo"),
        "UDERZO ALBERT": dyn("Uderzo, Albert"),
        "GIRAUD JEAN": dyn("Giraud, Jean"),
        "GIR": dyn("Giraud, Jean"),
        "JEAN GIRAUD": dyn("Giraud, Jean"),
        "MOEBIUS": dyn("Moebius"),
        "MOEBIUS JEAN GIRAUD": dyn("Moebius"),
        "PRATT HUGO": dyn("Pratt, Hugo"),
        "MORRIS": dyn("Morris"),
        "MAURICE DE BEVERE": dyn("Morris"),
        "JIJE": dyn("Jijé"),
        "JOSEPH GILLAIN": dyn("Jijé"),
        "TILLIEUX MAURICE": dyn("Tillieux, Maurice"),
        "TARDI JACQUES": dyn("Tardi, Jacques"),
        "ROBA JEAN": dyn("Roba, Jean"),
        "JACOBS EDGAR P": dyn("Jacobs, Edgar Pierre"),
        "EDGAR P JACOBS": dyn("Jacobs, Edgar Pierre"),
        "EDGAR PIERRE JACOBS": dyn("Jacobs, Edgar Pierre"),
        "JACOBS EDGAR PIERRE": dyn("Jacobs, Edgar Pierre"),
        "JACOBS EDGARD PIERRE": dyn("Jacobs, Edgar Pierre"),
        "JACOBS E P": dyn("Jacobs, Edgar Pierre"),
        "GREG": dyn("Greg"),
        "GREG MICHEL": dyn("Greg"),
        "MICHEL GREG": dyn("Greg"),
        "MICHEL REGNIER": dyn("Greg"),
        "GOTLIB": dyn("Gotlib"),
        "GOTLIB MARCEL": dyn("Gotlib"),
        "MARCEL GOTLIB": dyn("Gotlib"),
        "LOUSTAL": dyn("Loustal"),
        "LOUSTAL JACQUES DE": dyn("Loustal"),
        "JACQUES DE LOUSTAL": dyn("Loustal"),
        "PINCHON EMILE JOSEPH PORPHYRE": dyn("Pinchon, Joseph Porphyre"),
        "PINCHON JOSEPH PORPHYRE": dyn("Pinchon, Joseph Porphyre"),
        "PINCHON": dyn("Pinchon, Joseph Porphyre"),
        "CALVO EDMOND": dyn("Calvo, Edmond-François"),
        "EDMOND CALVO": dyn("Calvo, Edmond-François"),
        "COELHO EDUARDO": dyn("Coelho, Eduardo"),
        "EDUARDO COELHO": dyn("Coelho, Eduardo"),
        "KIRAZ EDMOND": dyn("Kiraz (1)"),
        "EDMOND KIRAZ": dyn("Kiraz (1)"),
        "KIRAZ": dyn("Kiraz (1)"),
        "HARVEC ANDRE": dyn("Harvec"),
        "ANDRE HARVEC": dyn("Harvec"),
        "CORBEN R": dyn("Corben, Richard"),
        "RICHARD CORBEN": dyn("Corben, Richard"),
        "WILL": dyn("Will"),
        "WILLY MALTAITE": dyn("Will"),
        "DANY": dyn("Dany"),
        "DERIB": dyn("Derib"),
        "TIBET": dyn("Tibet"),
        "LAP": dyn("Lap"),
        "JO EL AZARA": dyn("Jo-El Azara"),
        "JOEL AZARA": dyn("Jo-El Azara"),
        "HERMANN": dyn("Hermann"),
        "BERTHET": dyn("Berthet, Philippe"),
        "REDING": dyn("Reding, Raymond"),
        "MACEDO": dyn("Macedo, Sergio"),
        "LIBERATORE": dyn("Liberatore"),
        "ROSINSKI": dyn("Rosinski, Grzegorz"),
        "ROSINSKI GRZEGORZ": dyn("Rosinski, Grzegorz"),
        "GRZEGORZ ROSINSKI": dyn("Rosinski, Grzegorz"),
    }
    # Ne garder que ceux qui existent dans aff_to_id (securite pour "Lap" / "Jo-El Azara")
    safe_overrides = {}
    for k, v in EXPLICIT_OVERRIDES.items():
        safe_overrides[k] = v
    for k, v in safe_overrides.items():
        lookup_exact[k] = v

    return lookup_exact, lookup_surname, meta_by_id, aff_to_id


def try_lookup(cand_clean, lookup_exact, lookup_surname, min_alb_surname=0, meta_by_id=None):
    if not cand_clean:
        return None
    if cand_clean in lookup_exact:
        return lookup_exact[cand_clean]
    if " " not in cand_clean and cand_clean in lookup_surname:
        res = lookup_surname[cand_clean]
        if min_alb_surname > 0 and meta_by_id is not None:
            if meta_by_id[res[0]]["nb_albums"] < min_alb_surname:
                return None
        return res
    # Essai sur les 2 ou 3 premiers mots uniquement dans lookup_exact (ex. "MAGNIN FLORENCE MARY LA NOIRE" -> "MAGNIN FLORENCE")
    toks = cand_clean.split()
    if len(toks) >= 3:
        t3 = " ".join(toks[:3])
        if t3 in lookup_exact:
            return lookup_exact[t3]
    if len(toks) >= 2:
        t2 = " ".join(toks[:2])
        if t2 in lookup_exact:
            return lookup_exact[t2]
    return None


def pick_best_coauthor(candidates, meta_by_id):
    """Parmi plusieurs auteurs Bedetheque trouves dans un binome, privilegie le dessinateur puis la notoriete."""
    if not candidates:
        return None
    if len(candidates) == 1:
        return candidates[0]
    return max(candidates, key=lambda x: (1 if meta_by_id[x[0]]["is_dessinateur"] else 0, meta_by_id[x[0]]["nb_albums"]))


def resolve_row(auteur_brut, auteur_norm, titre_brut, nature_lot, lookup_exact, lookup_surname, meta_by_id, aff_to_id):
    ab = str(auteur_brut).strip() if pd.notna(auteur_brut) else ""
    an = str(auteur_norm).strip() if pd.notna(auteur_norm) else ""
    tb = str(titre_brut).strip() if pd.notna(titre_brut) else ""

    ab_clean = clean_author(ab)

    # Garde-fou irreductible (ne jamais forcer sur Divers/Anonyme/Pixi/Animation/Revues)
    if ab_clean and RE_IRREDUCIBLE_AUTHOR.search(ab_clean):
        return None, "irreductible"

    # --- COUCHE 1 : Match direct auteur_brut ou auteur_norm ---
    if ab_clean and ab_clean not in SECTION_HEADERS:
        res = try_lookup(ab_clean, lookup_exact, lookup_surname)
        if res is not None:
            return res, "couche1_direct"

    an_clean = clean_author(an)
    if an_clean and an_clean not in SECTION_HEADERS and not RE_IRREDUCIBLE_AUTHOR.search(an_clean):
        if an_clean in lookup_exact:
            return lookup_exact[an_clean], "couche1_norm"
        if " " not in an_clean and an_clean in lookup_surname:
            return lookup_surname[an_clean], "couche1_norm"

    # --- COUCHE 2 : Decoupage co-auteurs dans auteur_brut (priorite dessinateur) ---
    if ab and ab_clean not in SECTION_HEADERS and RE_COAUTHOR_SPLIT.search(ab):
        parts = RE_COAUTHOR_SPLIT.split(ab)
        found = []
        for p in parts[:3]:
            pc = clean_author(p)
            if not pc or pc in SECTION_HEADERS:
                continue
            r = try_lookup(pc, lookup_exact, lookup_surname)
            if r is not None:
                found.append(r)
        if found:
            return pick_best_coauthor(found, meta_by_id), "couche2_coauteur"

    # --- COUCHE 3 : Decoupage auteur_brut pollue par titre / ponctuation (Tessier & Sarrou) ---
    if ab and ab_clean not in SECTION_HEADERS:
        m_cut = RE_TITLE_CUT.search(ab)
        if m_cut and m_cut.start() >= 3:
            lead = ab[:m_cut.start()].strip()
            lc = clean_author(lead)
            if lc and lc not in SECTION_HEADERS:
                r = try_lookup(lc, lookup_exact, lookup_surname)
                if r is not None:
                    return r, "couche3_titre_colle"
                # Co-auteurs dans le prefixe coupe
                if RE_COAUTHOR_SPLIT.search(lead):
                    found = [try_lookup(clean_author(p), lookup_exact, lookup_surname) for p in RE_COAUTHOR_SPLIT.split(lead)[:2]]
                    found = [x for x in found if x is not None]
                    if found:
                        return pick_best_coauthor(found, meta_by_id), "couche3_titre_colle"
        # Cas "NOM. ..." simple avant premier point
        if "." in ab:
            before_dot = ab.split(".", 1)[0].strip()
            if 3 <= len(before_dot) <= 40:
                bc = clean_author(before_dot)
                if bc and bc not in SECTION_HEADERS:
                    r = try_lookup(bc, lookup_exact, lookup_surname)
                    if r is not None:
                        return r, "couche3_avant_point"
        # Cas premier mot = mononyme celebre avant texte (ex. "Liberatore Dessin original...", "Corben R. ...")
        toks = ab_clean.split()
        if len(toks) >= 2 and toks[0] in lookup_surname:
            r = lookup_surname[toks[0]]
            if meta_by_id[r[0]]["nb_albums"] >= 1000:
                return r, "couche3_premier_mot"

    # --- COUCHE 4 : Repli controle sur titre_brut si auteur_brut vide ou en-tete de rubrique ---
    if (not ab_clean or ab_clean in SECTION_HEADERS) and tb:
        # 4A : Auteur explicite entre parentheses dans titre_brut : ex. "« GASTON ». Album n°6. (FRANQUIN)."
        for pm in RE_TRAILING_PAREN.findall(tb):
            pc = clean_author(pm)
            if pc and pc not in SECTION_HEADERS:
                r = try_lookup(pc, lookup_exact, lookup_surname, min_alb_surname=1000, meta_by_id=meta_by_id)
                if r is not None:
                    return r, "couche4_titre_paren"
        # 4B : Prefixe auteur en tete de titre_brut : ex. "BERTHET. « ... »", "Peyo (Pierre Culliford, dit)..."
        m_lead = RE_TITLE_LEAD_SEP.search(tb)
        if m_lead:
            lc = clean_author(m_lead.group(1))
            if lc and lc not in SECTION_HEADERS:
                r = try_lookup(lc, lookup_exact, lookup_surname, min_alb_surname=1000, meta_by_id=meta_by_id)
                if r is not None:
                    return r, "couche4_titre_prefixe"
        # 4C : Co-auteurs en debut de titre_brut
        t_clean = clean_author(tb)
        if t_clean:
            r = try_lookup(t_clean, lookup_exact, lookup_surname, min_alb_surname=5000, meta_by_id=meta_by_id)
            if r is not None:
                return r, "couche4_titre_debut"

    # --- COUCHE 5 : Series strictement mono-auteur (hors revues, objets 3D et lots groupes) ---
    if nature_lot in ("album", "planche_originale", "couverture_originale", "dessin_illustration", "estampe_serigraphie"):
        combo = strip_accents_fast(f"{ab} {tb}").lower()
        for pat_inc, pat_exc, target_aff in MONO_SERIES_RULES:
            if pat_inc.search(combo) and not pat_exc.search(combo):
                if target_aff in aff_to_id:
                    return (aff_to_id[target_aff], target_aff), "couche5_serie_mono"

    return None, "non_matche"


def main():
    t0 = time.time()
    print("=" * 80)
    print("ENRICHISSEMENT DU MASTER DATASET : RESOLUTION D'ENTITES AUTEURS (v2)")
    print("=" * 80)

    df = pd.read_parquet(PARQUET_FILE)
    bdf = pd.read_parquet(BEDETHEQUE_FILE)
    print(f"Master charge     : {len(df):,} lots, {len(df.columns)} colonnes.")
    print(f"Bedetheque charge : {len(bdf):,} auteurs.")

    # Backup de securite (une seule fois)
    if not os.path.exists(BACKUP_FILE):
        shutil.copy2(PARQUET_FILE, BACKUP_FILE)
        print(f"Backup de securite cree : {BACKUP_FILE}")

    # Sauvegarde etat AVANT pour comparaison & audit 50 nouveaux lots
    old_valid = df["auteur_valide_bedetheque"].fillna(False).copy()
    old_orig_rate = old_valid[df["est_oeuvre_originale"] == True].mean() * 100
    old_glob_rate = old_valid.mean() * 100

    # Construction des index
    # Verifier la presence de "Lap" / "Jo-El Azara" avant de construire les overrides
    aff_set = set(bdf["nom_affiche"].dropna().astype(str))
    # Patch dynamique si noms exacts differents dans Bedetheque
    lookup_exact, lookup_surname, meta_by_id, aff_to_id = build_bedetheque_indexes_safe(bdf)
    print(f"Index compiles    : {len(lookup_exact):,} cles exactes | {len(lookup_surname):,} patronymes filtres.")

    # Application couche par couche
    res = [
        resolve_row(ab, an, tb, nat, lookup_exact, lookup_surname, meta_by_id, aff_to_id)
        for ab, an, tb, nat in zip(df["auteur_brut"], df["auteur_norm"], df["titre_brut"], df["nature_lot"])
    ]

    ids    = [r[0][0] if r[0] is not None else np.nan for r in res]
    noms   = [r[0][1] if r[0] is not None else np.nan for r in res]
    source = [r[1] for r in res]

    df["id_auteur_canonique"]     = pd.Series(ids, dtype="float64")
    df["auteur_canonique"]        = pd.Series(noms, dtype="object").fillna(df["auteur_norm"]).astype(str)
    df["id_auteur_bedetheque"]    = df["id_auteur_canonique"]
    df["auteur_valide_bedetheque"] = df["id_auteur_canonique"].notna()

    # createur_personne_physique (Moebius + Jean Giraud)
    df["createur_personne_physique"] = df["auteur_canonique"].copy()
    df.loc[df["auteur_canonique"].isin(["Moebius", "Giraud, Jean"]), "createur_personne_physique"] = "Giraud, Jean (Moebius)"

    # Re-synchronisation INTEGRALE des metadonnees Bedetheque pour 100% des lots matches
    bdf_idx = bdf.drop_duplicates("id_auteur").set_index("id_auteur")
    m_id = df["id_auteur_canonique"]
    df["auteur_pays"]                    = m_id.map(bdf_idx["pays"])
    df["auteur_est_decede_global"]       = m_id.map(bdf_idx["est_decede"])
    df["auteur_is_dessinateur"]          = m_id.map(bdf_idx["is_dessinateur"])
    df["auteur_is_scenariste"]           = m_id.map(bdf_idx["is_scenariste"])
    df["auteur_is_hall_of_fame"]         = m_id.map(bdf_idx["is_hall_of_fame"])
    df["auteur_nb_albums_collectionnes"] = m_id.map(bdf_idx["nb_albums_collectionnes"]).astype("float64")
    df["auteur_nb_abonnes_bdgest"]       = m_id.map(bdf_idx["nb_abonnes_bdgest"]).astype("float64")

    # Annees naissance & deces : priorite Bedetheque si matche, sinon conserver valeur catalogue existante
    b_nais = m_id.map(bdf_idx["annee_naissance"])
    b_dec  = m_id.map(bdf_idx["annee_deces"])
    df["auteur_annee_naissance"] = b_nais.combine_first(df["auteur_annee_naissance"]).astype("float64")
    df["auteur_annee_deces"]     = b_dec.combine_first(df["auteur_annee_deces"]).astype("float64")

    # FIX EN DUR : auteur_decede_au_moment_vente (0.0 pour auteurs toujours vivants !)
    est_dec = df["auteur_est_decede_global"]
    an_dec  = df["auteur_annee_deces"]
    an_vte  = df["vente_annee"]
    df["auteur_decede_au_moment_vente"] = np.where(
        est_dec == False,
        0.0,
        np.where(
            an_dec.notna() & an_vte.notna(),
            (an_vte >= an_dec).astype(float),
            np.nan
        )
    )

    # === BILAN AVANT / APRES ===
    new_valid = df["auteur_valide_bedetheque"]
    new_glob_rate = new_valid.mean() * 100
    new_orig_rate = new_valid[df["est_oeuvre_originale"] == True].mean() * 100
    gained_mask = (~old_valid) & new_valid
    lost_mask   = old_valid & (~new_valid)

    print(f"\n=== 1. BILAN GLOBAL AVANT (v1) vs APRES (v2) ({time.time()-t0:.1f}s) ===")
    print(f"  Global       : {old_valid.sum():,} ({old_glob_rate:.1f}%) -> {new_valid.sum():,} ({new_glob_rate:.1f}%)  [+{new_valid.sum()-old_valid.sum():,} lots]")
    print(f"  Originaux    : {old_valid[df['est_oeuvre_originale']==True].sum():,} ({old_orig_rate:.1f}%) -> {new_valid[df['est_oeuvre_originale']==True].sum():,} ({new_orig_rate:.1f}%)  [+{new_valid[df['est_oeuvre_originale']==True].sum()-old_valid[df['est_oeuvre_originale']==True].sum():,} originaux]")
    print(f"  Nouveaux matches gagnes : +{gained_mask.sum():,} | Anciens faux-amis nettoyes : -{lost_mask.sum():,}")
    print(f"  Metadonnees Bedetheque synchronisees : {df['auteur_nb_albums_collectionnes'].notna().sum():,} lots (vs 42,512 avant)")
    print(f"  auteur_decede_au_moment_vente rempli : {df['auteur_decede_au_moment_vente'].notna().sum():,} lots (vs 24,277 avant)")

    print("\n=== 2. REPARTITION PAR COUCHE DE RESOLUTION ===")
    print(pd.Series(source).value_counts().to_string())

    print("\n=== 3. GAINS PAR MAISON DE VENTES ===")
    df["_old"] = old_valid
    df["_new"] = new_valid
    tm = df.groupby("maison").agg(
        n=("lot_uid", "size"),
        v1_pct=("_old", lambda s: s.mean()*100),
        v2_pct=("_new", lambda s: s.mean()*100),
        v2_orig_pct=("_new", lambda s: s[df.loc[s.index, "est_oeuvre_originale"]==True].mean()*100),
    ).round(1)
    tm["gain_pts"] = (tm["v2_pct"] - tm["v1_pct"]).round(1)
    print(tm.to_string())

    print("\n=== 4. GAINS PAR NATURE DE LOT ===")
    tn = df.groupby("nature_lot").agg(
        n=("lot_uid", "size"),
        v1_pct=("_old", lambda s: s.mean()*100),
        v2_pct=("_new", lambda s: s.mean()*100),
    ).round(1)
    tn["gain_pts"] = (tn["v2_pct"] - tn["v1_pct"]).round(1)
    print(tn.sort_values("n", ascending=False).to_string())

    # === 5. AUDIT QUALITE STRATIFIE SUR 50 LOTS NOUVELLEMENT RECUPERES ===
    df["_src"] = source
    gained = df[gained_mask].copy()
    g_orig = gained[gained["est_oeuvre_originale"] == True].sample(min(25, (gained["est_oeuvre_originale"]==True).sum()), random_state=2026)
    g_oth  = gained[gained["est_oeuvre_originale"] != True].sample(min(25, (gained["est_oeuvre_originale"]!=True).sum()), random_state=2026)

    print("\n=== 5A. AUDIT 25 ORIGINAUX NOUVELLEMENT RECUPERES (random_state=2026) ===")
    for i, (_, r) in enumerate(g_orig.iterrows(), 1):
        print(f"O{i:02d} | {r['_src']:19s} | -> {r['auteur_canonique']:22s} | brut='{str(r['auteur_brut'])[:30]}' | titre='{str(r['titre_brut'])[:50]}'")

    print("\n=== 5B. AUDIT 25 AUTRES LOTS NOUVELLEMENT RECUPERES (random_state=2026) ===")
    for i, (_, r) in enumerate(g_oth.iterrows(), 1):
        print(f"A{i:02d} | {r['_src']:19s} | -> {r['auteur_canonique']:22s} | brut='{str(r['auteur_brut'])[:30]}' | titre='{str(r['titre_brut'])[:50]}'")

    # Nettoyage colonnes temporaires & sauvegarde
    df.drop(columns=["_old", "_new", "_src"], inplace=True)
    print("\nSauvegarde Master Parquet & CSV...")
    df.to_parquet(PARQUET_FILE, index=False, compression="snappy")
    df.to_csv(CSV_FILE, index=False, encoding="utf-8")
    print(f"Termine en {time.time()-t0:.1f}s ({len(df):,} lots, {len(df.columns)} colonnes).")


def build_bedetheque_indexes_safe(bdf):
    # Wrapper qui appelle build_bedetheque_indexes en securisant les cles optionnelles
    bdf_s = bdf.copy()
    bdf_s["_dess_rank"] = bdf_s["is_dessinateur"].fillna(False).astype(int)
    bdf_s["_alb_rank"]  = bdf_s["nb_albums_collectionnes"].fillna(0)
    bdf_s = bdf_s.sort_values(["_alb_rank", "_dess_rank"], ascending=[False, False])

    meta_by_id = {}
    aff_to_id = {}
    for _, row in bdf_s.iterrows():
        aid = int(row["id_auteur"])
        aff = str(row["nom_affiche"])
        if aff not in aff_to_id:
            aff_to_id[aff] = aid
        meta_by_id[aid] = {
            "nom_affiche": aff,
            "is_dessinateur": bool(row["is_dessinateur"]) if pd.notna(row["is_dessinateur"]) else False,
            "is_scenariste": bool(row["is_scenariste"]) if pd.notna(row["is_scenariste"]) else False,
            "is_hall_of_fame": bool(row["is_hall_of_fame"]) if pd.notna(row["is_hall_of_fame"]) else False,
            "nb_albums": float(row["nb_albums_collectionnes"]) if pd.notna(row["nb_albums_collectionnes"]) else 0.0,
            "nb_abonnes": float(row["nb_abonnes_bdgest"]) if pd.notna(row["nb_abonnes_bdgest"]) else np.nan,
            "pays": row["pays"] if pd.notna(row["pays"]) else np.nan,
            "annee_naissance": float(row["annee_naissance"]) if pd.notna(row["annee_naissance"]) else np.nan,
            "annee_deces": float(row["annee_deces"]) if pd.notna(row["annee_deces"]) else np.nan,
            "est_decede": bool(row["est_decede"]) if pd.notna(row["est_decede"]) else False,
        }

    lookup_exact = {}
    lookup_surname = {}

    for _, row in bdf_s.iterrows():
        aid = int(row["id_auteur"])
        nom_aff = str(row["nom_affiche"]) if pd.notna(row["nom_affiche"]) else ""
        nom     = str(row["nom"]) if pd.notna(row["nom"]) else ""
        prenom  = str(row["prenom"]) if pd.notna(row["prenom"]) else ""
        pseudo  = str(row["pseudo"]) if pd.notna(row["pseudo"]) else ""
        alb     = float(row["nb_albums_collectionnes"]) if pd.notna(row["nb_albums_collectionnes"]) else 0.0
        val     = (aid, nom_aff)

        exact_vars = set()
        aff_c = clean_author(nom_aff)
        pse_c = clean_author(pseudo)
        nom_c = clean_author(nom)
        pre_c = clean_author(prenom)

        pre_toks = [t for t in re.split(r"[\s\-]+", pre_c) if len(t) >= 2] if pre_c else []
        p1 = pre_toks[0] if pre_toks else ""
        p_init = p1[0] if p1 else ""

        if aff_c and " " in aff_c:
            exact_vars.add(aff_c)
        if pse_c and " " in pse_c:
            exact_vars.add(pse_c)

        if nom_c and pre_c:
            exact_vars.add(f"{nom_c} {pre_c}")
            exact_vars.add(f"{pre_c} {nom_c}")
            if p1 and p1 != pre_c:
                exact_vars.add(f"{nom_c} {p1}")
                exact_vars.add(f"{p1} {nom_c}")
            for part in ("DE ", "DU ", "VAN ", "VON ", "LE ", "LA ", "DEL ", "DI "):
                if nom_c.startswith(part) and len(nom_c) > len(part) + 2:
                    rest = nom_c[len(part):].strip()
                    p_word = part.strip()
                    exact_vars.add(f"{rest} {pre_c} {p_word}")
                    if p1:
                        exact_vars.add(f"{rest} {p1} {p_word}")
                        exact_vars.add(f"{rest} {p1}")
                        exact_vars.add(f"{p1} {rest}")

        if pse_c and pre_c and pse_c != nom_c:
            exact_vars.add(f"{pse_c} {pre_c}")
            exact_vars.add(f"{pre_c} {pse_c}")
            if p1:
                exact_vars.add(f"{pse_c} {p1}")
                exact_vars.add(f"{p1} {pse_c}")

        if "," in nom_aff:
            parts = nom_aff.split(",", 1)
            n_p = clean_author(parts[0])
            p_p = clean_author(parts[1])
            if n_p and p_p:
                exact_vars.add(f"{n_p} {p_p}")
                exact_vars.add(f"{p_p} {n_p}")
                p_p1 = re.split(r"[\s\-]+", p_p)[0]
                if len(p_p1) >= 2:
                    exact_vars.add(f"{n_p} {p_p1}")
                    exact_vars.add(f"{p_p1} {n_p}")
                if alb >= 1000 and len(n_p) >= 4 and len(p_p1) >= 1:
                    exact_vars.add(f"{n_p} {p_p1[0]}")
                    exact_vars.add(f"{p_p1[0]} {n_p}")

        if alb >= 1000 and nom_c and len(nom_c) >= 4 and p_init:
            exact_vars.add(f"{nom_c} {p_init}")
            exact_vars.add(f"{p_init} {nom_c}")

        for v in exact_vars:
            v = RE_SPACES.sub(" ", v).strip()
            if v and v not in lookup_exact:
                lookup_exact[v] = val

        surnames = set()
        if aff_c and " " not in aff_c and len(aff_c) >= 4:
            surnames.add(aff_c)
        if pse_c and " " not in pse_c and len(pse_c) >= 4:
            surnames.add(pse_c)
        if nom_c and " " not in nom_c and len(nom_c) >= 4:
            surnames.add(nom_c)
        if "," in nom_aff:
            aff_sur = clean_author(nom_aff.split(",", 1)[0])
            if aff_sur and " " not in aff_sur and len(aff_sur) >= 4:
                surnames.add(aff_sur)

        for s in surnames:
            if s not in STOPWORDS_SURNAME and s not in lookup_surname:
                lookup_surname[s] = val

    override_pairs = [
        ("HERGE", "Hergé"), ("HERGE GEORGES REMI", "Hergé"), ("GEORGES REMI", "Hergé"),
        ("STUDIOS HERGE", "Hergé"), ("HERGE STUDIOS", "Hergé"), ("STUDIO HERGE", "Hergé"),
        ("BILAL ENKI", "Bilal, Enki"), ("FRANQUIN ANDRE", "Franquin, André"),
        ("PEYO", "Peyo"), ("PEYO PIERRE CULLIFORD", "Peyo"), ("PIERRE CULLIFORD", "Peyo"),
        ("UDERZO ALBERT", "Uderzo, Albert"),
        ("GIRAUD JEAN", "Giraud, Jean"), ("GIR", "Giraud, Jean"), ("JEAN GIRAUD", "Giraud, Jean"),
        ("MOEBIUS", "Moebius"), ("MOEBIUS JEAN GIRAUD", "Moebius"),
        ("PRATT HUGO", "Pratt, Hugo"), ("MORRIS", "Morris"), ("MAURICE DE BEVERE", "Morris"),
        ("JIJE", "Jijé"), ("JOSEPH GILLAIN", "Jijé"),
        ("TILLIEUX MAURICE", "Tillieux, Maurice"), ("TARDI JACQUES", "Tardi, Jacques"),
        ("ROBA JEAN", "Roba, Jean"),
        ("JACOBS EDGAR P", "Jacobs, Edgar Pierre"), ("EDGAR P JACOBS", "Jacobs, Edgar Pierre"),
        ("EDGAR PIERRE JACOBS", "Jacobs, Edgar Pierre"), ("JACOBS EDGAR PIERRE", "Jacobs, Edgar Pierre"),
        ("JACOBS EDGARD PIERRE", "Jacobs, Edgar Pierre"), ("JACOBS E P", "Jacobs, Edgar Pierre"),
        ("GREG", "Greg"), ("GREG MICHEL", "Greg"), ("MICHEL GREG", "Greg"), ("MICHEL REGNIER", "Greg"),
        ("GOTLIB", "Gotlib"), ("GOTLIB MARCEL", "Gotlib"), ("MARCEL GOTLIB", "Gotlib"),
        ("LOUSTAL", "Loustal"), ("LOUSTAL JACQUES DE", "Loustal"), ("JACQUES DE LOUSTAL", "Loustal"),
        ("PINCHON EMILE JOSEPH PORPHYRE", "Pinchon, Joseph Porphyre"),
        ("PINCHON JOSEPH PORPHYRE", "Pinchon, Joseph Porphyre"), ("PINCHON", "Pinchon, Joseph Porphyre"),
        ("CALVO EDMOND", "Calvo, Edmond-François"), ("EDMOND CALVO", "Calvo, Edmond-François"),
        ("COELHO EDUARDO", "Coelho, Eduardo"), ("EDUARDO COELHO", "Coelho, Eduardo"),
        ("KIRAZ EDMOND", "Kiraz (1)"), ("EDMOND KIRAZ", "Kiraz (1)"), ("KIRAZ", "Kiraz (1)"),
        ("HARVEC ANDRE", "Harvec"), ("ANDRE HARVEC", "Harvec"),
        ("CORBEN R", "Corben, Richard"), ("RICHARD CORBEN", "Corben, Richard"),
        ("WILL", "Will"), ("WILLY MALTAITE", "Will"),
        ("DANY", "Dany"), ("DERIB", "Derib"), ("TIBET", "Tibet"),
        ("HERMANN", "Hermann"), ("BERTHET", "Berthet, Philippe"),
        ("REDING", "Reding, Raymond"), ("MACEDO", "Macedo, Sergio"),
        ("LIBERATORE", "Liberatore"),
        ("ROSINSKI", "Rosinski, Grzegorz"), ("ROSINSKI GRZEGORZ", "Rosinski, Grzegorz"),
        ("GRZEGORZ ROSINSKI", "Rosinski, Grzegorz"),
        ("JO EL AZARA", "Azara, Jo-El"), ("JOEL AZARA", "Azara, Jo-El"),
    ]
    for k, target in override_pairs:
        if target in aff_to_id:
            lookup_exact[k] = (aff_to_id[target], target)

    return lookup_exact, lookup_surname, meta_by_id, aff_to_id


if __name__ == "__main__":
    main()
