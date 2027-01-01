"""Adaptation de tests_annuels.py pour appariement à support borné, résultats bruts inclus."""
from base import *
from events import IJ,KEY,OFFSETS,TESTS
from profils_solo import aggregate
from tests_annuels import ordered_pairs,dyad_variance
import numpy as np,pandas as pd
from scipy.spatial.distance import cdist
from scipy.stats import norm
from collections import Counter
import math
VARIABLES=['volume_moy','volume_ecart','anciennete_moy','anciennete_ecart','degre_moy','degre_ecart','cos_initial']
ALL=(-2,-1,0,1,2)
def spec_list(reg):
    yield 'principale',{}
    for m in [2,3,5]:yield 'm'+str(m),dict(m=m)
    for name in ['sans_10_et_plus','duos','dates_strictes','fin_2023','sans_artiste_commun','sans_niveau_initial','sans_coprincipal_avant','principal_invite_en_g','premier_principal_invite','pi_sans_exposition_avant','pi_avec_exposition_avant','identites_etablies']:
        yield name,{name:True}
    yield 'caliper_05',dict(caliper=.5)
    yield 'caliper_20',dict(caliper=2.)
    ok=reg.loc[reg[['annuel_'+k for k in TESTS]].any(axis=1)]
    for label,items in [('titre',ok.titres_g.str.split('|').explode()),('artiste',pd.concat([ok[h] for h in IJ]))]:
        for rank,(identifier,n) in enumerate(sorted(Counter(items).items(),key=lambda x:(-x[1],x[0]))[:5],1):
            yield f'retrait_{label}_{rank}',{label:identifier,'frequence':n}
def choose_events(e,pi,c):
    if any(c.get(v) for v in ['premier_principal_invite','pi_sans_exposition_avant','pi_avec_exposition_avant']):
        x=pi
        if c.get('pi_sans_exposition_avant'):x=x[~x.exposition_anterieure]
        if c.get('pi_avec_exposition_avant'):x=x[x.exposition_anterieure]
        return x
    if c.get('sans_10_et_plus'):return e[e.k_max.lt(10)]
    if c.get('duos'):return e[e.k_max.eq(2)]
    if c.get('dates_strictes'):return e[e.date_stricte]
    if c.get('sans_coprincipal_avant'):return e[~e.avant_coprincipal]
    if c.get('principal_invite_en_g'):return e[e.principal_invite]
    if c.get('identites_etablies'):return e[e.deux_identites_etablies]
    if 'titre' in c:return e[~e.titres_g.str.split('|').map(lambda ids:c['titre'] in ids)]
    if 'artiste' in c:return e[(e[IJ[0]]!=c['artiste'])&(e[IJ[1]]!=c['artiste'])]
    return e
def validate_linkage(e,s):
    if e.duplicated(IJ).any() or s.duplicated(IJ).any() or not e.dyad_id.is_unique:raise ValueError('Clé dupliquée')
    for f in [s,e]:
        if not (f[IJ[0]]<f[IJ[1]]).all() or f[IJ].isna().any().any():raise ValueError('Références invalides')
    sig=s.set_index(IJ).premier_signal
    if sig.isna().any() or not (sig.reindex(pd.MultiIndex.from_frame(e[IJ])).to_numpy()<=e.g.to_numpy()).all():raise ValueError('Événement sans signal valide')
def build_profiles(idx,mat):
    frame=aggregate(idx,mat)
    v=frame.iloc[:,3:].to_numpy(dtype=np.float64)
    if not np.allclose(np.linalg.norm(v,axis=1),1,atol=1e-10):raise ValueError('Profil non normalisé')
    return frame[['ref','annee','n']],v
