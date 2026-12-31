"""
=============================================================================
EXTRACTEUR HYBRIDE DETERMINISTE : numero_tome / est_tome_1 / tranche_tome
Couche 1 : Regex stricte enrichie (anti-faux-amis Journal/Planche/Multi-tomes)
Couche 2 : Dictionnaire bibliographique officiel des grandes séries franco-belges
           (conditionné sur l'auteur ou le nom de série -> 0 collision)
=============================================================================
"""
import re
import unicodedata
import numpy as np
import pandas as pd
import statsmodels.api as sm

PARQUET = "bd_master_standardise.parquet"
CSV     = "bd_master_standardise.csv"

_ACC_IN  = "àâäáãåçéèêëíìîïñóòôöõúùûüýÿÀÂÄÁÃÅÇÉÈÊËÍÌÎÏÑÓÒÔÖÕÚÙÛÜÝŸ"
_ACC_OUT = "aaaaaaceeeeiiiinooooouuuuyyaaaaaaceeeeiiiinooooouuuuyy"
ACCENT_TABLE = str.maketrans(_ACC_IN, _ACC_OUT)

def norm_str(s):
    if not isinstance(s, str):
        return ""
    return s.translate(ACCENT_TABLE).lower().replace("œ", "oe").replace("æ", "ae")

