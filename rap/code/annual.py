from stats import *
from scipy.spatial.distance import cdist
from functools import lru_cache
from language import MEAS
class Bank:
    def __init__(self):
        self.p=p=pq('artistes_annees');self.e=registry()
        self.ids=sorted(p.ref.unique());self.pos={x:i for i,x in enumerate(self.ids)}
        self.rows={t:dict(zip(b.ref,range(len(b)))) for t,b in p.groupby('annee')}
        self.first=p.groupby('ref').annee.min()
        self.cnt=p.set_index(['ref','annee']).n.unstack(fill_value=0)
        s=src('signaux').set_index(IJ)
        assert s.index.is_unique and s.premier_signal.reindex(pairs_frame(self.e)).le(self.e.g.to_numpy()).all()
        self.sigs=s.premier_signal
        self.extra={}
    @lru_cache(maxsize=256)
    def matrix(self,m,t,u):
        if m in self.extra:return self.extra[m][u]
        k=f'{m}_{t}_{u}' if m in ['mots','caracteres'] else f'{m}_{u}'
        return np.load(V/'gram'/(k+'.npy'),allow_pickle=False)
    def values(self,f,ofs,m='bge',base=None):
        out=np.full(len(f),np.nan)
        for g,ix in f.groupby('g').indices.items():
            t=int(g+ofs)
            if t not in self.rows:continue
            z=f.iloc[ix]
            ids=self.rows[t]
            i=z.i.map(ids);j=z.j.map(ids)
            ok=(i.notna()&j.notna()).to_numpy()
            if ok.any():
                gram=self.matrix(m,int(g+base) if base!=None else t,t)
                out[ix[ok]]=gram[i[ok].to_numpy(int),j[ok].to_numpy(int)]
        return out
    def pairs(self,offsets,base,m='bge',end=None,min_start=1):
        need=set(offsets)|{base}
        last=max(0,max(need)) if end is None else end
        rows=[]
        for g,e in self.e.groupby('g'):
            if not all(g+o in self.rows for o in need):continue
            avail=self.cnt[[g+o for o in sorted(need)]].gt(0).all(axis=1)&self.cnt[g+base].ge(min_start)
            ids=self.cnt.index[avail].to_numpy()
            tr=e[e.i.isin(ids)&e.j.isin(ids)]
            if not len(tr):continue
            a=np.column_stack([np.searchsorted(ids,tr.i),np.searchsorted(ids,tr.j)])
            ij=np.column_stack(np.triu_indices(len(ids),k=1))
            signal=self.sigs.reindex(pd.MultiIndex.from_arrays(ids[ij].T)).fillna(9999).to_numpy()
            pool=ij[signal>g+last]
            if not len(pool):continue
            b=g+base
            mat=self.matrix(m,b,b)
            order=np.array([self.rows[b][i] for i in ids])
            y=mat[np.ix_(order,order)]
            degree=pd.concat([self.e.loc[self.e.g<b,h] for h in 'ij']).value_counts().reindex(ids,fill_value=0)
            fields=[np.log1p(self.cnt.loc[ids,b].values),b-self.first.loc[ids].values,np.log1p(degree.to_numpy())]
            def cov(ix):
                parts=[]
                for x in fields:
                    ar=x[ix];parts.extend([ar.mean(axis=1),abs(ar[:,0]-ar[:,1])])
                return np.column_stack(parts+[y[ix[:,0],ix[:,1]]])
            ct=cov(a);cc=cov(pool)
            ok=np.isfinite(cc).all(axis=1)
            cc=cc[ok];pool=pool[ok]
            if not len(pool):continue
            sd=cc.std(axis=0);sd[sd<1e-12]=1
            distance=cdist(ct/sd,cc/sd)
            for x,dy in enumerate(tr.dyad_id):
                ds=distance[x];ix=np.flatnonzero(ds<=1)
                if not len(ix):continue
                pick=ix[np.argsort(ds[ix],kind='stable')[:3]]
                rows.append((dy,g,b,*ids[a[x]],1,1.,0.))
                rows.extend((dy,g,b,*ids[pool[k]],0,1/len(pick),float(ds[k])) for k in pick)
        return pd.DataFrame(rows,columns=['dyad_id','g','base','i','j','treated','weight','distance'])