class Panel:
    def __init__(self,profiles,vec,signals,events):
        validate_linkage(events,signals)
        self.names=np.array(sorted(profiles.ref.unique()),dtype=object)
        self.lookup={name:i for i,name in enumerate(self.names)}
        n=len(self.names)
        self.signal=np.full((n,n),9999,dtype=np.int32)
        s=signals[signals[IJ[0]].isin(self.names)&signals[IJ[1]].isin(self.names)]
        self.signal[s[IJ[0]].map(self.lookup),s[IJ[1]].map(self.lookup)]=s.premier_signal.to_numpy()
        if profiles.duplicated(['ref','annee']).any():raise ValueError('Profil dupliqué')
        self.counts={};self.cos={};self.degree={}
        self.first=profiles.groupby('ref').annee.min().reindex(self.names).to_numpy()
        for year,f in profiles.groupby('annee'):
            ix=f.ref.map(self.lookup).to_numpy()
            qty=np.zeros(n,dtype=int);qty[ix]=f.n.to_numpy();self.counts[year]=qty
            z=vec[f.index]
            matrix=np.full((n,n),np.nan)
            matrix[np.ix_(ix,ix)]=np.clip(z@z.T,-1,1)
            self.cos[year]=matrix
            deg=pd.concat([events.loc[events.g<year,h] for h in IJ]).value_counts()
            self.degree[year]=np.log1p(deg.reindex(self.names,fill_value=0).to_numpy())
    def levels(self,year,ij):
        if year not in self.cos:return np.full(len(ij),np.nan)
        return self.cos[year][ij[:,0],ij[:,1]]
    def cov(self,p,base):
        features=[]
        for x in [np.log1p(self.counts[base]),base-self.first,self.degree[base]]:
            pair=x[p];features.extend([pair.mean(axis=1),abs(pair[:,0]-pair[:,1])])
        return np.column_stack([*features,self.levels(base,p)])
    def cohort(self,tr,g,which,cfg):
        offsets=OFFSETS[which]
        base=g+min(offsets)
        end=g+max(0,max(offsets))
        if end>(2023 if cfg.get('fin_2023') else 2026) or any(g+t not in self.counts for t in offsets):return
        active=np.logical_and.reduce([self.counts[g+t]>=cfg.get('m',1) for t in offsets])
        active&=self.names!=cfg.get('artiste','')
        ids=np.flatnonzero(active)
        sub=tr[tr[IJ[0]].isin(self.names[ids])&tr[IJ[1]].isin(self.names[ids])]
        if sub.empty:return
        treat=np.column_stack([sub[h].map(self.lookup).to_numpy() for h in IJ])
        allpairs=ids[ordered_pairs(ids)]
        pool=allpairs[self.signal[allpairs[:,0],allpairs[:,1]]>end]
        if not (self.signal[treat[:,0],treat[:,1]]<=g).all():raise ValueError('Paire traitée manquante')
        ct=self.cov(treat,base);cc=self.cov(pool,base)
        if not np.isfinite(ct).all() or not np.isfinite(cc).all():raise ValueError('Caractéristique manquante')
        n=len(pool)
        sd=cc.std(axis=0) if n else np.ones(ct.shape[1])
        sd=np.where(sd<1e-12,1.,sd)
        dims=6 if cfg.get('sans_niveau_initial') else 7
        dist=cdist((ct/sd)[:,:dims],(cc/sd)[:,:dims],metric='euclidean')
        mu0=cc.mean(axis=0) if n else None
        for r,key in enumerate(sub.dyad_id):
            i,j=treat[r]
            d=dist[r];mu=mu0
            if cfg.get('sans_artiste_commun') and n:
                shared=((pool==i)|(pool==j)).any(axis=1)
                d[shared]=np.inf
                mu=cc[~shared].mean(axis=0) if not shared.all() else None
            n_avail=int(np.isfinite(d).sum())
            eligible=np.flatnonzero(d<=cfg.get('caliper',1.))
            chosen=eligible[np.argsort(d[eligible],kind='stable')[:3]]
            k=len(chosen)
            yield dict(dyad_id=key,g=g,base=base,fin_exposition=end,i=self.names[i],j=self.names[j],
                n_vivier=n_avail,distance_min=float(d.min()) if n_avail else np.nan,n_dans_caliper=len(eligible),n_voisins=k,
                statut='APPARIEE' if k else ('HORS_CALIPER' if n_avail else 'VIVIER_VIDE')),treat[r],pool[chosen],d[chosen],ct[r],mu,cc[chosen],sd
    def run(self,ev,which,cfg):
        raw=[];paired=[];balance=[]
        for g,group in ev.groupby('g'):
            for rec,t,controls,dist,u,mu,C,sd in self.cohort(group,g,which,cfg):
                k=len(controls)
                both=np.vstack([t,controls])
                lev={KEY[q]:self.levels(g+q,both) for q in ALL}
                assert all(np.isfinite(lev[KEY[t0]]).all() for t0 in OFFSETS[which])
                raw.append({**rec,**{k0:v[0] for k0,v in lev.items()}})
                if mu is not None:
                    for l,name in enumerate(VARIABLES):
                        balance.append((rec['dyad_id'],g,name,u[l],mu[l],C[:,l].mean() if k else np.nan,sd[l],(u[l]-mu[l])/sd[l],(u[l]-C[:,l].mean())/sd[l] if k else np.nan))
                if not k:continue
                for l,(i,j) in enumerate(both):
                    paired.append(dict(dyad_id=rec['dyad_id'],g=g,base=rec['base'],i=self.names[i],j=self.names[j],treated=int(l==0),weight=1.0 if not l else 1/k,distance=0. if not l else dist[l-1],**{kk:v[l] for kk,v in lev.items()},**dict(zip(VARIABLES,u if not l else C[l-1]))))
        return pd.DataFrame(raw),pd.DataFrame(paired),pd.DataFrame(balance,columns=['dyad_id','g','variable','traite','vivier','apparies','echelle','smd_avant','smd_apres'])