# -----------------------------------------------------------------------------
# COUCHE 2 : DICTIONNAIRE BIBLIOGRAPHIQUE VERIFIE (conditionné par contexte)
# Format : (regex_contexte_serie_ou_auteur, {regex_titre_normalise: numero_tome})
# -----------------------------------------------------------------------------
SERIES_CATALOG = [
    # 1. TINTIN (Hergé) - numérotation canonique officielle 1 à 24
    (r"herge|tintin", {
        r"\bsoviets\b": 1,
        r"\btintin au congo\b|\bau congo\b": 2,
        r"\btintin en amerique\b|\ben amerique\b": 3,
        r"\bcigares du pharaon\b": 4,
        r"\blotus bleu\b": 5,
        r"\boreille cassee\b": 6,
        r"\bile noire\b": 7,
        r"\bsceptre d.?ottokar\b": 8,
        r"\bcrabe aux pinces d.?or\b": 9,
        r"\betoile mysterieuse\b": 10,
        r"\bsecret de la licorne\b": 11,
        r"\btresor de rackham\b": 12,
        r"\b7 boules de cristal\b|\bsept boules de cristal\b": 13,
        r"\btemple du soleil\b": 14,
        r"\bpays de l.?or noir\b": 15,
        r"\bobjectif lune\b": 16,
        r"\bon a marche sur la lune\b": 17,
        r"\baffaire tournesol\b": 18,
        r"\bcoke en stock\b": 19,
        r"\btintin au tibet\b|\bau tibet\b": 20,
        r"\bbijoux de la castafiore\b": 21,
        r"\bvol 714\b": 22,
        r"\bpicaros\b": 23,
        r"\balph-?art\b": 24,
    }),
    # 2. ASTERIX (Goscinny / Uderzo)
    (r"uderzo|asterix|goscinny", {
        r"\basterix le gaulois\b": 1,
        r"\bserpe d.?or\b": 2,
        r"\basterix et les goths\b|\bles goths\b": 3,
        r"\basterix gladiateur\b": 4,
        r"\btour de gaule\b": 5,
        r"\basterix et cleopatre\b": 6,
        r"\bcombat des chefs\b": 7,
        r"\bchez les bretons\b": 8,
        r"\bet les normands\b": 9,
        r"\basterix legionnaire\b": 10,
        r"\bbouclier arverne\b": 11,
        r"\bjeux olympiques\b": 12,
        r"\ble chaudron\b": 13,
        r"\ben hispanie\b": 14,
        r"\bla zizanie\b": 15,
        r"\bchez les helvetes\b": 16,
        r"\bdomaine des dieux\b": 17,
        r"\blauriers de cesar\b": 18,
        r"\ble devin\b": 19,
        r"\ben corse\b": 20,
        r"\bcadeau de cesar\b": 21,
        r"\bgrande traversee\b": 22,
        r"\bobelix et compagnie\b": 23,
        r"\bchez les belges\b": 24,
        r"\bgrand fosse\b": 25,
        r"\bodyssee d.?asterix\b": 26,
        r"\bfils d.?asterix\b": 27,
        r"\bchez rahazade\b": 28,
        r"\brose et le glaive\b": 29,
        r"\bgalere d.?obelix\b": 30,
        r"\basterix et latraviata\b": 31,
        r"\brentree gauloise\b": 32,
        r"\bciel lui tombe sur la tete\b": 33,
    }),
    # 3. BLAKE ET MORTIMER (Jacobs & repreneurs)
    (r"jacobs|blake|mortimer", {
        r"\bsecret de l.?espadon\b.*(?:tome\s*(?:2|ii)\b|t\.?\s*2\b)": 2,
        r"\bsecret de l.?espadon\b.*(?:tome\s*(?:3|iii)\b|t\.?\s*3\b)": 3,
        r"\bsecret de l.?espadon\b": 1,
        r"\bmystere de la grande pyramide\b.*(?:tome\s*(?:2|ii)\b|t\.?\s*2\b)": 5,
        r"\bmystere de la grande pyramide\b": 4,
        r"\bmarque jaune\b": 6,
        r"\benigme de l.?atlantide\b": 7,
        r"\bs\.?o\.?s\.? meteores\b": 8,
        r"\bpiege diabolique\b": 9,
        r"\baffaire du collier\b": 10,
        r"\b3 formules du professeur sato\b|\btrois formules du professeur sato\b": 11,
        r"\baffaire francis blake\b": 13,
        r"\bmachination voronov\b": 14,
        r"\betrange rendez-?vous\b": 15,
        r"\bsarcophages du 6e continent\b": 16,
        r"\bsanctuaire du gondwana\b": 18,
        r"\bmalediction des trente deniers\b": 19,
        r"\bserment des cinq lords\b": 21,
        r"\bonde septimus\b": 22,
        r"\bbaton de plutarque\b": 23,
        r"\btestament de william s\b": 24,
    }),
    # 4. BLUEBERRY (Charlier / Giraud)
    (r"giraud|blueberry|charlier", {
        r"\bfort navajo\b": 1,
        r"\btonnerre a l.?ouest\b": 2,
        r"\baigle solitaire\b": 3,
        r"\bcavalier perdu\b": 4,
        r"\bpiste des navajos\b": 5,
        r"\bhomme a l.?etoile d.?argent\b": 6,
        r"\bcheval de fer\b": 7,
        r"\bhomme au poing d.?acier\b": 8,
        r"\bpiste des sioux\b": 9,
        r"\bgeneral tete jaune\b": 10,
        r"\bmine de l.?allemand perdu\b": 11,
        r"\bspectre aux balles d.?or\b": 12,
        r"\bchihuahua pearl\b": 13,
        r"\bhomme qui valait 500\b": 14,
        r"\bballade pour un cercueil\b": 15,
        r"\bhors-?la-?loi\b": 16,
        r"\bangel face\b": 17,
        r"\bnez casse\b": 18,
        r"\blongue marche\b": 19,
        r"\btribu fantome\b": 20,
        r"\bderniere carte\b": 21,
        r"\bbout de la piste\b": 22,
        r"\barizona love\b": 23,
        r"\bmister blueberry\b": 24,
        r"\bombres sur tombstone\b": 25,
        r"\bgeronimo l.?apache\b": 26,
        r"\bok corral\b": 27,
        r"\bdust\b": 28,
    }),
    # 5. THORGAL (Rosinski / Van Hamme — hors séries dérivées filtrées dans extract_tome_hybride)
    (r"rosinski|thorgal", {
        r"\bmagicienne trahie\b": 1,
        r"\bile des mers gelees\b": 2,
        r"\btrois vieillards du pays d.?aran\b": 3,
        r"\bgalere noire\b": 4,
        r"\bau-?dela des ombres\b": 5,
        r"\bchute de brek zarith\b": 6,
        r"\benfant des etoiles\b": 7,
        r"\balinoe\b": 8,
        r"\bles archers\b": 9,
        r"\bpays qa\b": 10,
        r"\byeux de tanatloc\b": 11,
        r"\bcite du dieu perdu\b": 12,
        r"\bentre terre et lumiere\b": 13,
        r"\baaricia\b": 14,
        r"\bmaitre des montagnes\b": 15,
        r"\blouve\b": 16,
        r"\bgardienne des cles\b": 17,
        r"\bepee-?soleil\b": 18,
        r"\bforteresse invisible\b": 19,
        r"\bmarque des bannis\b": 20,
        r"\bcouronne d.?ogotai\b": 21,
        r"\bgeants\b": 22,
        r"\bla cage\b": 23,
        r"\barachnea\b": 24,
        r"\bmal bleu\b": 25,
        r"\broyaume sous le sable\b": 26,
        r"\ble barbare\b": 27,
        r"\bkriss de valnor\b": 28,
        r"\bsacrifice\b": 29,
    }),
    # 6. SPIROU ET FANTASIO (Franquin, Fournier, Tome & Janry)
    (r"franquin|spirou|fournier|janry", {
        r"\b4 aventures de spirou\b|\bquatre aventures de spirou\b": 1,
        r"\bil y a un sorcier a champignac\b|\bsorcier a champignac\b": 2,
        r"\bchapeaux noirs\b": 3,
        r"\bspirou et les heritiers\b": 4,
        r"\bvoleurs du marsupilami\b": 5,
        r"\bcorne de rhinoceros\b": 6,
        r"\bdictateur et le champignon\b": 7,
        r"\bmauvaise tete\b": 8,
        r"\brepaire de la murene\b": 9,
        r"\bpirates du silence\b": 10,
        r"\bgorille a bonne mine\b": 11,
        r"\bnid des marsupilamis\b": 12,
        r"\bvoyageur du mesozoique\b": 13,
        r"\bprisonnier du bouddha\b": 14,
        r"\bz comme zorglub\b": 15,
        r"\bombre du z\b": 16,
        r"\bspirou et les hommes-?bulles\b": 17,
        r"\bqrn sur bretzelburg\b": 18,
        r"\bpanade a champignac\b": 19,
        r"\bfaiseur d.?or\b": 20,
        r"\bdu glucose pour noemie\b": 21,
        r"\babbaye truquee\b": 22,
        r"\btora torapa\b": 23,
        r"\btembo tabou\b": 24,
        r"\bgri-?gri du niokolo\b": 25,
        r"\bdu cidre pour les etoiles\b": 26,
        r"\bankou\b": 27,
        r"\bkodo le tyran\b": 28,
        r"\bdes haricots partout\b": 29,
        r"\bvirus\b": 33,
        r"\baventure en australie\b": 34,
        r"\bqui arretera cyanure\b": 35,
        r"\bhorloger de la comete\b": 36,
        r"\breveil du z\b": 37,
        r"\bjeunesse de spirou\b": 38,
        r"\bspirou a new-?york\b": 39,
        r"\bvallee des bannis\b": 41,
        r"\bspirou a moscou\b": 42,
        r"\bvito la deveine\b": 43,
        r"\brayon noir\b": 44,
        r"\bluna fatale\b": 45,
        r"\bmachine qui reve\b": 46,
    }),
    # 7. LUCKY LUKE (Morris / Goscinny)
    (r"morris|lucky luke", {
        r"\bmine d.?or de dick digger\b": 1,
        r"\brodeo\b": 2,
        r"\barizona\b": 3,
        r"\bsous le ciel de l.?ouest\b": 4,
        r"\blucky luke contre pat poker\b": 5,
        r"\bhors-?la-?loi\b": 6,
        r"\belixir du docteur doxey\b": 7,
        r"\bphil defer\b": 8,
        r"\bdes rails sur la prairie\b": 9,
        r"\balerte aux pieds-?bleus\b": 10,
        r"\blucky luke contre joss jamon\b": 11,
        r"\bcousins dalton\b": 12,
        r"\ble juge\b": 13,
        r"\bruee sur l.?oklahoma\b": 14,
        r"\bevasion des dalton\b": 15,
        r"\ben remontant le mississippi\b": 16,
        r"\bsur la piste des dalton\b": 17,
        r"\ba l.?ombre des derricks\b": 18,
        r"\brivaux de painful gulch\b": 19,
        r"\bbilly the kid\b": 20,
        r"\bcollines noires\b": 21,
        r"\bdalton dans le blizzard\b": 22,
        r"\bdalton courent toujours\b": 23,
        r"\bla caravane\b": 24,
        r"\bville fantome\b": 25,
        r"\bdalton se rachetent\b": 26,
        r"\ble 20e de cavalerie\b": 27,
        r"\bescorte\b": 28,
        r"\bdes barbeles sur la prairie\b": 29,
        r"\bcalamity jane\b": 30,
        r"\btortillas pour les dalton\b": 31,
        r"\bla diligence\b": 32,
        r"\bpied-?tendre\b": 33,
        r"\bdalton city\b": 34,
        r"\bjesse james\b": 35,
        r"\bwestern circus\b": 36,
        r"\bcanyon apache\b": 37,
        r"\bma dalton\b": 38,
        r"\bchasseur de primes\b": 39,
        r"\bgrand duc\b": 40,
        r"\bheritage de rantamplan\b|\bheritage de rantanplan\b": 41,
        r"\bcavalier blanc\b": 43,
        r"\bguerison des dalton\b": 44,
        r"\bempereur smith\b": 45,
        r"\bfil qui chante\b": 46,
        r"\bmagot des dalton\b": 47,
        r"\bsarah bernhardt\b": 49,
        r"\bdaisy town\b": 51,
        r"\bfingers\b": 52,
        r"\bdaily star\b": 53,
        r"\bfiancee de lucky luke\b": 54,
    }),
    # 8. XIII (Vance / Van Hamme)
    (r"vance|\bxiii\b", {
        r"\bjour du soleil noir\b": 1,
        r"\bla ou va l.?indien\b": 2,
        r"\btoutes les larmes de l.?enfer\b": 3,
        r"\bspads\b": 4,
        r"\brouge total\b": 5,
        r"\bdossier jason fly\b": 6,
        r"\bnuit du 3 aout\b": 7,
        r"\btreize contre un\b": 8,
        r"\bpour maria\b": 9,
        r"\bel cascador\b": 10,
        r"\btrois montres d.?argent\b": 11,
        r"\bjugement\b": 12,
        r"\bsecret defense\b": 14,
        r"\blachez les chiens\b": 15,
        r"\boperation montecristo\b": 16,
        r"\bor de maximilien\b": 17,
        r"\bversion irlandaise\b": 18,
        r"\bdernier round\b": 19,
    }),
    # 9. LARGO WINCH (Francq / Van Hamme)
    (r"francq|largo winch", {
        r"\bl.?heritier\b": 1,
        r"\bgroupe w\b": 2,
        r"\bo\.?p\.?a\.?\b": 3,
        r"\bbusiness blues\b": 4,
        r"\bh\b.*largo|largo.*\bh\b": 5,
        r"\bdutch connection\b": 6,
        r"\bforteresse de makiling\b": 7,
        r"\bheure du tigre\b": 8,
        r"\bvoir venise\b": 9,
        r"\bet mourir\b": 10,
        r"\bgolden gate\b": 11,
        r"\bshadow\b": 12,
        r"\bprix de l.?argent\b": 13,
        r"\bloi du dollar\b": 14,
        r"\btrois yeux des gardiens du tao\b": 15,
        r"\bvoie et la vertu\b": 16,
        r"\bmer noire\b": 17,
        r"\bcolere rouge\b": 18,
    }),
    # 10. GIL JOURDAN (Tillieux)
    (r"tillieux|gil jourdan", {
        r"\blibellule s.?evade\b": 1,
        r"\bpopaine et vieux tableaux\b": 2,
        r"\bvoiture immergee\b": 3,
        r"\bcargos du crepuscule\b": 4,
        r"\benfer de xique-?xique\b": 5,
        r"\bsurboum pour 4 roues\b": 6,
        r"\bmoines rouges\b": 7,
        r"\btrois taches\b": 8,
        r"\bgant a trois doigts\b": 9,
        r"\bchinois a deux roues\b": 10,
        r"\bchaud et froid\b": 11,
        r"\bpataques\b": 12,
        r"\bcarats en vrac\b": 13,
        r"\bgil jourdan et les fantomes\b": 14,
        r"\bsur la piste d.?un 33 tours\b": 15,
        r"\bentre deux eaux\b": 16,
    }),
    # 11. ALIX (Jacques Martin)
    (r"martin|alix", {
        r"\balix l.?intrepide\b": 1,
        r"\bsphinx d.?or\b": 2,
        r"\bile maudite\b": 3,
        r"\btiare d.?oribal\b": 4,
        r"\bgriffe noire\b": 5,
        r"\blegions perdues\b": 6,
        r"\bdernier spartiate\b": 7,
        r"\btombeau etrusque\b": 8,
        r"\bdieu sauvage\b": 9,
        r"\biorix le grand\b": 10,
        r"\bprince du nil\b": 11,
        r"\bfils de spartacus\b": 12,
        r"\bspectre de carthage\b": 13,
        r"\bproies du volcan\b": 14,
        r"\benfant grec\b": 15,
        r"\btour de babel\b": 16,
        r"\bempereur de chine\b": 17,
        r"\bvercingetorix\b": 18,
    }),
    # 12. LES SCHTROUMPFS & JOHAN ET PIRLOUIT (Peyo)
    (r"peyo|schtroumpf", {
        r"\bschtroumpfs noirs\b": 1,
        r"\bschtroumpfissime\b": 2,
        r"\bschtroumpfette\b": 3,
        r"\boeuf et les schtroumpfs\b": 4,
        r"\bcracoucass\b": 5,
        r"\bcosmoschtroumpf\b": 6,
        r"\bapprenti schtroumpf\b": 7,
        r"\bhistoires de schtroumpfs\b": 8,
        r"\bschtroumpf et le cracoucass\b": 5,
        r"\bschtroumpfs olympiques\b": 11,
        r"\bbebe schtroumpf\b": 12,
    }),
    (r"peyo|johan|pirlouit", {
        r"\bchatiment de basenhau\b": 1,
        r"\bmaitre de roucybeuf\b": 2,
        r"\blutin du bois aux roches\b": 3,
        r"\bpierre de lune\b": 4,
        r"\bserment des vikings\b": 5,
        r"\bsource des dieux\b": 6,
        r"\bfleche noire\b": 7,
        r"\bsire de montresor\b": 8,
        r"\bflute a six schtroumpfs\b": 9,
        r"\bguerre des sept fontaines\b": 10,
        r"\banneau des castellac\b": 11,
        r"\bpays maudit\b": 12,
        r"\bsortilege de maltrochu\b": 13,
    }),
    # 13. L'INCAL (Moebius / Jodorowsky)
    (r"moebius|giraud|incal|jodorowsky", {
        r"\bincal noir\b": 1,
        r"\bincal lumiere\b": 2,
        r"\bce qui est en bas\b": 3,
        r"\bce qui est en haut\b": 4,
        r"\bcinquieme essence.*galaxie\b|\bgalaxie qui songe\b": 5,
        r"\bplanete difool\b": 6,
    }),
    # 14. BLACKSAD (Guarnido / Canales)
    (r"guarnido|blacksad", {
        r"\bquelque part entre les ombres\b": 1,
        r"\barctic-?nation\b": 2,
        r"\bame rouge\b": 3,
        r"\benfer, le silence\b|\bl.?enfer le silence\b": 4,
        r"\bamarillo\b": 5,
        r"\balors, tout tombe\b|\balors tout tombe\b": 6,
    }),
    # 15. LA QUETE DE L'OISEAU DU TEMPS (Loisel / Le Tendre)
    (r"loisel|oiseau du temps", {
        r"\bconque de ramor\b": 1,
        r"\btemple de l.?oubli\b": 2,
        r"\brige\b": 3,
        r"\boeuf des tenebres\b": 4,
        r"\bami javin\b": 5,
    }),
    # 16. VALERIAN (Mézières / Christin)
    (r"mezieres|valerian", {
        r"\bcite des eaux mouvantes\b": 1,
        r"\bempire des mille planetes\b": 2,
        r"\bpays sans etoile\b": 3,
        r"\bbienvenue sur alflolol\b": 4,
        r"\boiseaux du maitre\b": 5,
        r"\bambassadeur des ombres\b": 6,
        r"\bterres truquees\b": 7,
        r"\bheros de l.?equinoxe\b": 8,
        r"\bmetro chatelet\b": 9,
        r"\bbrooklyn station\b": 10,
        r"\bspectres d.?inverloch\b": 11,
        r"\bfoudres d.?hypsis\b": 12,
    }),
    # 17. BUCK DANNY (Hubinon / Charlier / Bergèse)
    (r"hubinon|buck danny|bergese", {
        r"\bjaps attaquent\b": 1,
        r"\bmysteres de midway\b": 2,
        r"\brevanche des fils du ciel\b": 3,
        r"\btigres volants\b": 4,
        r"\bdans les griffes du dragon noir\b": 5,
        r"\battaque en birmanie\b": 6,
        r"\btrafiquants de la mer rouge\b": 7,
        r"\bpirates du desert\b": 8,
        r"\bgangsters du petrole\b": 9,
        r"\bpilotes d.?essai\b": 10,
        r"\bciel de coree\b": 11,
        r"\bavions sans pilotes\b": 12,
        r"\bun avion n.?est pas rentre\b": 13,
        r"\bpatrouille a l.?aube\b": 14,
        r"\bnc-?22654\b": 15,
        r"\bmenace au nord\b": 16,
        r"\bbuck danny contre lady x\b": 17,
        r"\balerte en malaisie\b": 18,
        r"\btigre de malaisie\b": 19,
        r"\bs\.?o\.?s\.? soucoupes volantes\b": 20,
    }),
    # 18. CORTO MALTESE (Hugo Pratt)
    (r"pratt|corto maltese", {
        r"\bballade de la mer salee\b": 1,
        r"\bsous le signe du capricorne\b": 2,
        r"\btoujours un peu plus loin\b": 3,
        r"\bles celtiques\b": 4,
        r"\bles ethiopiques\b": 5,
        r"\bcorto maltese en siberie\b|\ben siberie\b": 6,
        r"\bfable de venise\b": 7,
        r"\bmaison doree de samarkand\b": 8,
        r"\bjeunesse de corto\b": 9,
        r"\btango\b": 10,
        r"\bles helvetiques\b": 11,
        r"\bmu\b.*corto|corto.*\bmu\b": 12,
    }),
    # 19. LANFEUST DE TROY (Tarquin / Arleston)
    (r"tarquin|lanfeust", {
        r"\bivoire du magohamoth\b": 1,
        r"\bthanos l.?incongru\b": 2,
        r"\bcastel or-?azur\b": 3,
        r"\bpaladin d.?eckmul\b": 4,
        r"\bfrisson de l.?haruspice\b": 5,
        r"\bcixi imperatrice\b": 6,
        r"\bpetaures se cachent\b": 7,
        r"\bbete fabuleuse\b": 8,
    }),
    # 20. TANGUY ET LAVERDURE (Uderzo / Jijé / Charlier)
    (r"tanguy|laverdure", {
        r"\becole des aigles\b": 1,
        r"\bpour l.?honneur des cocardes\b": 2,
        r"\bdanger dans le ciel\b": 3,
        r"\bescadrille des cigognes\b": 4,
        r"\bmirage sur l.?orient\b": 5,
        r"\bcanon bleu\b": 6,
        r"\bcap zero\b": 7,
        r"\bpirates du ciel\b": 8,
        r"\banges noirs\b": 9,
        r"\bmission speciale\b": 10,
        r"\bdestination pacifique\b": 11,
        r"\bmenace sur mururoa\b": 12,
    }),
    # 21. MICHEL VAILLANT (Jean Graton)
    (r"graton|michel vaillant", {
        r"\bgrand defi\b": 1,
        r"\bpilote sans visage\b": 2,
        r"\bcircuit de la peur\b": 3,
        r"\broute de nuit\b": 4,
        r"\ble 13 est au depart\b": 5,
        r"\btrahison de steve warson\b": 6,
        r"\bcasse-?cou\b": 7,
        r"\ble 8e pilote\b": 8,
        r"\bretour de steve warson\b": 9,
        r"\bhonneur du samourai\b": 10,
        r"\bsuspense a indianapolis\b": 11,
        r"\bchevaliers de konigsfeld\b": 12,
        r"\bconcerto pour pilotes\b": 13,
        r"\bmach 1 pour steve warson\b": 14,
        r"\bcirque infernal\b": 15,
    }),
    # 22. YOKO TSUNO (Roger Leloup)
    (r"leloup|yoko tsuno", {
        r"\btrio de l.?etrange\b": 1,
        r"\borgue du diable\b": 2,
        r"\bforge de vulcain\b": 3,
        r"\baventures electroniques\b": 4,
        r"\bmessage pour l.?eternite\b": 5,
        r"\b3 soleils de vinea\b|\btrois soleils de vinea\b": 6,
        r"\bfrontiere de la vie\b": 7,
        r"\btitans\b": 8,
        r"\bfille du vent\b": 9,
        r"\blumiere d.?ixo\b": 10,
        r"\bspirale du temps\b": 11,
        r"\bproie et l.?ombre\b": 12,
    }),
]