def pair_desc(o,start,stop,**kw):
    if o.empty:return dict(**kw,n=0,statut='NON_ESTIMABLE')
    tr=o.treated.eq(1).to_numpy();w=o.weight.to_numpy()
    a,b=np.asarray(start),np.asarray(stop)
    assert np.isfinite(a+b).all() and np.allclose(o.groupby(['dyad_id','treated']).weight.sum(),1)
    val,_=weighted_change(o,b-a,tr,w)
    return dict(**kw,n=int(tr.sum()),temoins=len(o[~tr].drop_duplicates(['i','j'])),artistes=len(set(o.i)|set(o.j)),annees=o.g.nunique(),initial_T=np.average(a[tr],weights=w[tr]),final_T=np.average(b[tr],weights=w[tr]),initial_C=np.average(a[~tr],weights=w[~tr]),final_C=np.average(b[~tr],weights=w[~tr]),**val,statut='REALISEE' if val['variance']>0 else 'REALISEE_AVEC_LIMITES')
def reproduce():
    o=src('observations','tables')
    ref=src('estimations','tables')
    res=[]
    for (spec,key),f in o.groupby(['variante','ensemble'],sort=False):
        for test in (TIME if key=='commun' else [key]):
            l,r=TIME[test];v=pair_desc(f,f[OFFSET[l]],f[OFFSET[r]],variante=spec,panel='commun' if key=='commun' else 'separe',test=test)
            v['p_hausse']=norm.sf(v['beta']/v['se']) if v['se']>0 else np.nan
            v['borne_sup_95']=v['beta']+norm.ppf(.95)*v['se'] if test=='P2' else np.nan
            res.append(v)
    df=pd.DataFrame(res);df['p_holm']=np.nan
    for _,q in df.groupby(['variante','panel']):
        sub=q[q.test.isin(['P1','P3'])]
        if sub.p_hausse.notna().all():df.loc[sub.index,'p_holm']=holm(sub.p_hausse)
    cols={'n':'n_traites','temoins':'n_temoins','artistes':'n_artistes','beta':'ecart','se':'se_dyadique','bas':'IC95_bas','haut':'IC95_haut','p':'p_bilaterale','moy_T':'delta_T','moy_C':'delta_C','p_hausse':'p_hausse','p_holm':'p_holm','borne_sup_95':'borne_sup_95','initial_T':'initial_T','initial_C':'initial_C','final_T':'final_T','final_C':'final_C'}
    k=['variante','panel','test']
    q=df.merge(ref[k+list(cols.values())].rename(columns={s:s+'_archive' for s in cols.values()}),on=k,validate='1:1')
    assert len(q)==len(ref)==196
    for col,name in cols.items():
        a=q[col].to_numpy();b=q[name+'_archive'].to_numpy()
        if not np.allclose(a,b,rtol=1e-8,atol=1e-10,equal_nan=True):raise ValueError((col,q.loc[~np.isclose(a,b,rtol=1e-8,atol=1e-10,equal_nan=True),k+[col,name+'_archive']]))
    q['erreur_abs']=(q.beta-q.ecart_archive).abs()
    tab(q,'reproduction_196');tab(df[df.variante.eq('principale')],'decomposition_annuelle')
    log('reproduction',contrastes=len(q),max_err=q.erreur_abs.max())
