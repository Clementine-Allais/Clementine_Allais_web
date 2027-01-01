"""Recalcul des principaux résultats à partir des données dérivées."""
from pathlib import Path
import subprocess, sys
import pandas as pd
import numpy as np
from calculs import weighted_change, align, models, fit, holm
ROOT = Path(__file__).resolve().parent
EXP, REF, OUT = (ROOT / p for p in ('exports','reference','sorties'))
OUT.mkdir(exist_ok=True)
subprocess.run([sys.executable, str(ROOT/'extraire.py'), str(EXP), str(OUT)], check=True)
for k in range(1,7):
    file=f'T{k}.csv'
    pd.testing.assert_frame_equal(pd.read_csv(OUT/file),pd.read_csv(REF/file), check_dtype=False, atol=1e-10,rtol=1e-10)

def compare(label, res, ref):
    for col in ('beta','se','bas','haut'):
        np.testing.assert_allclose(res[col],ref[col],rtol=1e-7,atol=1e-10)
    print(f"{label:18s} {res['beta']:+.7f}  [{res['bas']:+.7f}, {res['haut']:+.7f}]")
    return dict(contraste=label, **{c:res[c] for c in ('beta','se','bas','haut','p')})

results=[]
data=pd.read_parquet(EXP/'poids_historiques_principaux.parquet')
dates={'P2':('B2','B1'),'P1':('B1','A1'),'P3':('B1','A2'),'P3-P1':('A1','A2')}
for ref in pd.read_csv(REF/'decomposition_annuelle.csv').to_dict('records'):
    test,panel=ref['test'],ref['panel']
    d=data[data.ensemble.eq(test if panel=='separe' else 'commun')]
    a,b=dates[test]
    np.testing.assert_allclose(d.groupby(['dyad_id','treated']).weight.sum(),1)
    res,_=weighted_change(d,d[b]-d[a],d.treated,d.weight)
    results.append(compare(panel+' '+test,res,ref))

h=pd.read_parquet(EXP/'paires_annees.parquet')
f=align(h,h.h4)
ref=pd.read_csv(REF/'H4_contrastes.csv').query("scenario=='principal'").set_index('modele')
results.append(compare('BGE-M3 M0',fit(f,{'B':f.B},['B'],'intercept')[0],ref.loc['M0']))
for y in ('cos','mots'):
    rows,_=models(f,'principal',full=False,y=y)
    for row in rows:
        k=row['modele']
        if row['terme']!='B':continue
        if y=='cos':
            results.append(compare('BGE-M3 '+k,row,ref.loc[k]))
        elif k=='M5':
            alt=pd.read_csv(REF/'alternatives_H4_M5.csv').query("terme=='B'")
            target=alt.set_index('mesure').loc['mots']
            results.append(compare('TF-IDF M5',row,target))
            np.testing.assert_allclose(row['standardise'],target.standardise)
            print("TF-IDF M5 en écarts-types",round(row['standardise'],5))
pd.DataFrame(results).to_csv(OUT/'estimations.csv',index=False)
d=pd.read_parquet(EXP/'dyades_et_eligibilite.parquet')
annual=d.groupby('g').agg(nouveaux=('i','size'),grands=('k_max',lambda k:k.ge(10).sum()))
pd.testing.assert_frame_equal(annual,pd.read_csv(EXP/'nouveaux_liens.csv',index_col='g')[['nouveaux','grands']],check_dtype=False,check_index_type=False)
print('Contrôles réussis. Résultats dans',OUT)