# Pré-compilation des regex du dictionnaire + pré-filtre rapide en C (substring)
COMPILED_SERIES = [
    (ctx, tuple(k.replace(r"\b", "") for k in ctx.split("|")), re.compile(ctx), [(re.compile(pat), num) for pat, num in mapping.items()])
    for ctx, mapping in SERIES_CATALOG
]
RE_THORGAL_SPINOFF = re.compile(r"(?:mondes|jeunesse)\s+de\s+thorgal|de\s+vita|surzhenko|vignaux")

# Regex multi-tomes / lots groupés (à exclure de l'attribution d'un tome unique) — texte déjà en minuscules
RE_MULTI = re.compile(
    r"\btomes?\s+\d+\s*(?:a|et|&|/|-|,)\s*\d+|\bt\.\s*\d+\s*(?:a|/|-)\s*\d+"
    r"|\balbums?\s+n[°o]\s*\d+\s*(?:a|et|&|/|-|,)\s*\d+|\bn[°o]\s*\d+\s*(?:a|-)\s*\d+"
    r"|\b\d+\s*(?:albums|tomes|volumes)\b|\bensemble\b|\bserie complete\b|\breunion de\b|\blot de \d+"
)

# Regex explicite Couche 1 (Tome X, T. X, T.X, T12, Vol. X, 1er/2e/3e tome)
RE_TOME_EXPL = re.compile(
    r"(?:\btome\s*n?o?°?\s*(\d{1,2})\b)"
    r"|(?:\bt\.\s*(\d{1,2})\b)"
    r"|(?:[\s,(/]t(\d{1,2})\b)"
    r"|(?:\bvol(?:ume)?\.?\s*n?o?°?\s*(\d{1,2})\b)"
)
RE_TOME_ORD = [
    (re.compile(r"\b(?:1er|premier)\s+(?:tome|album|volume)\b"), 1),
    (re.compile(r"\b(?:2e|2eme|deuxieme|second)\s+(?:tome|album|volume)\b"), 2),
    (re.compile(r"\b(?:3e|3eme|troisieme)\s+(?:tome|album|volume)\b"), 3),
    (re.compile(r"\b(?:4e|4eme|quatrieme)\s+(?:tome|album|volume)\b"), 4),
    (re.compile(r"\b(?:5e|5eme|cinquieme)\s+(?:tome|album|volume)\b"), 5),
]
# Pour "t12" collé, éviter les faux amis comme "t1" dans "format" déjà bloqué par [\s,(/] et éviter les références techniques
RE_FALSES_BEFORE_T = re.compile(r"\bt\.?t\.?\s*\d+")