def panel_change(bank,o):
    eligible=set(bank.e.loc[bank.e.n_vivier_commun.notna(),'dyad_id'])
    common=o[o.ensemble.eq('commun')].copy()
    rebuilt=bank.pairs([-2,-1,1,2],-2)
    cols=['dyad_id','i','j','treated','weight']
    def ordered(f):return f[cols].sort_values(cols).reset_index(drop=True)
    pd.testing.assert_frame_equal(ordered(common),ordered(rebuilt),check_dtype=False)
    out=[];swaps=[]
    for name in ['P1','P2','P3']:
        a,b=TIME[name];own=o[o.ensemble.eq(name)].copy()
        same=bank.pairs([a,b],a)
        pd.testing.assert_frame_equal(ordered(own),ordered(same),check_dtype=False)
        # 4 dates avec fin du contraste initiale puis censure commune
        obs4=bank.pairs([-2,-1,1,2],a,end=max(0,b))
        both=bank.pairs([-2,-1,1,2],a)
        fixed=set(own.dyad_id)&set(obs4.dyad_id)&set(both.dyad_id)&set(common.dyad_id)
        def record(num,d,label,restrict=True):
            z=d[d.dyad_id.isin(fixed)].copy() if restrict else d.copy()
            y0=bank.values(z,a);y1=bank.values(z,b)
            out.append(pair_desc(z,y0,y1,test=name,ordre=num,transition=label))
            return z
        record(1,own,'Séparé',False)
        record(2,own[own.dyad_id.isin(eligible)],'Traités aux quatre dates',False)
        hist=record(3,own,'Intersection fixe')
        c4=record(4,obs4,'Vivier aux quatre dates')
        cend=record(5,both,'Censure jusqu’à g+2')
        new=record(6,common,'Appariement à g−2')
        record(7,common,'Panel commun complet',False)
        for j,(step,z) in enumerate([('vivier',c4),('censure',cend),('date',new)]):
            lhs=[hist,c4,cend][j]
            x=lhs[lhs.treated.eq(0)].set_index(['dyad_id','i','j']).weight
            y=z[z.treated.eq(0)].set_index(['dyad_id','i','j']).weight
            inter=x.index.intersection(y.index)
            swaps.append(dict(test=name,transition=step,traites=len(fixed),avant=len(x),apres=len(y),communs=len(inter),poids_modifie=int((x.loc[inter]!=y.loc[inter]).sum()),variation_totale=x.subtract(y,fill_value=0).abs().sum()/(2*len(fixed))))
        for j,z in enumerate([hist,new]):
            soft=z.copy();wt=1/(1+soft.distance)
            soft['weight']=wt/wt.groupby([soft.dyad_id,soft.treated]).transform('sum')
            record(8+j,soft,'Voisins fixes, poids 1/(1+d) '+('séparé' if not j else 'commun'))
    tab(out,'transitions_panel');tab(swaps,'changements_voisins')
def extended(bank):
    e=bank.e
    masks={};curve=[];details=[];cum=[]
    for offset in range(-4,5):
        y=bank.values(e,offset)
        ok=np.isfinite(y);masks[offset]=ok
        details.append(dict(offset=offset,n=ok.sum(),moyenne=np.nanmean(y),artistes=len(set(e.i[ok])|set(e.j[ok]))))
        for g,r in e.groupby('g'):
            cum.append(dict(g=g,offset=offset,cohorte=len(r),avec_profils=int(ok[r.index].sum()),part=ok[r.index].mean()))
    tab(details,'fenetre_couverture');tab(cum,'calendrier')
    balanced=bank.pairs(range(-4,5),-4)
    for t in range(-4,5):
        f=bank.pairs([-4,t],-4)
        for label,q in [('variable',f),('equilibre',balanced)]:
            a=bank.values(q,-4);b=bank.values(q,t)
            v=pair_desc(q,a,b,panel=label,offset=t,annee_mixte=t==0)
            if t==-4:v['statut']='REFERENCE'
            if t==0:v['statut']='DESCRIPTIF'
            curve.append(v)
    tab(curve,'fenetre_etendue')
    par(balanced,'fenetre_equilibree_voisins')