def dyad_cov(i,j,scores):
    df=pd.DataFrame(np.asarray(scores,float));df['i']=i;df['j']=j
    if not df.i.lt(df.j).all():raise ValueError('Dyade non ordonnée')
    pair=df.groupby(['i','j']).sum()
    artist=pair.groupby(level=0).sum().add(pair.groupby(level=1).sum(),fill_value=0)
    return artist.values.T@artist.values-pair.values.T@pair.values
def holm_two(x,y):
    if not (np.isfinite(x) and np.isfinite(y)):return (np.nan,np.nan)
    lo=min(x,y);hi=max(x,y)
    a=min(1.,2*lo);b=min(1.,max(2*lo,hi))
    return (a,b) if x<=y else (b,a)
def test_stats(beta,var,p2=False):
    se=float(np.sqrt(var)) if var>0 and np.isfinite(var) else np.nan
    z=beta/se if np.isfinite(se) else np.nan
    return dict(ecart=beta,variance_dyadique=var,se_dyadique=se,IC95_bas=beta-norm.ppf(.975)*se,IC95_haut=beta+norm.ppf(.975)*se,p_hausse=norm.sf(z),p_bilaterale=2*norm.sf(abs(z)),borne_sup_95=beta+norm.ppf(.95)*se if p2 else np.nan,p_negligeabilite=np.nan)
