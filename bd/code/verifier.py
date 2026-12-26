"""Contrôles autonomes de la diffusion publique. Python 3.9 ou plus, sans module externe.
À exécuter depuis le répertoire bd avec python code/verifier.py
ou depuis un dossier contenant verifier.py et lots-csv.zip.
"""
import csv
from collections import Counter, defaultdict
from io import TextIOWrapper
from pathlib import Path
from zipfile import ZipFile

BASE = Path(__file__).resolve().parent
DATA = next(d for d in (BASE.parent/'donnees', BASE, Path.cwd()) if (d/'lots-csv.zip').exists())
VENTES_VERMOT = {'101276','105742','109452','97195'}
def verifier(condition,message):
    if not condition:
        raise ValueError(message)

def classer(maison, vente, n, prix):
    # Reconstitution des périmètres pour ce millésime précis des archives.
    if maison == 'Artcurial':
        return 'archives_tronquees'
    if prix == 0:
        return 'aucun_prix_publie'
    if maison == 'Vermot & Associés' and vente in VENTES_VERMOT:
        return 'adjudications_seules'
    return 'retenue'

def calculer():
    groupes = defaultdict(Counter)
    details = {}
    deja_vus = set()
    with ZipFile(DATA/'lots-csv.zip') as archive, archive.open('lots.csv') as fichier:
        for r in csv.DictReader(TextIOWrapper(fichier, encoding='utf-8-sig')):
            maison, vente, lot = r['maison'], r['vente_id'], r['lot_id']
            cle = maison, vente, lot
            verifier(cle not in deja_vus, 'Doublon : '+str(cle))
            deja_vus.add(cle)
            prix = float(r['prix_adjudication']) if r['prix_adjudication'] else None
            g = groupes[maison,vente,r['date']]
            g['lots']+=1
            g['avec_prix']+=int(prix is not None and prix>0)
            if (maison,vente) in [('Daniel Maghen Enchères','100102'),('Christie’s Paris','14156')]:
                details[maison,vente,r['numero']]=(prix,r['frais_inclus'])
    lignes=[]
    for (maison,vente,date),g in sorted(groupes.items(), key=lambda x:(x[0][0],x[0][2],x[0][1])):
        statut=classer(maison,vente,g['lots'],g['avec_prix'])
        lignes.append(dict(maison=maison,vente_id=vente,date=date,**g,perimetre=statut))
    retenues = [r for r in lignes if r['perimetre']=='retenue']
    vermot = [r for r in retenues if r['maison']=='Vermot & Associés']
    total = len(deja_vus),len(lignes),len({r['maison'] for r in lignes}),sum(r['avec_prix'] for r in lignes)
    verifier(total==(104564,289,7,73858),'Couverture du corpus')
    print('Lots, vacations, maisons et prix renseignés :',*total)
    eligibles=sum(r['lots'] for r in retenues)
    verifier(eligibles==73666,'Périmètre des taux de vente')
    n=sum(r['lots'] for r in vermot)
    v=sum(r['avec_prix'] for r in vermot)
    verifier((n,v)==(20606,11331),'Périmètre Vermot')
    print(f'Lots retenus pour les taux de vente : {eligibles}. Vermot : {v}/{n} = {v/n:.1%}')
    mag=[details['Daniel Maghen Enchères','100102',i] for i in ('165','166','167')]
    chrp=[details['Christie’s Paris','14156',i] for i in ('8','4')]
    verifier([p for p,f in mag]==[13160,None,12502] and all(f=='1' for p,f in mag if p),'Tableau 3')
    verifier(chrp==[(20000,'1'),(47500,'1')],'Figure 17')
    print('Tableau 3, lots 165 et 167, écart en euros :',mag[0][0]-mag[2][0])
    print('Figure 17, planches 30 et 31, prix avec frais :',chrp[0][0],chrp[1][0])
    return lignes

if __name__=='__main__':
    lignes=calculer()
    with open('vacations.csv','w',encoding='utf-8',newline='') as fichier:
        w=csv.DictWriter(fichier,fieldnames=list(lignes[0]))
        w.writeheader()
        w.writerows(lignes)