def hetero(bank,o):
    info=pq('paires_annees',columns=['i','j','t','classe','comm_i','comm_j','degre_i','degre_j','communs','jaccard','dist_cat'])
    f=o[o.ensemble.ne('commun')].merge(info.rename(columns={'t':'base'}),on=['i','j','base'],how='left',validate='m:1',indicator=True)
    assert f._merge.eq('both').all()
    f['meme']=np.where(f.comm_i.notna()&f.comm_j.notna(),f.comm_i.eq(f.comm_j).astype(float),np.nan)
    f['voisins']=np.where(f.communs.isna(),np.nan,f.communs.gt(0).astype(float))
    f['proches']=np.where(f.dist_cat.eq('ND'),np.nan,f.dist_cat.isin(['1','2']).astype(float))
    f['degre']=(f.degre_i+f.degre_j)/2
    f['duo']=np.where(f.treated.eq(1),f.dyad_id.map(bank.e.set_index('dyad_id').k_max).eq(2).astype(float),np.nan)
    for k,c in [('central','degre'),('sim_initiale','cos_initial')]:
        cutoff=f.loc[f.treated.eq(1)].groupby(['ensemble','g'])[c].median()
        f[k]=np.where(f[c].notna(),f[c].gt(cutoff.reindex(pd.MultiIndex.from_frame(f[['ensemble','g']])).values).astype(float),np.nan)
    par(f[['ensemble','dyad_id','i','j','base','treated','weight','meme','voisins','proches','central','sim_initiale','duo','degre','jaccard','dist_cat']],'contexte_avant_contraste')
    res=[];diag=[];coefs=[]
    for test,h in f.groupby('ensemble'):
        a,b=TIME[test];h=h.copy().reset_index(drop=True);h['evolution']=h[OFFSET[b]]-h[OFFSET[a]]
        for k in ['meme','voisins','proches','central','duo','sim_initiale']:
            groups=h[h.treated.eq(1)].set_index('dyad_id')[k]
            flags=h.dyad_id.map(groups)
            score=np.zeros(len(h));point={}
            for g in [0,1]:
                sub=h[flags.eq(g)]
                if not len(sub):continue
                z,s=weighted_change(sub,sub.evolution,sub.treated,sub.weight)
                score[sub.index]=s*(2*g-1)
                point[g]=z['beta']
                diag.append(dict(test=test,groupe=k,modalite=g,n=sub.dyad_id.nunique(),couverture=sub.dyad_id.nunique()/h.dyad_id.nunique(),**z))
            if len(point)==2:
                diff=point[1]-point[0]
                res.append(dict(test=test,groupe=k,**infer(diff,Dyads(h).var(score)[0]),n=int(groups.notna().sum()),indisponibles=int(groups.isna().sum())))
        # Projection pondérée des variations avec effets fixes des ensembles de voisins.
        validsets=h.groupby('dyad_id').meme.transform('count').eq(h.groupby('dyad_id').meme.transform('size'))
        for label,x in [('integral',h),('reseau_commun',h[validsets])]:
            for adjust in ([False,True] if label!='integral' else [False]):
                # Ici, au moins un voisin commun et distance <=2 coïncident, faute de lien direct avant la date initiale.
                var=['treated']+(['meme','voisins','degre','jaccard'] if adjust else [])
                if adjust and not x.voisins.eq(x.proches).all():var.append('proches')
                A=x[['evolution',*var]].to_numpy(float)
                ids=pd.factorize(x.dyad_id)[0];w=x.weight.to_numpy()
                z=(A-sums(ids,A*w[:,None])[ids]/2)*np.sqrt(w[:,None])
                y=z[:,0];Z=z[:,1:];assert np.linalg.matrix_rank(Z)==Z.shape[1];inv=np.linalg.pinv(Z.T@Z)
                bet=inv@(Z.T@y);scores=(Z@inv)*(y-Z@bet)[:,None];vv=Dyads(x).var(scores)
                for j,name in enumerate(var):
                    coefs.append(dict(test=test,support=label,ajustement=adjust,terme=name,n=x.dyad_id.nunique(),rang=np.linalg.matrix_rank(Z),**infer(bet[j],vv[j])))
    a=pd.DataFrame(res);a['p_holm']=holm(a.p)
    tab(a,'interactions');tab(diag,'sous_groupes');tab(coefs,'ajustement_reseau_P')
def main():
    run('approfondissements')
    reproduce()
    b=Bank();o=annual()
    panel_change(b,o);log('transitions_ok')
    extended(b);hetero(b,o)
    log('extensions_annuelles_ok')
if __name__=='__main__':main()