def inference(obs,raw,ev,which):
    tests=list(TESTS) if which=='commun' else [which]
    if which=='commun':tests.append('P3-P1')
    est=[];scores=[]
    have=len(obs)>0
    if have:
        t=obs.treated.to_numpy(dtype=bool)
        w=obs.weight.to_numpy()
        nt=int(t.sum());ctrl=obs[~t]
        assert np.allclose(obs.groupby(['dyad_id','treated']).weight.sum(),1) and np.isclose(w.sum(),2*nt)
        support=ev[ev.dyad_id.isin(obs.dyad_id)]
        assert nt==len(support)==obs.dyad_id.nunique()
        info=dict(n_traites=nt,n_temoins=ctrl[['i','j']].drop_duplicates().shape[0],n_artistes=len(set(obs.i)|set(obs.j)),n_artistes_traites=len(set(obs.i[t])|set(obs.j[t])),n_titres=support.titres_g.str.split('|').explode().nunique(),n_cohortes=obs.g.nunique(),part_1_voisin=float(raw.loc[raw.n_voisins.gt(0),'n_voisins'].eq(1).mean()),d_moy=float(np.average(ctrl.distance,weights=ctrl.weight)),d_max=ctrl.distance.max())
    else:info=dict(n_traites=0,n_temoins=0,n_artistes=0,n_artistes_traites=0,n_titres=0,n_cohortes=0)
    for test in tests:
        a,b=TESTS.get(test,(1,2))
        left,right=KEY[a],KEY[b]
        r=dict(test=test,debut=a,fin=b,n_eligibles=len(ev),n_mesurables=len(raw),n_vivier=int(raw.n_vivier.gt(0).sum()) if len(raw) else 0,variation_brute=(raw[right]-raw[left]).mean() if len(raw) else np.nan,**info)
        if not have:
            r.update(statut='AUCUN_PROFIL_COMPLET' if not len(raw) else ('VIVIER_VIDE' if not r['n_vivier'] else 'HORS_CALIPER'),**test_stats(np.nan,np.nan,test=='P2'))
        else:
            y0=obs[left].to_numpy();y1=obs[right].to_numpy()
            y=y1-y0
            for name,m in [('T',t),('C',~t)]:
                r['initial_'+name]=np.average(y0[m],weights=w[m])
                r['final_'+name]=np.average(y1[m],weights=w[m])
                r['delta_'+name]=np.average(y[m],weights=w[m])
            score=np.where(t,1,-1)*w*(y-np.where(t,r['delta_T'],r['delta_C']))/nt
            scores.append(score)
            var=dyad_variance(pd.DataFrame(dict(i=obs.i,j=obs.j,score=score)))
            r.update(statut='ESTIME' if var>0 else 'VARIANCE_NON_POSITIVE',**test_stats(r['delta_T']-r['delta_C'],var,test=='P2'))
        est.append(r)
    cov=None
    if have and which=='commun':
        cov=dyad_cov(obs.i.to_numpy(),obs.j.to_numpy(),np.column_stack(scores))
        assert np.allclose(np.diag(cov),[v['variance_dyadique'] for v in est])
        assert np.isclose(cov[3,3],cov[0,0]+cov[2,2]-2*cov[0,2]) and np.isclose(est[3]['ecart'],est[2]['ecart']-est[0]['ecart'])
        cov=pd.DataFrame(cov,index=tests,columns=tests).rename_axis('contraste').reset_index()
    return est,cov
def conclude(results):
    results['p_holm']=np.nan
    for _,block in results.groupby(['variante','panel']):
        a=block[block.test.eq('P1')];b=block[block.test.eq('P3')]
        if len(a)==len(b)==1:
            results.loc[[a.index[0],b.index[0]],'p_holm']=holm_two(a.p_hausse.iloc[0],b.p_hausse.iloc[0])
    def label(r):
        if r.statut!='ESTIME':return r.statut
        if r.test=='P2':return ('HAUSSE_PREALABLE_DETECTEE' if r.p_hausse<.05 else 'HAUSSE_PREALABLE_NON_DETECTEE')+'_NEGLIGEABILITE_OUVERTE'
        if r.test=='P3-P1':return ('DIFFERENCE_DETECTEE' if r.p_bilaterale<.05 else 'DIFFERENCE_NON_DETECTEE_STABILITE_NON_DEMONTREE')
        if not np.isfinite(r.p_holm):return 'HOLM_INDISPONIBLE'
        return 'HAUSSE_RELATIVE_DETECTEE' if r.p_holm<.05 else 'HAUSSE_RELATIVE_NON_DETECTEE'
    results['conclusion']=results.apply(label,axis=1)
    return results