def extract_tome_hybride(nature, auteur, titre, desc):
    if nature not in ("album", "planche_originale", "couverture_originale", "dessin_illustration"):
        return np.nan, "hors_perimetre"
    raw = f"{auteur or ''} | {titre or ''} | {desc or ''}"
    s = norm_str(raw)
    if RE_MULTI.search(s):
        return np.nan, "multi_tomes"

    # Couche 1A : Regex explicite (Tome X / T. X / T12 / Vol. X)
    # On retire temporairement les mentions "t.t. 12" (tirage de tête) pour éviter collision
    s_clean = RE_FALSES_BEFORE_T.sub(" ", s) if "t.t" in s or "tt" in s else s
    m = RE_TOME_EXPL.search(s_clean)
    if m:
        val = int(next(g for g in m.groups() if g is not None))
        if 1 <= val <= 80:
            return val, "regex_explicite"

    # Couche 1B : Ordinaux ("premier tome", "2e album"...)
    if "tome" in s or "album" in s or "volume" in s:
        for pat_ord, val_ord in RE_TOME_ORD:
            if pat_ord.search(s):
                return val_ord, "regex_ordinal"

    # Couche 2 : Dictionnaire bibliographique officiel des 22 grandes séries
    for ctx_key, ctx_substrings, ctx_re, title_list in COMPILED_SERIES:
        if not any(k in s for k in ctx_substrings):
            continue
        if ctx_key == "rosinski|thorgal" and RE_THORGAL_SPINOFF.search(s):
            continue
        if ctx_re.search(s):
            for t_re, num in title_list:
                if t_re.search(s):
                    return num, "dictionnaire_serie"

    return np.nan, "non_detecte"


