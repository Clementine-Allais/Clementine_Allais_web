"""Construit la diffusion numérique à partir de l'archive de collecte d'octobre 2026.
Utilisation : python extraire.py chemin/vers/Projet_BD_Benavent-20261014T125928Z-1-001.zip dossier_sortie
Dépendances : pandas et pyarrow. Ne nécessite aucun accès distant.
"""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
import sys
import pandas as pd
import pyarrow.parquet as pq

def charger(archive):
    noms = {'vermot':'Vermot & Associés', 'danielmaghen':'Daniel Maghen Enchères',
            'millon':'Millon', 'christies':'Christie’s Paris', 'artcurial':'Artcurial',
            'tessier_sarrou':'Tessier & Sarrou'}
    with ZipFile(archive) as z:
        for fichier in sorted(z.namelist()):
            if fichier.endswith('.parquet') and '/01_raw_' in fichier:
                code = Path(fichier).name.split('_bd_')[0]
                df = pq.ParquetFile(BytesIO(z.read(fichier))).read(use_threads=False).to_pandas()
                if code=='vermot':
                    df = df.rename(columns={'sale_id':'vente_id','lot_num':'numero','date_vente':'vente_date_iso',
                         'estimation_min':'estimation_basse','estimation_max':'estimation_haute',
                         'prix_adj_hors_frais':'prix_adjudication'})
                    df['frais_inclus']=False
                yield noms[code], df
        for fichier in sorted(z.namelist()):
            if '/coutaubegarie/vente_' in fichier and fichier.endswith('.json'):
                vente=json.loads(z.read(fichier))
                if vente['lots']:
                    df=pd.DataFrame(vente['lots'])
                    df['vente_id']=vente['vente']['id']
                    df['vente_date_iso']=vente['vente']['date_iso']
                    # Convention corrigée dans l'annexe méthodologique, § 4.2.
                    df['frais_inclus']=False
                    yield 'Coutau-Bégarie', df

def extraire(archive):
    trames=[]
    for maison, d in charger(archive):
        out=pd.DataFrame(index=d.index)
        out['maison']=maison
        out['vente_id']=d['vente_id'].astype(str)
        out['date']=d['vente_date_iso'].astype(str).str[:10]
        for col,choix in [('lot_id',['lot_id','id']),('numero',['numero_affiche','lot_numero','numero'])]:
            out[col]=d[next(x for x in choix if x in d)].astype('string').str.replace(r'\.0$','',regex=True)
        out['numero']=out['numero'].replace('',pd.NA)
        for col in ['estimation_basse','estimation_haute','prix_adjudication']:
            out[col]=pd.to_numeric(d[col],errors='coerce')
        out['frais_inclus']=d['frais_inclus'].astype('boolean').astype('Int64')
        out['devise']=d['devise']
        trames.append(out)
    df=pd.concat(trames,ignore_index=True)
    df=df.sort_values(['maison','date','vente_id','lot_id'],kind='stable').reset_index(drop=True)
    df.insert(0,'ligne',df.index+1)
    return df

if __name__=='__main__':
    dest=Path(sys.argv[2])
    dest.mkdir(parents=True,exist_ok=True)
    df=extraire(sys.argv[1])
    if len(df)!=104564 or df.groupby(['maison','vente_id']).ngroups!=289:
        raise ValueError('Le périmètre des archives diffère de la version de référence.')
    df.to_parquet(dest/'lots.parquet',index=False,compression='zstd')
    with ZipFile(dest/'lots-csv.zip','w',compression=ZIP_DEFLATED,compresslevel=9) as z:
        z.writestr('lots.csv',df.to_csv(index=False,float_format='%.12g',lineterminator='\n').encode())
    print(df.groupby('maison').agg(lots=('ligne','size'),ventes=('vente_id','nunique')))