def main():
    import time
    t0 = time.time()
    df = pd.read_parquet(PARQUET)
    print(f"Chargement Master : {len(df):,} lots, {len(df.columns)} colonnes. ({time.time()-t0:.1f}s)", flush=True)

    res = [
        extract_tome_hybride(n, a, t, d)
        for n, a, t, d in zip(df["nature_lot"], df["auteur_canonique"], df["titre_brut"], df["description_propre"])
    ]
    print(f"Extraction terminée en {time.time()-t0:.1f}s.", flush=True)
    df["numero_tome"] = pd.Series([r[0] for r in res], dtype="float64")
    df["source_tome"] = pd.Series([r[1] for r in res], dtype="string")
    df["est_tome_1"] = (df["numero_tome"] == 1).astype(bool)
    df["tranche_tome"] = pd.cut(
        df["numero_tome"],
        bins=[0, 1, 3, 10, 20, 100],
        labels=["Tome 1", "Tomes 2-3", "Tomes 4-10", "Tomes 11-20", "Tome 21+"]
    ).astype("string").fillna("Non renseigne")

    # Sauvegarde dans Master Parquet & CSV
    df.to_parquet(PARQUET, index=False)
    df.to_csv(CSV, index=False)
    print(f"Master sauvegardé : {len(df.columns)} colonnes (numero_tome, source_tome, est_tome_1, tranche_tome ajoutées).\n")

    # === 1. BILAN DE COUVERTURE ===
    print("=== 1. COUVERTURE HYBRIDE (REGEX + DICTIONNAIRE) PAR NATURE DE LOT ===")
    for nat in ["album", "planche_originale", "couverture_originale", "dessin_illustration"]:
        g = df[df["nature_lot"] == nat]
        n_tot = len(g)
        n_unit = int((g["source_tome"] != "multi_tomes").sum())
        n_reg = int(g["source_tome"].isin(["regex_explicite", "regex_ordinal"]).sum())
        n_dic = int((g["source_tome"] == "dictionnaire_serie").sum())
        n_ok = n_reg + n_dic
        print(f"  {nat:22s} | Total={n_tot:6,d} | Unitaires={n_unit:6,d} | Regex={n_reg:5,d} ({n_reg/n_unit*100:4.1f}%) | Dico={n_dic:5,d} ({n_dic/n_unit*100:4.1f}%) | TOTAL={n_ok:5,d} ({n_ok/n_unit*100:5.1f}% unitaires)")

    # === 2. CONTROLE QUALITE (10 EXEMPLES DICTIONNAIRE + 5 REGEX) ===
    print("\n=== 2. ECHANTILLON DE CONTROLE QUALITE (EXEMPLES DICTIONNAIRE) ===")
    samp = df[df["source_tome"] == "dictionnaire_serie"].sample(12, random_state=42)
    for _, r in samp.iterrows():
        print(f"  T.{int(r['numero_tome']):2d} | {str(r['nature_lot']):20s} | {str(r['auteur_canonique']):18s} | {str(r['titre_brut'])[:65]}")

    # === 3. RESULTATS DESCRIPTIFS EN EUROS CONSTANTS 2025 ===
    txt_low = (df["titre_brut"].fillna("") + " " + df["description_propre"].fillna("")).str.lower()
    is_eo = txt_low.str.contains(r"\be\.?o\.?\b|édition originale|edition originale|1ère édition|première édition|1re édition", regex=True)

    print("\n=== 3. PRIX REEL 2025 & LIQUIDITE PAR TRANCHE DE TOME ===")
    order = ["Tome 1", "Tomes 2-3", "Tomes 4-10", "Tomes 11-20", "Tome 21+"]
    for lbl, mask in [
        ("PLANCHES ORIGINALES", df["nature_lot"] == "planche_originale"),
        ("COUVERTURES ORIGINALES", df["nature_lot"] == "couverture_originale"),
        ("ALBUMS EO UNITAIRES", (df["nature_lot"] == "album") & is_eo),
        ("TOUS ALBUMS UNITAIRES", df["nature_lot"] == "album"),
    ]:
        g = df[mask & df["numero_tome"].notna()].copy()
        gv = g[g["prix_reel_2025"].notna() & (g["prix_reel_2025"] > 0)]
        gs = g[g["eligible_hurdle_stage1"] == True]
        tab = pd.DataFrame({
            "n_vendus": gv.groupby("tranche_tome").size(),
            "med_reel_2025": gv.groupby("tranche_tome")["prix_reel_2025"].median(),
            "q75_reel_2025": gv.groupby("tranche_tome")["prix_reel_2025"].quantile(0.75),
            "taux_vente_%": gs.groupby("tranche_tome")["est_vendu"].mean() * 100
        }).reindex(order).round(1)
        print(f"\n--- {lbl} (n_vendus={len(gv):,}) ---")
        print(tab.to_string())

    # === 4. TEST ECONOMETRIQUE INTRA-AUTEUR (FE AUTEUR + ANNEE + MAISON + DEDICACE + SURFACE) ===
    print("\n=== 4. REGRESSIONS INTRA-AUTEUR (FE AUTEUR + ANNEE + MAISON + DEDICACE + SURFACE, SE CLUSTER) ===")
    for lbl, mask, use_surf in [
        ("Planches originales", df["nature_lot"] == "planche_originale", True),
        ("Couvertures originales", df["nature_lot"] == "couverture_originale", True),
        ("Albums EO unitaires", (df["nature_lot"] == "album") & is_eo, False),
    ]:
        d = df[mask & df["numero_tome"].notna() & df["prix_reel_2025"].notna() & (df["prix_reel_2025"] > 0) & df["auteur_canonique"].notna()].copy()
        vc = d["auteur_canonique"].value_counts()
        d = d[d["auteur_canonique"].isin(vc[vc >= 5].index)].copy()
        d["log_p"] = np.log(d["prix_reel_2025"])
        d["ded_int"] = d["dedicace"].fillna(False).astype(float)
        # Dummies par tranche de tome (ref = Tomes 4-10, l'âge d'or!)
        for tr, col in [("Tome 1", "t1"), ("Tomes 2-3", "t2_3"), ("Tomes 11-20", "t11_20"), ("Tome 21+", "t21p")]:
            d[col] = (d["tranche_tome"] == tr).astype(float)
        base_cols = ["t1", "t2_3", "t11_20", "t21p", "ded_int"]
        if use_surf:
            d["log_surf"] = np.log(d["surface_cm2"].clip(lower=10)).fillna(np.log(d["surface_cm2"].median()))
            d["surf_miss"] = d["surface_cm2"].isna().astype(float)
            base_cols += ["log_surf", "surf_miss"]
        X = pd.concat([
            d[base_cols],
            pd.get_dummies(d["vente_annee"], prefix="yr", drop_first=True, dtype=float),
            pd.get_dummies(d["maison"], prefix="m", drop_first=True, dtype=float),
        ], axis=1)
        g = d["auteur_canonique"]
        mod = sm.OLS(d["log_p"] - d["log_p"].groupby(g).transform("mean"),
                     X - X.groupby(g).transform("mean")).fit(cov_type="cluster", cov_kwds={"groups": g})
        print(f"\n  [{lbl}] (N={len(d):,}, auteurs={g.nunique()}, ref = Tomes 4-10)")
        for col, name in [("t1", "Tome 1 vs T.4-10"), ("t2_3", "Tomes 2-3 vs T.4-10"), ("t11_20", "Tomes 11-20 vs T.4-10"), ("t21p", "Tome 21+ vs T.4-10")]:
            b, p = mod.params[col], mod.pvalues[col]
            print(f"    {name:24s}: beta={b:+.3f} ({(np.exp(b)-1)*100:+5.1f}%), p={p:.4g}")

if __name__ == "__main__":
    main()
